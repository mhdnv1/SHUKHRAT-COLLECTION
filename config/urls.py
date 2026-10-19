from django.contrib import admin
from django.urls import path, include
from django.views.generic.base import RedirectView
from django.conf import settings
from django.conf.urls.static import static
from rest_framework.routers import DefaultRouter
from shop.api import ProductViewSet, CategoryViewSet, bootstrap
from shop.views import storefront
from shop.assistant import assistant_config, assistant_chat
router=DefaultRouter()
router.register('products',ProductViewSet,basename='product')
router.register('categories',CategoryViewSet,basename='category')
urlpatterns=[path('api/v1/assistant/config/',assistant_config),path('api/v1/assistant/chat/',assistant_chat),path('admin/',admin.site.urls),path('api/v1/bootstrap/',bootstrap),path('api/v1/',include(router.urls)),path('',storefront),path('<str:filename>',storefront)]
if not settings.DEBUG:
    urlpatterns += [path('assets/<path:path>',RedirectView.as_view(url=settings.STATIC_URL+'assets/%(path)s',permanent=False))]
if settings.DEBUG:
    urlpatterns += static('/assets/',document_root=settings.BASE_DIR/'assets')
    urlpatterns += static(settings.MEDIA_URL,document_root=settings.MEDIA_ROOT)
