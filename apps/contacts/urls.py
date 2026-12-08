"""Routes élève & consentement parental (/api/v1/contacts/)."""

from django.urls import path

from apps.contacts.views import (
    ParentalConsentConfirmView,
    StudentConfirmEnrollmentView,
    StudentContactRequestDetailView,
    StudentContactRequestListCreateView,
)

urlpatterns = [
    path("", StudentContactRequestListCreateView.as_view(), name="contact-list-create"),
    path("consent/confirm/", ParentalConsentConfirmView.as_view(), name="parent-consent-confirm"),
    path("<uuid:pk>/", StudentContactRequestDetailView.as_view(), name="contact-detail"),
    path(
        "<uuid:pk>/confirm-enrollment/",
        StudentConfirmEnrollmentView.as_view(),
        name="contact-confirm-enrollment",
    ),
]
