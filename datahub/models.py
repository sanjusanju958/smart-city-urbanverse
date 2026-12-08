"""
UrbanVerse - DataHub Models
Phase 6: Dataset Management, Storage, Processing, and Quality Validation.
"""

from django.db import models
from django.conf import settings
from django.core.exceptions import ValidationError


class Dataset(models.Model):
    """
    Municipal civic dataset supporting CSV and Excel XLSX formats.
    Original file is preserved immutably.
    """

    class Category(models.TextChoices):
        TRANSPORTATION = "TRANSPORTATION", "Transportation & Transit"
        POPULATION = "POPULATION", "Population & Demographics"
        ENVIRONMENT = "ENVIRONMENT", "Environment & Air Quality"
        WATER = "WATER", "Water Supply & Quality"
        WASTE = "WASTE", "Solid Waste Management"
        ENERGY = "ENERGY", "Energy & Power Grids"
        INFRASTRUCTURE = "INFRASTRUCTURE", "Urban Infrastructure"
        OTHER = "OTHER", "Other Urban Data"

    class FileType(models.TextChoices):
        CSV = "CSV", "Comma-Separated Values (.csv)"
        XLSX = "XLSX", "Excel Spreadsheet (.xlsx)"

    class Status(models.TextChoices):
        UPLOADED = "UPLOADED", "Uploaded"
        PROCESSING = "PROCESSING", "Processing"
        PROCESSED = "PROCESSED", "Processed & Ingested"
        VALIDATED = "VALIDATED", "Quality Validated"
        CLEANED = "CLEANED", "Cleaned & Normalized"
        FAILED = "FAILED", "Processing Failed"

    title = models.CharField(max_length=200, help_text="Dataset display title.")
    description = models.TextField(blank=True, help_text="Contextual description of dataset contents and scope.")
    category = models.CharField(
        max_length=40,
        choices=Category.choices,
        default=Category.TRANSPORTATION,
        help_text="Urban domain categorization.",
    )
    city = models.ForeignKey(
        "core.City",
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="datasets",
        help_text="Associated municipal jurisdiction.",
    )
    data_source = models.CharField(
        max_length=200,
        help_text="Agency, sensor array, or civic department providing this data.",
    )
    file = models.FileField(
        upload_to="datasets/%Y/%m/",
        help_text="Original uploaded dataset file.",
    )
    original_filename = models.CharField(max_length=255, help_text="Original user filename.")
    file_size = models.BigIntegerField(default=0, help_text="File size in bytes.")
    file_type = models.CharField(max_length=10, choices=FileType.choices, default=FileType.CSV)
    status = models.CharField(max_length=20, choices=Status.choices, default=Status.UPLOADED)
    processing_error = models.TextField(blank=True, help_text="Failure reason if ingestion fails.")

    row_count = models.IntegerField(default=0, help_text="Total data rows detected.")
    column_count = models.IntegerField(default=0, help_text="Total data columns detected.")
    columns_schema = models.JSONField(
        default=dict,
        blank=True,
        help_text="Schema definition including column names, detected dtypes, and sample values.",
    )

    uploaded_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="uploaded_datasets",
    )
    is_public = models.BooleanField(
        default=False,
        help_text="Flag indicating whether this dataset is approved for public transparency viewing.",
    )
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        verbose_name = "Dataset"
        verbose_name_plural = "Datasets"
        ordering = ["-created_at"]
        indexes = [
            models.Index(fields=["category"]),
            models.Index(fields=["status"]),
            models.Index(fields=["created_at"]),
            models.Index(fields=["is_public"]),
        ]

    def __str__(self):
        city_str = f" - {self.city.name}" if self.city else ""
        return f"{self.title}{city_str} ({self.get_category_display()})"

    @property
    def file_size_display(self) -> str:
        """Formats byte count into human-readable string."""
        size = self.file_size
        for unit in ["B", "KB", "MB", "GB"]:
            if size < 1024.0 or unit == "GB":
                return f"{size:.1f} {unit}"
            size /= 1024.0
        return f"{self.file_size} B"

    @property
    def active_file(self):
        """Returns the latest cleaned version file if available, otherwise original file."""
        latest_cleaned = self.versions.filter(version_type=DatasetVersion.VersionType.CLEANED).order_by("-version_number").first()
        if latest_cleaned and latest_cleaned.file:
            return latest_cleaned.file
        return self.file


class DatasetVersion(models.Model):
    """
    Separate versioned dataset files (e.g. Cleaned, Normalized, or Transformed).
    Ensures original uploaded raw files are never overwritten.
    """

    class VersionType(models.TextChoices):
        ORIGINAL = "ORIGINAL", "Original Raw Upload"
        CLEANED = "CLEANED", "Cleaned & Sanitized"
        TRANSFORMED = "TRANSFORMED", "Engineered & Aggregated"

    dataset = models.ForeignKey(Dataset, on_delete=models.CASCADE, related_name="versions")
    version_number = models.PositiveIntegerField(default=1)
    version_type = models.CharField(max_length=20, choices=VersionType.choices, default=VersionType.CLEANED)
    file = models.FileField(upload_to="datasets/versions/%Y/%m/")
    row_count = models.IntegerField(default=0)
    column_count = models.IntegerField(default=0)
    cleaning_operations = models.JSONField(
        default=list,
        blank=True,
        help_text="Detailed audit list of cleaning actions performed to create this version.",
    )
    created_by = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        verbose_name = "Dataset Version"
        verbose_name_plural = "Dataset Versions"
        ordering = ["dataset", "-version_number"]
        unique_together = ("dataset", "version_number")

    def __str__(self):
        return f"{self.dataset.title} v{self.version_number} ({self.get_version_type_display()})"


class DataValidationReport(models.Model):
    """
    Automated data hygiene and schema validation report.
    Tracks record health, missing values, duplicates, and row-level issues.
    """

    dataset = models.ForeignKey(Dataset, on_delete=models.CASCADE, related_name="validation_reports")
    version = models.ForeignKey(
        DatasetVersion,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="validation_reports",
    )
    total_records = models.IntegerField(default=0)
    valid_records = models.IntegerField(default=0)
    invalid_records = models.IntegerField(default=0)
    missing_values_count = models.IntegerField(default=0)
    duplicate_rows_count = models.IntegerField(default=0)
    quality_score = models.DecimalField(
        max_digits=5,
        decimal_places=2,
        default=100.00,
        help_text="Composite data quality score percentage (0.00 - 100.00%).",
    )
    column_summary = models.JSONField(
        default=dict,
        blank=True,
        help_text="Per-column metrics: missing count, unique count, detected data types.",
    )
    issues = models.JSONField(
        default=list,
        blank=True,
        help_text="List of validation warnings and errors with row index and error detail.",
    )
    validated_by = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        verbose_name = "Data Validation Report"
        verbose_name_plural = "Data Validation Reports"
        ordering = ["-created_at"]

    def __str__(self):
        return f"Validation for {self.dataset.title} ({self.quality_score}% Quality)"
