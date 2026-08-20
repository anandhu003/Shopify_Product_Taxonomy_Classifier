# Shopify Product Taxonomy Classifier — Prototype

A Django-based product taxonomy classification system that ingests e-commerce catalog data, automatically matches products against the official Shopify Product Taxonomy, computes confidence scores, and provides a manual review and approval workflow.

---

## 1. Architecture Overview

```
                                  ┌───────────────────────────────┐
                                  │ Shopify Product Taxonomy Data │
                                  │ (Home & Garden / Furniture)   │
                                  └───────────────┬───────────────┘
                                                  │ (import_taxonomy)
                                                  ▼
┌───────────────────────┐          ┌───────────────────────────────┐          ┌───────────────────────────┐
│   Product List.xlsx   │ ───────► │ PostgreSQL Database           │ ◄─────── │ Django Web Application    │
│  (4,999 Modway items) │ (import) │ - Product                     │ (review/ │ - Dashboard               │
└───────────────────────┘          │ - TaxonomyCategory / Attr     │  approve)│ - Product List & Filters  │
                                   │ - Classification / Alts       │          │ - Review & Picker UI      │
                                   └───────────────┬───────────────┘          └───────────────────────────┘
                                                   │
                                                   ▼ (process_products)
                                   ┌───────────────────────────────┐
                                   │ Classifier Engine             │
                                   │ - Normalized text overlap     │
                                   │ - Renormalized weights        │
                                   │ - Status: COMPLETED vs REVIEW │
                                   └───────────────────────────────┘
```

---

## 2. Key Features

- **Shopify Taxonomy Ingestion (`import_taxonomy`)**: Imports official Shopify taxonomy categories, parent-child hierarchies, and attribute sets (Color, Material, Room Type, Assembly).
- **Catalog Ingestion (`import_products`)**: Robustly parses Excel catalogs (`Product List.xlsx`), mapping fields (`Product Number` &rarr; `external_id`, `Product Name` &rarr; `title`, `Product Description ` &rarr; `description`, `Category + Subcategory` &rarr; `product_type`, `Image 1` &rarr; `image_url`).
- **Classifier with Dynamic Weight Renormalization (`ProductClassifier`)**:
  - Scores term overlap across title (40%), description (30%), product type (20%), and brand (10%).
  - **Weight Renormalization**: If a signal is missing (e.g. absent description or missing sub-category), the remaining weights are automatically renormalized to sum to 1.0 rather than penalizing the score.
  - **Image Availability Handling**: Checks image existence gracefully, falling back to text-only scoring and logging `"Image unavailable"`.
  - **Attribute Extraction**: Matches color and material attributes against taxonomy definitions.
- **Batch Processing & Resumability (`process_products`)**:
  - Processes `PENDING` and `FAILED` items.
  - Re-running the command skips already `COMPLETED` and `APPROVED` products.
  - Per-item exception isolation prevents single bad rows from crashing the entire batch.
- **Interactive Review UI**:
  - **Dashboard**: Real-time KPI cards, confidence distribution, and interactive batch processing trigger.
  - **Product Catalogue**: Tabbed filtering by status (`ALL`, `COMPLETED`, `MANUAL_REVIEW`, `APPROVED`, `PENDING`, `FAILED`), search, and sorting.
  - **Product Detail & Review**: Full metadata display, broken-image fallback placeholder, confidence indicator, alternative category suggestions, and live searchable category picker modal.

---

## 3. Quickstart with Docker Compose

### Prerequisites
- Docker and Docker Compose installed.

### Step 1: Start the services
```bash
docker-compose up --build -d
```

### Step 2: Apply database migrations
```bash
docker-compose exec web python manage.py migrate
```

### Step 3: Import Shopify Taxonomy
```bash
docker-compose exec web python manage.py import_taxonomy
```

### Step 4: Ingest Product Catalog
```bash
docker-compose exec web python manage.py import_products "Product List.xlsx"
```

### Step 5: Run Batch Classification
```bash
docker-compose exec web python manage.py process_products --batch-size 100
```

### Step 6: Access the Web Application & Database UI
- **Dashboard**: `http://localhost:8000/`
- **Product List**: `http://localhost:8000/products/`
- **Django Admin**: `http://localhost:8000/admin/`
- **Adminer (Database UI)**: `http://localhost:8080/`
  - **System**: PostgreSQL
  - **Server**: `postgres`
  - **Username**: `postgres`
  - **Password**: `postgres`
  - **Database**: `shopify_classifier`

---

## 4. Local Development (Without Docker)

```bash
# 1. Create and activate virtual environment
python3 -m venv venv
source venv/bin/activate

# 2. Install dependencies
pip install -r requirements.txt

# 3. Configure environment variables (or rely on defaults in settings.py)
export DATABASE_NAME=shopify_classifier
export DATABASE_USER=postgres
export DATABASE_PASSWORD=postgres
export DATABASE_HOST=localhost
export DATABASE_PORT=5432
export AUTO_APPROVE_THRESHOLD=0.85

# 4. Migrate and run
python manage.py migrate
python manage.py import_taxonomy
python manage.py import_products "Product List.xlsx"
python manage.py process_products --batch-size 100
python manage.py runserver 0.0.0.0:8000
```

---

## 5. Running Automated Tests

Run the full test suite with Django's test runner:
```bash
python manage.py test
```
Or via Docker:
```bash
docker-compose exec web python manage.py test
```

### Test Coverage Includes:
- **Import Tests (`tests/test_import.py`)**: Valid row parsing, missing required `external_id`, missing optional fields (`description`, `sub-category`), duplicate SKU idempotency.
- **Classification Tests (`tests/test_classifier.py`)**: High confidence matches (&ge; 0.85), low confidence matches (&lt; 0.85), dynamic weight renormalization on missing description, broken image fault tolerance, attribute extraction.
- **View & Action Tests (`tests/test_views.py`)**: Dashboard metrics, catalog filtering, Approve action, Change Category action, Retry action, taxonomy search endpoint.
- **Batch Tests (`tests/test_batch.py`)**: Command resumability, skipping approved/completed items, retrying pending/failed items.

---

## 6. Live Interview Demo Script (~5–10 min)

1. **Import Catalog**: Run `python manage.py import_products "Product List.xlsx"` &rarr; show total data rows imported (~4,999) with all items initialized as `PENDING`.
2. **Process Batch**: Click **"Process Next 100 Products"** on the Dashboard or run `python manage.py process_products --batch-size 100` &rarr; observe real-time progress and statuses populate.
3. **Inspect High-Confidence Item**: Open a clearly named item (e.g. *Empower Channel Tufted Performance Velvet Sofa*) &rarr; observe `COMPLETED` status, confidence score (&ge; 0.85), and extracted attributes (*Color: Blue*, *Material: Velvet*).
4. **Inspect Low-Confidence Item**: Filter catalog by **Manual Review** or open a product with missing `Product Sub Category` &rarr; observe `MANUAL_REVIEW` status, confidence score (&lt; 0.85), and 3 alternative category suggestions.
5. **Approve / Change Category**:
   - Click **Approve Suggestion** &rarr; status updates to `APPROVED`.
   - Click **Change Category...** &rarr; search taxonomy modal (e.g. "Armchairs"), select category &rarr; status updates to `APPROVED` with new category.
6. **Broken Image Fallback**: Open an item with an unreachable or invalid image URL &rarr; observe that the UI gracefully renders a placeholder without breaking and classifier logs `"Image unavailable"`.
7. **Batch Resumability**: Re-run `python manage.py process_products` &rarr; observe that already `COMPLETED` and `APPROVED` rows are skipped automatically.

---

## 7. Design Decisions & Honest Limitations

### Design Decisions
- **Weight Renormalization**: Instead of penalizing products with missing descriptions or subcategories (which is common in raw vendor feeds), the engine redistributes weights to the available signals.
- **Decoupled Architecture**: `ProductClassifier` inherits from `BaseClassifier`, making it easy to swap in an LLM or embedding model without changing database models or views.
- **Resumability by Query Filter**: Filtering by `PENDING` / `FAILED` guarantees native resumability without requiring complex job state trackers for the prototype.

### Honest Limitations
- **Scoring Heuristic**: The current classifier uses term overlap and synonym matching rather than a deep learning language model.
- **Thresholds**: `AUTO_APPROVE_THRESHOLD = 0.85` is an illustrative prototype heuristic and should be calibrated on a validated evaluation set in production.
- **Synchronous Web Batch**: Web-triggered batches run in synchronous slices; for enterprise scale, a dedicated distributed queue is recommended.

---

## 8. Future Improvements Roadmap

1. **Background Worker Queue**: Integrate Celery and Redis to handle asynchronous imports and distributed background processing for 100,000+ SKU catalogs.
2. **LLM Classification Engine**: Plug in OpenAI GPT-4o or Claude 3.5 via `BaseClassifier` for semantic understanding of complex descriptions.
3. **Multimodal Visual Embeddings**: Extract image embeddings with CLIP / ResNet to classify products from photos when textual descriptions are ambiguous.
4. **Active Learning Feedback Loop**: Utilize human corrections from the Manual Review UI as few-shot training examples to continually improve classification accuracy.
5. **Observability**: Add Prometheus metrics and OpenTelemetry tracing for classification latency and confidence drift tracking.
