from django.contrib import admin
from django.urls import path, include
from rest_framework import permissions
from drf_yasg.views import get_schema_view
from drf_yasg import openapi
from django.views.decorators.csrf import ensure_csrf_cookie
from django.views.generic import TemplateView

schema_view = get_schema_view(
    openapi.Info(title="Auth API", default_version='v1'),
    public=True,
    permission_classes=(permissions.AllowAny,),
)

urlpatterns = [
    path('admin/', admin.site.urls),
    path('api/', include('authentication.urls')),
]

urlpatterns += [
    path('swagger.json', schema_view.without_ui(cache_timeout=0), name='schema-json'),
    path('swagger.yaml', schema_view.without_ui(cache_timeout=0), name='schema-yaml'),
    path('swagger/', ensure_csrf_cookie(schema_view.with_ui('swagger', cache_timeout=0)), name='schema-swagger-ui'),
    path('', ensure_csrf_cookie(schema_view.with_ui('redoc', cache_timeout=0)), name='schema-redoc'),
    path('test-client/', ensure_csrf_cookie(TemplateView.as_view(template_name='test_client.html')), name='test-client'),
]
