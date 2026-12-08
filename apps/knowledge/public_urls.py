"""Routes publiques sans authentification (/api/v1/public/)."""

from django.urls import path

from apps.knowledge.views import (
    PublicArticleDetailView,
    PublicArticleListView,
    PublicCareerDetailView,
    PublicCareerListView,
    PublicProgramDetailView,
    PublicProgramListView,
    PublicSchoolDetailView,
    PublicSchoolListView,
)

urlpatterns = [
    path("programs/", PublicProgramListView.as_view(), name="public-program-list"),
    path("programs/<slug:slug>/", PublicProgramDetailView.as_view(), name="public-program-detail"),
    path("careers/", PublicCareerListView.as_view(), name="public-career-list"),
    path("careers/<slug:slug>/", PublicCareerDetailView.as_view(), name="public-career-detail"),
    path("schools/", PublicSchoolListView.as_view(), name="public-school-list"),
    path("schools/<slug:slug>/", PublicSchoolDetailView.as_view(), name="public-school-detail"),
    path("articles/", PublicArticleListView.as_view(), name="public-article-list"),
    path("articles/<slug:slug>/", PublicArticleDetailView.as_view(), name="public-article-detail"),
]
