import json
import logging
from django.http import JsonResponse, HttpResponseRedirect
from django.shortcuts import get_object_or_404
from django.urls import reverse
from django.views.decorators.http import require_POST, require_GET
from django.views.decorators.csrf import ensure_csrf_cookie

from products.models import Product
from taxonomy.models import TaxonomyCategory
from .models import Classification, ClassificationStatus
from .services import ProductClassifier

logger = logging.getLogger(__name__)


@require_POST
def approve_classification(request, pk):
    """
    Approves the current suggested classification for a product.
    """
    product = get_object_or_404(Product, pk=pk)
    classification, _ = Classification.objects.get_or_create(product=product)

    if not classification.category:
        return JsonResponse({'success': False, 'error': 'Cannot approve without an assigned category.'}, status=400)

    classification.status = ClassificationStatus.APPROVED
    classification.save(update_fields=['status', 'updated_at'])

    logger.info(f"Product {product.external_id} approved by user for category '{classification.category.name}'")
    return JsonResponse({
        'success': True,
        'status': classification.status,
        'category': classification.category.name,
        'confidence': classification.confidence,
        'message': f"Product {product.external_id} approved successfully."
    })


@require_POST
def change_category(request, pk):
    """
    Manually changes the category for a product and sets status to APPROVED.
    """
    product = get_object_or_404(Product, pk=pk)
    classification, _ = Classification.objects.get_or_create(product=product)

    category_id = request.POST.get('category_id')
    if not category_id and request.body:
        try:
            body_data = json.loads(request.body)
            category_id = body_data.get('category_id')
        except Exception:
            pass

    if not category_id:
        return JsonResponse({'success': False, 'error': 'Category ID is required.'}, status=400)

    category = get_object_or_404(TaxonomyCategory, pk=category_id)
    classification.category = category
    classification.status = ClassificationStatus.APPROVED
    classification.confidence = 1.0  # Manually verified
    classification.save(update_fields=['category', 'status', 'confidence', 'updated_at'])

    logger.info(f"Product {product.external_id} manually changed to '{category.name}' (status=APPROVED)")
    return JsonResponse({
        'success': True,
        'status': classification.status,
        'category': category.name,
        'category_path': category.path,
        'confidence': classification.confidence,
        'message': f"Category updated to '{category.name}' and approved."
    })


@require_POST
def send_to_review(request, pk):
    """
    Marks a product classification for manual review.
    """
    product = get_object_or_404(Product, pk=pk)
    classification, _ = Classification.objects.get_or_create(product=product)
    
    classification.status = ClassificationStatus.MANUAL_REVIEW
    classification.save(update_fields=['status', 'updated_at'])

    logger.info(f"Product {product.external_id} sent to manual review")
    return JsonResponse({
        'success': True,
        'status': classification.status,
        'message': f"Product {product.external_id} flagged for manual review."
    })


@require_POST
def retry_classification(request, pk):
    """
    Re-runs the classifier for a specific product.
    """
    product = get_object_or_404(Product, pk=pk)
    classifier = ProductClassifier()
    classification = classifier.classify(product)

    return JsonResponse({
        'success': True,
        'status': classification.status,
        'category': classification.category.name if classification.category else 'None',
        'confidence': classification.confidence,
        'error_message': classification.error_message,
        'message': f"Product re-classified ({classification.status}: {classification.confidence:.2f})"
    })


@require_GET
def search_taxonomy(request):
    """
    Search taxonomy categories by query string for autocomplete picker.
    """
    query = request.GET.get('q', '').strip()
    if not query:
        categories = TaxonomyCategory.objects.all()[:30]
    else:
        categories = TaxonomyCategory.objects.filter(
            path__icontains=query
        )[:30]

    results = [
        {
            'id': cat.id,
            'shopify_id': cat.shopify_id,
            'name': cat.name,
            'path': cat.path,
        }
        for cat in categories
    ]
    return JsonResponse({'results': results})


@require_POST
def trigger_batch_processing(request):
    """
    API endpoint to trigger batch classification of pending items.
    """
    limit = int(request.POST.get('limit', 100))
    pending_products = Product.objects.filter(
        classification__status__in=[
            ClassificationStatus.PENDING,
            ClassificationStatus.FAILED
        ]
    )[:limit]

    total_pending = Product.objects.filter(
        classification__status__in=[
            ClassificationStatus.PENDING,
            ClassificationStatus.FAILED
        ]
    ).count()

    classifier = ProductClassifier()
    completed = 0
    manual_review = 0
    failed = 0

    for product in pending_products:
        try:
            res = classifier.classify(product)
            if res.status == ClassificationStatus.COMPLETED:
                completed += 1
            elif res.status == ClassificationStatus.MANUAL_REVIEW:
                manual_review += 1
            elif res.status == ClassificationStatus.FAILED:
                failed += 1
        except Exception:
            failed += 1

    remaining = total_pending - (completed + manual_review + failed)

    return JsonResponse({
        'success': True,
        'processed': completed + manual_review + failed,
        'completed': completed,
        'manual_review': manual_review,
        'failed': failed,
        'remaining': max(0, remaining),
    })
