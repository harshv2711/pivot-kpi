# webpages/admin.py
from django.contrib import admin
from django.urls import reverse
from django.utils.html import format_html
from django.utils.safestring import mark_safe

from unfold.admin import ModelAdmin  # if using Unfold
from .models import Task, TaskRevision


@admin.register(Task)
class TaskAdmin(ModelAdmin):
    list_display = (
        "id", "task_name", "status", "priority", "weightage",
        "due_date", "created_by", "created_at", "updated_at"
    )
    list_filter = ("status", "priority")
    search_fields = ("task_name", "task_description", "created_by__username", "created_by__email")
    ordering = ("-created_at",)
    filter_horizontal = ("assigned_to",)

    readonly_fields = ("created_at", "updated_at", "revisions_table")

    fieldsets = (
        ("Task", {"fields": ("task_name", "task_description")}),
        ("Workflow", {"fields": ("status", "priority", "weightage", "due_date")}),
        ("People", {"fields": ("assigned_to", "created_by")}),
        ("Revisions", {"fields": ("revisions_table",)}),  # ✅ tabular display here
        ("System", {"fields": ("created_at", "updated_at")}),
    )

    def revisions_table(self, obj: Task):
        if not obj or not obj.pk:
            return "Save the task first to view revisions."

        qs = obj.revisions.select_related("actor").order_by("-created_at")[:25]

        rows = []
        for r in qs:
            url = reverse("admin:webpages_taskrevision_change", args=[r.pk])
            rows.append(f"""
              <tr>
                <td><a href="{url}">Rev {r.revision_no}</a></td>
                <td>{r.event_type}</td>
                <td>{r.status}</td>
                <td>{r.priority}</td>
                <td>{getattr(r, "weightage", "")}</td>
                <td>{r.actor or "-"}</td>
                <td>{r.created_at.strftime("%d %b %Y, %I:%M %p")}</td>
              </tr>
            """)

        list_url = (
            reverse("admin:webpages_taskrevision_changelist")
            + f"?task__id__exact={obj.id}"
        )

        html = f"""
        <div style="margin: 8px 0 12px;">
          <a class="button" href="{list_url}">View all revisions</a>
        </div>

        <div style="overflow:auto; border:1px solid #e5e7eb; border-radius:10px;">
          <table style="width:100%; border-collapse:collapse;">
            <thead>
              <tr style="background:#f9fafb; text-align:left;">
                <th style="padding:10px; border-bottom:1px solid #e5e7eb;">Revision</th>
                <th style="padding:10px; border-bottom:1px solid #e5e7eb;">Event</th>
                <th style="padding:10px; border-bottom:1px solid #e5e7eb;">Status</th>
                <th style="padding:10px; border-bottom:1px solid #e5e7eb;">Priority</th>
                <th style="padding:10px; border-bottom:1px solid #e5e7eb;">Weightage</th>
                <th style="padding:10px; border-bottom:1px solid #e5e7eb;">Actor</th>
                <th style="padding:10px; border-bottom:1px solid #e5e7eb;">Created</th>
              </tr>
            </thead>
            <tbody>
              {''.join(rows) if rows else '<tr><td colspan="7" style="padding:10px;">No revisions yet.</td></tr>'}
            </tbody>
          </table>
        </div>
        """
        return mark_safe(html)

    revisions_table.short_description = "Task Revisions (latest 25)"


@admin.register(TaskRevision)
class TaskRevisionAdmin(ModelAdmin):
    list_display = (
        "id", "task", "revision_no", "event_type", "status",
        "priority", "weightage", "due_date", "actor", "created_at"
    )
    list_filter = ("event_type", "status", "priority")
    search_fields = ("task__task_name", "task_name", "note", "actor__username", "actor__email")
    ordering = ("-created_at",)
    filter_horizontal = ("previous_assigned_to", "assigned_to")

    readonly_fields = ("created_at",)

    def save_model(self, request, obj, form, change):
        if not obj.actor_id:
            obj.actor = request.user
        super().save_model(request, obj, form, change)