from django.db.models import Max
from .models import Task, TaskRevision

def create_revision_snapshot(task: Task, *, actor=None, event_type="revision_requested", note="", meta=None, new_assignees=None):
    last_no = task.revisions.aggregate(m=Max("revision_no"))["m"] or 0
    next_no = last_no + 1

    rev = TaskRevision.objects.create(
        task=task,
        revision_no=next_no,
        event_type=event_type,
        actor=actor,
        note=note,
        meta=meta or {},

        # snapshot same attributes
        task_name=task.task_name,
        task_description=task.task_description,
        status=task.status,
        priority=task.priority,
        due_date=task.due_date,
        created_by=task.created_by,
    )

    # snapshot assignees OR override with new ones
    if new_assignees is None:
        rev.assigned_to.set(task.assigned_to.all())
    else:
        rev.assigned_to.set(new_assignees)

    return rev