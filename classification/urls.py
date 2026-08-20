from django.urls import path
from . import views

app_name = 'classification'

urlpatterns = [
    path('products/<int:pk>/approve/', views.approve_classification, name='approve'),
    path('products/<int:pk>/change-category/', views.change_category, name='change_category'),
    path('products/<int:pk>/review/', views.send_to_review, name='review'),
    path('products/<int:pk>/retry/', views.retry_classification, name='retry'),
    path('taxonomy/search/', views.search_taxonomy, name='search_taxonomy'),
    path('process/', views.trigger_batch_processing, name='process_batch'),
]
