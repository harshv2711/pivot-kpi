# webpages/admin.py
from django.contrib import admin
from .models import Task, TaskRevision

admin.site.site_header = "KPI Dashboard Admin"
admin.site.site_title = "KPI Dashboard Admin"
admin.site.index_title = "Administration"


class TaskRevisionInline(admin.TabularInline):
    model = TaskRevision
    extra = 0
    show_change_link = True

    filter_horizontal = ("previous_assigned_to", "assigned_to")

    fields = (
        "revision_no",
        "event_type",
        "actor",
        "task_name",
        "status",
        "priority",
        "weightage",
        "due_date",
        "previous_assigned_to",
        "assigned_to",
        "note",
        "created_at",
    )
    readonly_fields = ("created_at",)


@admin.register(Task)
class TaskAdmin(admin.ModelAdmin):
    list_display = (
        "id",
        "task_name",
        "status",
        "priority",
        "weightage",
        "due_date",
        "created_by",
        "created_at",
        "updated_at",
    )
    list_filter = ("status", "priority")
    search_fields = ("task_name", "task_description", "created_by__username", "created_by__email")
    ordering = ("-created_at",)

    filter_horizontal = ("assigned_to",)

    fieldsets = (
        ("Task", {"fields": ("task_name", "task_description")}),
        ("Workflow", {"fields": ("status", "priority", "weightage", "due_date")}),
        ("People", {"fields": ("assigned_to", "created_by")}),
        ("System", {"fields": ("created_at", "updated_at")}),
    )
    readonly_fields = ("created_at", "updated_at")

    inlines = [TaskRevisionInline]


@admin.register(TaskRevision)
class TaskRevisionAdmin(admin.ModelAdmin):
    list_display = (
        "id",
        "task",
        "revision_no",
        "event_type",
        "status",
        "priority",
        "weightage",
        "due_date",
        "actor",
        "created_at",
    )
    list_filter = ("event_type", "status", "priority")
    search_fields = ("task__task_name", "task_name", "note", "actor__username", "actor__email")
    ordering = ("-created_at",)

    filter_horizontal = ("previous_assigned_to", "assigned_to")

    fieldsets = (
        ("Link", {"fields": ("task", "revision_no")}),
        ("Event", {"fields": ("event_type", "actor", "note")}),
        ("Snapshot", {"fields": ("task_name", "task_description", "status", "priority", "weightage", "due_date")}),
        ("Assignment History", {"fields": ("previous_assigned_to", "assigned_to")}),
        ("Extra", {"fields": ("meta",)}),
        ("System", {"fields": ("created_at",)}),
    )
    readonly_fields = ("created_at",)

    def save_model(self, request, obj, form, change):
        if not obj.actor_id:
            obj.actor = request.user
        super().save_model(request, obj, form, change)