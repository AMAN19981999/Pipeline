from django.urls import include, path
from rest_framework.routers import DefaultRouter

from apps.pipelines.views import ExecutionViewSet, PipelineViewSet

router = DefaultRouter()
router.register("pipelines", PipelineViewSet, basename="pipeline")
router.register("executions", ExecutionViewSet, basename="execution")

urlpatterns = [
    path("", include(router.urls)),
]
