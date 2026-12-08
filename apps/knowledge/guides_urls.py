"""Routes des guides de candidature (/api/v1/guides/)."""

from django.urls import path

from apps.knowledge.views import GuideResourceDetailView, GuideResourceListView

urlpatterns = [
    path("", GuideResourceListView.as_view(), name="guide-list"),
    path("<slug:slug>/", GuideResourceDetailView.as_view(), name="guide-detail"),
]
