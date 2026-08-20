from django.contrib import admin
from django.urls import path, include
from products.views import dashboard

urlpatterns = [
    path('admin/', admin.site.urls),
    path('', dashboard, name='dashboard'),
    path('products/', include('products.urls', namespace='products')),
    path('api/', include('classification.urls', namespace='classification')),
]
