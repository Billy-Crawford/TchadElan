"""Routes back-office éditorial (/api/v1/admin/)."""

from rest_framework.routers import DefaultRouter

from apps.knowledge.views import (
    ArticleAdminViewSet,
    CareerAdminViewSet,
    GuideResourceAdminViewSet,
    ProgramAdminViewSet,
    SchoolAdminViewSet,
    SchoolSubmissionAdminViewSet,
)

router = DefaultRouter()
router.register("programs", ProgramAdminViewSet, basename="admin-program")
router.register("careers", CareerAdminViewSet, basename="admin-career")
router.register("schools", SchoolAdminViewSet, basename="admin-school")
router.register("submissions", SchoolSubmissionAdminViewSet, basename="admin-submission")
router.register("guides", GuideResourceAdminViewSet, basename="admin-guide")
router.register("articles", ArticleAdminViewSet, basename="admin-article")

urlpatterns = router.urls
