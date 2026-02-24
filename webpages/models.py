from django.conf import settings
from django.core.validators import MinValueValidator, MaxValueValidator
from django.db import models
from django.db.models import Max


class TaskBase(models.Model):
    """
    Shared fields for Task and TaskRevision.
    """

    class Status(models.TextChoices):
        BRIEF_RECEIVED = "brief_received", "Brief Received"
        IDEATION = "ideation", "Ideation"
        DESIGNING = "designing", "Designing"
        INTERNAL_REVIEW = "internal_review", "Internal Review"
        CLIENT_REVIEW = "client_review", "Client Review"
        REVISION = "revision", "Revision"
        APPROVED = "approved", "Approved"
        PUBLISHED = "published", "Published"

    class Priority(models.TextChoices):
        LOW = "low", "Low"
        MEDIUM = "medium", "Medium"
        HIGH = "high", "High"
        URGENT = "urgent", "Urgent"

    task_name = models.CharField(max_length=255)
    task_description = models.TextField(blank=True)

    assigned_to = models.ManyToManyField(
        settings.AUTH_USER_MODEL,
        related_name="%(class)s_assignees",
        blank=True,
    )

    status = models.CharField(
        max_length=30,
        choices=Status.choices,
        default=Status.BRIEF_RECEIVED,
        db_index=True,
    )
    priority = models.CharField(
        max_length=10,
        choices=Priority.choices,
        default=Priority.MEDIUM,
        db_index=True,
    )

    due_date = models.DateField(null=True, blank=True, db_index=True)

    created_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="%(class)s_created_by",
    )

    # Weightage: numeric score for effort/importance/complexity (1–100)
    weightage = models.PositiveSmallIntegerField(
        default=50,  # change to 1 if you really want
        validators=[MinValueValidator(1), MaxValueValidator(100)],
        help_text="1–100 weightage score for task complexity/effort.",
        db_index=True,
    )

    class Meta:
        abstract = True


class Task(TaskBase):
    """
    Live task (current state)
    """
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    def __str__(self):
        return self.task_name


class TaskRevision(TaskBase):
    """
    Versioned snapshot of Task.
    Stores BOTH previous and new assignees for clear reassignment history.
    """

    class EventType(models.TextChoices):
        CREATED = "created", "Created"
        REVISION_REQUESTED = "revision_requested", "Revision Requested"
        REASSIGNED = "reassigned", "Reassigned"
        STATUS_CHANGED = "status_changed", "Status Changed"
        UPDATED = "updated", "Updated"
        COMMENT = "comment", "Comment"

    task = models.ForeignKey(Task, on_delete=models.CASCADE, related_name="revisions")

    revision_no = models.PositiveIntegerField(default=1)

    event_type = models.CharField(
        max_length=30,
        choices=EventType.choices,
        default=EventType.UPDATED,
        db_index=True,
    )

    actor = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="task_revision_actions",
    )

    previous_assigned_to = models.ManyToManyField(
        settings.AUTH_USER_MODEL,
        related_name="task_revision_previous_assignees",
        blank=True,
    )

    note = models.TextField(blank=True)
    meta = models.JSONField(default=dict, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-created_at"]  # latest first
        constraints = [
            models.UniqueConstraint(fields=["task", "revision_no"], name="unique_task_revision_no")
        ]

    def save(self, *args, **kwargs):
        # Auto-increment revision_no per task if not set or default 1 on new row
        if self.pk is None and (self.revision_no is None or self.revision_no == 1):
            last_no = (
                TaskRevision.objects.filter(task=self.task)
                .aggregate(mx=Max("revision_no"))
                .get("mx")
            )
            self.revision_no = (last_no or 0) + 1
        super().save(*args, **kwargs)

    def __str__(self):
        task_id = self.task_id or "-"
        return f"Task#{task_id} Rev{self.revision_no} ({self.event_type})"