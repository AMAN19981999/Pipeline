"""Root URL configuration for the Pipeline_Generation backend."""

from django.contrib import admin
from django.urls import include, path

urlpatterns = [
    path("admin/", admin.site.urls),
    path("api/", include("apps.pipelines.urls")),
]
