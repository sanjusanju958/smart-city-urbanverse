"""
UrbanVerse - DataHub URL Configuration
Phase 6: Dataset Ingestion, Quality Validation, and Data Cleaning.
"""

from django.urls import path
from . import views

app_name = "datahub"

urlpatterns = [
    # Dataset Management
    path("", views.dataset_list_view, name="dataset_list"),
    path("seed/", views.seed_analyst_data_view, name="seed_analyst_data"),
    path("upload/", views.dataset_upload_view, name="dataset_upload"),
    path("<int:pk>/", views.dataset_detail_view, name="dataset_detail"),
    path("<int:pk>/download/", views.dataset_download_view, name="dataset_download"),
    path("<int:pk>/versions/<int:version_pk>/download/", views.dataset_version_download_view, name="dataset_version_download"),
    path("<int:pk>/edit/", views.dataset_edit_view, name="dataset_edit"),
    path("<int:pk>/delete/", views.dataset_delete_view, name="dataset_delete"),
    path("<int:pk>/clean/", views.dataset_clean_view, name="dataset_clean"),

    # Data Validation
    path("validation/", views.validation_list_view, name="validation_list"),
    path("validation/run/<int:pk>/", views.validation_run_view, name="validation_run"),
    path("validation/<int:pk>/", views.validation_detail_view, name="validation_detail"),
]

