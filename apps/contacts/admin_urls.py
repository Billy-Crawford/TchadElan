"""Routes admin demandes de contact (/api/v1/admin/contacts/)."""

from django.urls import path

from apps.contacts.views import (
    AdminContactRequestDetailView,
    AdminContactRequestListView,
    AdminContactStatusUpdateView,
    AdminContactTransmitView,
)

urlpatterns = [
    path("", AdminContactRequestListView.as_view(), name="admin-contact-list"),
    path("<uuid:pk>/", AdminContactRequestDetailView.as_view(), name="admin-contact-detail"),
    path("<uuid:pk>/transmit/", AdminContactTransmitView.as_view(), name="admin-contact-transmit"),
    path("<uuid:pk>/status/", AdminContactStatusUpdateView.as_view(), name="admin-contact-status"),
]
