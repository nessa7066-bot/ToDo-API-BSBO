from fastapi import APIRouter, Depends
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select
from datetime import datetime, timezone
from database import get_db
from models.task import Task
from models.user import User, UserRole
from dependencies import get_current_user

router = APIRouter(prefix="/stats", tags=["statistics"])

def _user_filter(stmt, user: User):
    return stmt if user.role == UserRole.ADMIN else stmt.where(Task.user_id == user.id)

@router.get("/")
async def get_tasks_stats(db: AsyncSession = Depends(get_db), current_user: User = Depends(get_current_user)) -> dict:
    result = await db.execute(_user_filter(select(Task), current_user))
    tasks = result.scalars().all()
    by_quadrant = {"Q1": 0, "Q2": 0, "Q3": 0, "Q4": 0}
    completed = 0
    pending = 0
    for task in tasks:
        if task.quadrant in by_quadrant:
            by_quadrant[task.quadrant] += 1
        if task.completed:
            completed += 1
        else:
            pending += 1
    return {"total_tasks": len(tasks), "by_quadrant": by_quadrant, "by_status": {"completed": completed, "pending": pending}}

@router.get("/deadlines")
async def get_deadlines_stats(db: AsyncSession = Depends(get_db), current_user: User = Depends(get_current_user)) -> dict:
    result = await db.execute(_user_filter(select(Task).where(Task.completed == False), current_user))
    tasks = result.scalars().all()
    now = datetime.now(timezone.utc)
    overdue = due_today = upcoming = 0
    for task in tasks:
        if task.deadline_at:
            dl = task.deadline_at if task.deadline_at.tzinfo else task.deadline_at.replace(tzinfo=timezone.utc)
            if dl < now:
                overdue += 1
            elif dl.date() == now.date():
                due_today += 1
            else:
                upcoming += 1
    return {"overdue": overdue, "due_today": due_today, "upcoming": upcoming}
