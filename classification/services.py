import re
import logging
from typing import List, Dict, Tuple, Optional
from django.conf import settings
from django.db import transaction

from products.models import Product
from taxonomy.models import TaxonomyCategory, TaxonomyAttribute, TaxonomyAttributeValue
from .models import Classification, ClassificationAttribute, AlternativeCategory, ClassificationStatus

logger = logging.getLogger(__name__)

STOPWORDS = {
    'a', 'about', 'above', 'after', 'again', 'against', 'all', 'am', 'an', 'and', 'any', 'are', 'as', 
    'at', 'be', 'because', 'been', 'before', 'being', 'below', 'between', 'both', 'but', 'by', 'could', 
    'did', 'do', 'does', 'doing', 'down', 'during', 'each', 'few', 'for', 'from', 'further', 'had', 
    'has', 'have', 'having', 'he', 'her', 'here', 'hers', 'herself', 'him', 'himself', 'his', 'how', 
    'i', 'if', 'in', 'into', 'is', 'it', 'its', 'itself', 'just', 'me', 'more', 'most', 'my', 'myself', 
    'no', 'nor', 'not', 'now', 'of', 'off', 'on', 'once', 'only', 'or', 'other', 'our', 'ours', 'ourselves', 
    'out', 'over', 'own', 'same', 'she', 'should', 'so', 'some', 'such', 'than', 'that', 'the', 'their', 
    'theirs', 'them', 'themselves', 'then', 'there', 'these', 'they', 'this', 'those', 'through', 'to', 
    'too', 'under', 'until', 'up', 'very', 'was', 'we', 'were', 'what', 'when', 'where', 'which', 'while', 
    'who', 'whom', 'why', 'with', 'would', 'you', 'your', 'yours', 'yourself', 'yourselves', 'set', 'item',
    'piece', 'pieces', 'includes', 'product', 'collection', 'series'
}

SYNONYMS = {
    'sofa': ['sofas', 'couch', 'couches', 'loveseat', 'loveseats', 'sectional', 'sectionals', 'settee'],
    'chair': ['chairs', 'seating', 'armchair', 'armchairs', 'recliner', 'recliners'],
    'desk': ['desks', 'workstation'],
    'table': ['tables', 'dining table', 'coffee table', 'end table', 'nightstand'],
    'stool': ['stools', 'barstool', 'barstools', 'counterstool', 'counterstools'],
    'bench': ['benches'],
    'lamp': ['lamps', 'light', 'lighting', 'lantern', 'chandelier', 'pendant', 'sconce'],
    'pillow': ['pillows', 'cushion', 'cushions'],
    'rug': ['rugs', 'carpet', 'mat', 'mats'],
    'vanity': ['vanities', 'bathroom', 'sink'],
    'bed': ['beds', 'daybed', 'daybeds', 'headboard'],
}

def tokenize(text: Optional[str]) -> List[str]:
    """Tokenizes and cleans input text."""
    if not text:
        return []
    cleaned = re.sub(r'[^\w\s]', ' ', text.lower())
    words = cleaned.split()
    return [w for w in words if w not in STOPWORDS and len(w) > 1]

def expand_tokens(tokens: List[str]) -> set:
    """Expands token list with known synonyms and plural/singular forms."""
    expanded = set(tokens)
    for t in tokens:
        if t.endswith('s') and len(t) > 3:
            expanded.add(t[:-1])
        if t.endswith('es') and len(t) > 4:
            expanded.add(t[:-2])
        if t.endswith('ies') and len(t) > 4:
            expanded.add(t[:-3] + 'y')
            
        for root, syns in SYNONYMS.items():
            if t == root or t in syns:
                expanded.add(root)
                expanded.update(syns)
    return expanded


class BaseClassifier:
    """Base interface for product classification engines."""
    def classify(self, product: Product) -> Classification:
        raise NotImplementedError


class ProductClassifier(BaseClassifier):
    """
    Term-overlap and keyword scoring classifier with dynamic weight renormalization,
    image availability verification, attribute extraction, and in-memory taxonomy caching.
    """
    
    BASE_WEIGHTS = {
        'title': 0.40,
        'description': 0.30,
        'product_type': 0.20,
        'brand': 0.10,
    }

    def __init__(self, categories=None):
        self.auto_approve_threshold = getattr(settings, 'AUTO_APPROVE_THRESHOLD', 0.85)
        self._categories = categories
        self._attributes_cache = {}

    def get_categories(self) -> List[TaxonomyCategory]:
        if self._categories is None:
            self._categories = list(TaxonomyCategory.objects.all())
        return self._categories

    def _score_text_against_category(self, source_tokens: List[str], raw_text: str, category: TaxonomyCategory) -> float:
        """Calculates matching score between product text field and category."""
        if not source_tokens and not raw_text:
            return 0.0

        raw_lower = raw_text.lower() if raw_text else ""
        cat_name_lower = category.name.lower()
        
        # Direct full name match
        if cat_name_lower in raw_lower:
            return 1.0

        # Leaf tokens match
        leaf_tokens = set(tokenize(category.name))
        expanded_leaf = expand_tokens(list(leaf_tokens))
        expanded_source = expand_tokens(source_tokens)

        leaf_matches = expanded_source.intersection(expanded_leaf)
        if not leaf_matches:
            path_tokens = set(tokenize(category.path))
            path_matches = expanded_source.intersection(path_tokens)
            return len(path_matches) / max(len(path_tokens), 1) * 0.35 if path_matches else 0.0

        leaf_ratio = len(leaf_matches) / max(len(leaf_tokens), 1)
        score = min(0.60 + (leaf_ratio * 0.40), 1.0)
        return score

    def get_candidate_scores(self, product: Product, categories: List[TaxonomyCategory]) -> List[Tuple[TaxonomyCategory, float]]:
        """
        Ranks candidate taxonomy categories using dynamic weight renormalization.
        """
        title_tokens = tokenize(product.title)
        desc_tokens = tokenize(product.description)
        type_tokens = tokenize(product.product_type)
        brand_tokens = tokenize(product.brand)

        # Dynamic weight renormalization across present signals
        active_weights = {}
        if title_tokens:
            active_weights['title'] = self.BASE_WEIGHTS['title']
        if desc_tokens:
            active_weights['description'] = self.BASE_WEIGHTS['description']
        if type_tokens:
            active_weights['product_type'] = self.BASE_WEIGHTS['product_type']
        if brand_tokens:
            active_weights['brand'] = self.BASE_WEIGHTS['brand']

        weight_sum = sum(active_weights.values())
        if weight_sum > 0:
            norm_weights = {k: v / weight_sum for k, v in active_weights.items()}
        else:
            norm_weights = {'title': 1.0}

        ranked_candidates = []

        for category in categories:
            title_score = self._score_text_against_category(title_tokens, product.title, category) if 'title' in norm_weights else 0.0
            desc_score = self._score_text_against_category(desc_tokens, product.description or "", category) if 'description' in norm_weights else 0.0
            type_score = self._score_text_against_category(type_tokens, product.product_type or "", category) if 'product_type' in norm_weights else 0.0
            brand_score = 0.8 if 'brand' in norm_weights and product.brand else 0.0

            # Subcategory alignment bonus
            if product.product_type:
                clean_type = product.product_type.lower()
                clean_cat = category.name.lower()
                if clean_cat in clean_type or clean_type in clean_cat:
                    type_score = 1.0

            # Weighted sum
            confidence = (
                title_score * norm_weights.get('title', 0.0) +
                desc_score * norm_weights.get('description', 0.0) +
                type_score * norm_weights.get('product_type', 0.0) +
                brand_score * norm_weights.get('brand', 0.0)
            )

            # Image presence verification
            if product.image_url and str(product.image_url).startswith(('http://', 'https://')):
                confidence = min(confidence + 0.02, 1.0)
            else:
                logger.debug(f"Image unavailable or missing for product {product.external_id}")

            confidence = round(max(0.0, min(1.0, confidence)), 4)
            ranked_candidates.append((category, confidence))

        # Sort descending by confidence
        ranked_candidates.sort(key=lambda x: x[1], reverse=True)
        return ranked_candidates

    def extract_attributes(self, product: Product, category: TaxonomyCategory, classification: Classification):
        """
        Extracts and saves attributes (e.g. Color, Material, Room Type) based on text signals.
        """
        search_text = f"{product.title} {product.description or ''} {product.product_type or ''}".lower()
        
        if category.id not in self._attributes_cache:
            attrs = list(category.attributes.prefetch_related('values').all())
            self._attributes_cache[category.id] = attrs
        else:
            attrs = self._attributes_cache[category.id]

        for attr in attrs:
            best_val = None
            for val in attr.values.all():
                val_text = val.value.lower()
                pattern = r'\b' + re.escape(val_text) + r'\b'
                if re.search(pattern, search_text):
                    best_val = val
                    break
            
            if best_val:
                ClassificationAttribute.objects.update_or_create(
                    classification=classification,
                    attribute=attr,
                    defaults={'attribute_value': best_val, 'confidence': 0.95}
                )

    def classify(self, product: Product) -> Classification:
        """
        Classifies a single product, assigning category, confidence, status,
        and alternative categories.
        """
        classification, _ = Classification.objects.get_or_create(product=product)
        classification.status = ClassificationStatus.PROCESSING
        classification.error_message = None

        try:
            with transaction.atomic():
                all_categories = self.get_categories()
                if not all_categories:
                    raise ValueError("No taxonomy categories exist in the database. Run 'import_taxonomy' first.")

                ranked = self.get_candidate_scores(product, all_categories)

                # Clear old alternatives and attributes
                classification.alternative_categories.all().delete()
                classification.classification_attributes.all().delete()

                top_category, top_confidence = ranked[0] if ranked else (all_categories[0], 0.10)
                classification.category = top_category
                classification.confidence = top_confidence

                if top_confidence >= self.auto_approve_threshold:
                    classification.status = ClassificationStatus.COMPLETED
                else:
                    classification.status = ClassificationStatus.MANUAL_REVIEW
                    # Save top 3 alternatives
                    alternatives_to_save = ranked[1:4] if len(ranked) > 1 else [(c, 0.05) for c in all_categories[1:4]]
                    for alt_cat, alt_conf in alternatives_to_save:
                        AlternativeCategory.objects.create(
                            classification=classification,
                            category=alt_cat,
                            confidence=alt_conf
                        )

                # Extract attributes
                self.extract_attributes(product, top_category, classification)

                classification.save()
                return classification

        except Exception as e:
            logger.error(f"Error classifying product {product.external_id}: {str(e)}", exc_info=True)
            classification.status = ClassificationStatus.FAILED
            classification.error_message = str(e)
            classification.save(update_fields=['status', 'error_message'])
            return classification
