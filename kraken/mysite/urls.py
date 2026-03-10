"""URL configuration for the Kraken Energy Platform."""
from django.contrib import admin
from django.urls import include, path
from drf_spectacular.views import SpectacularAPIView, SpectacularSwaggerView

urlpatterns = [
    path('admin/', admin.site.urls),

    # Interactive API docs (Swagger UI at /api/docs/)
    path('api/schema/', SpectacularAPIView.as_view(), name='schema'),
    path('api/docs/', SpectacularSwaggerView.as_view(url_name='schema'), name='swagger-ui'),

    # REST API
    path('api/auth/', include('accounts.urls')),
    path('api/', include('meters.urls')),
    path('api/', include('tariffs.urls')),
    path('api/', include('billing.urls')),

    # Web dashboard
    path('', include('dashboard.urls')),
]
