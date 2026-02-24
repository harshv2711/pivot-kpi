from django.conf import settings
from django.core.validators import MinValueValidator, MaxValueValidator
from django.db import models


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
        blank=True
    )

    status = models.CharField(max_length=30, choices=Status.choices, default=Status.BRIEF_RECEIVED)
    priority = models.CharField(max_length=10, choices=Priority.choices, default=Priority.MEDIUM)

    due_date = models.DateField(null=True, blank=True)

    created_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True, blank=True,
        related_name="%(class)s_created_by"
    )

    # ✅ Weightage: numeric score for effort/importance/complexity
    # Option A (recommended): 1–100
    weightage = models.PositiveSmallIntegerField(
        default=1,
        validators=[MinValueValidator(1), MaxValueValidator(100)],
        help_text="1–100 weightage score for task complexity/effort."
    )

    class Meta:
        abstract = True


class Task(TaskBase):
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    def __str__(self):
        return self.task_name


class TaskRevision(TaskBase):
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
        default=EventType.UPDATED
    )

    actor = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True, blank=True,
        related_name="task_revision_actions"
    )

    previous_assigned_to = models.ManyToManyField(
        settings.AUTH_USER_MODEL,
        related_name="task_revision_previous_assignees",
        blank=True
    )

    note = models.TextField(blank=True)
    meta = models.JSONField(default=dict, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["created_at"]
        constraints = [
            models.UniqueConstraint(fields=["task", "revision_no"], name="unique_task_revision_no")
        ]

    def __str__(self):
        return f"Task#{self.task_id} Rev{self.revision_no} ({self.event_type})"