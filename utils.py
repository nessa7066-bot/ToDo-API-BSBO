from datetime import datetime, timezone
from typing import Optional

def calculate_urgency(deadline_at: Optional[datetime]) -> bool:
    if deadline_at is None:
        return False
    now = datetime.now(timezone.utc)
    if deadline_at.tzinfo is None:
        deadline_at = deadline_at.replace(tzinfo=timezone.utc)
    days_until = (deadline_at - now).days
    return days_until <= 3

def calculate_quadrant(is_important: bool, is_urgent: bool) -> str:
    if is_important and is_urgent:
        return "Q1"
    elif is_important and not is_urgent:
        return "Q2"
    elif not is_important and is_urgent:
        return "Q3"
    return "Q4"

def calculate_days_until_deadline(deadline_at: Optional[datetime]) -> Optional[int]:
    if deadline_at is None:
        return None
    now = datetime.now(timezone.utc)
    if deadline_at.tzinfo is None:
        deadline_at = deadline_at.replace(tzinfo=timezone.utc)
    return (deadline_at - now).days

def is_task_overdue(deadline_at: Optional[datetime], completed: bool) -> bool:
    if deadline_at is None or completed:
        return False
    now = datetime.now(timezone.utc)
    if deadline_at.tzinfo is None:
        deadline_at = deadline_at.replace(tzinfo=timezone.utc)
    return deadline_at < now

def enrich_task_with_deadline_info(task) -> dict:
    return {
        "id": task.id,
        "title": task.title,
        "description": task.description,
        "is_important": task.is_important,
        "is_urgent": task.is_urgent,
        "quadrant": task.quadrant,
        "completed": task.completed,
        "created_at": task.created_at,
        "completed_at": task.completed_at,
        "deadline_at": task.deadline_at,
        "days_until_deadline": calculate_days_until_deadline(task.deadline_at),
        "is_overdue": is_task_overdue(task.deadline_at, task.completed),
    }
