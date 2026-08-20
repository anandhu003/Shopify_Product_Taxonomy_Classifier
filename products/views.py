from django.shortcuts import render, get_object_or_404
from django.core.paginator import Paginator
from django.db.models import Count, Q, Avg
from django.views.decorators.csrf import ensure_csrf_cookie
from .models import Product
from classification.models import Classification, ClassificationStatus
from taxonomy.models import TaxonomyCategory

@ensure_csrf_cookie
def dashboard(request):
    """
    Overview dashboard with status counts, metrics, and quick actions.
    """
    total_products = Product.objects.count()
    status_counts = {
        'PENDING': 0,
        'PROCESSING': 0,
        'COMPLETED': 0,
        'MANUAL_REVIEW': 0,
        'FAILED': 0,
        'APPROVED': 0,
    }
    
    counts_qs = Classification.objects.values('status').annotate(count=Count('status'))
    for item in counts_qs:
        status_counts[item['status']] = item['count']

    classified_count = status_counts['COMPLETED'] + status_counts['APPROVED'] + status_counts['MANUAL_REVIEW']
    avg_confidence = Classification.objects.filter(
        status__in=[ClassificationStatus.COMPLETED, ClassificationStatus.APPROVED, ClassificationStatus.MANUAL_REVIEW]
    ).aggregate(avg_conf=Avg('confidence'))['avg_conf'] or 0.0

    recent_products = Product.objects.select_related('classification', 'classification__category').order_by('-updated_at')[:8]

    context = {
        'total_products': total_products,
        'status_counts': status_counts,
        'classified_count': classified_count,
        'avg_confidence': round(avg_confidence * 100, 1),
        'recent_products': recent_products,
        'pending_count': status_counts['PENDING'] + status_counts['FAILED'],
    }
    return render(request, 'dashboard.html', context)


@ensure_csrf_cookie
def product_list(request):
    """
    Product catalogue view with tabbed status filters, search, and pagination.
    """
    status_filter = request.GET.get('status', 'ALL').upper()
    search_query = request.GET.get('q', '').strip()
    sort_by = request.GET.get('sort', '-created_at')

    queryset = Product.objects.select_related('classification', 'classification__category').all()

    if status_filter != 'ALL' and status_filter in ClassificationStatus.values:
        queryset = queryset.filter(classification__status=status_filter)

    if search_query:
        queryset = queryset.filter(
            Q(title__icontains=search_query) |
            Q(external_id__icontains=search_query) |
            Q(product_type__icontains=search_query) |
            Q(classification__category__name__icontains=search_query)
        )

    if sort_by in ['-created_at', 'created_at', '-classification__confidence', 'classification__confidence', 'title']:
        queryset = queryset.order_by(sort_by)
    else:
        queryset = queryset.order_by('-created_at')

    paginator = Paginator(queryset, 25)
    page_number = request.GET.get('page', 1)
    page_obj = paginator.get_page(page_number)

    filter_counts = {
        'ALL': Product.objects.count(),
        'PENDING': Classification.objects.filter(status=ClassificationStatus.PENDING).count(),
        'COMPLETED': Classification.objects.filter(status=ClassificationStatus.COMPLETED).count(),
        'MANUAL_REVIEW': Classification.objects.filter(status=ClassificationStatus.MANUAL_REVIEW).count(),
        'APPROVED': Classification.objects.filter(status=ClassificationStatus.APPROVED).count(),
        'FAILED': Classification.objects.filter(status=ClassificationStatus.FAILED).count(),
    }

    context = {
        'page_obj': page_obj,
        'current_status': status_filter,
        'search_query': search_query,
        'sort_by': sort_by,
        'filter_counts': filter_counts,
    }
    return render(request, 'products/list.html', context)


@ensure_csrf_cookie
def product_detail(request, pk):
    """
    Product detail & manual review view.
    """
    product = get_object_or_404(
        Product.objects.prefetch_related(
            'classification__classification_attributes__attribute',
            'classification__classification_attributes__attribute_value',
            'classification__alternative_categories__category'
        ).select_related('classification', 'classification__category'),
        pk=pk
    )
    
    classification = getattr(product, 'classification', None)
    alternatives = classification.alternative_categories.all() if classification else []
    attributes = classification.classification_attributes.all() if classification else []

    all_categories = TaxonomyCategory.objects.order_by('path')[:100]

    context = {
        'product': product,
        'classification': classification,
        'alternatives': alternatives,
        'attributes': attributes,
        'all_categories': all_categories,
    }
    return render(request, 'products/detail.html', context)
