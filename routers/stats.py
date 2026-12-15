from fastapi import APIRouter, Depends
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select
from datetime import datetime, timezone
from database import get_db
from models import Task

router = APIRouter(prefix="/stats", tags=["statistics"])

@router.get("/")
async def get_tasks_stats(db: AsyncSession = Depends(get_db)) -> dict:
    result = await db.execute(select(Task))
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
    return {
        "total_tasks": len(tasks),
        "by_quadrant": by_quadrant,
        "by_status": {"completed": completed, "pending": pending},
    }

@router.get("/deadlines")
async def get_deadlines_stats(db: AsyncSession = Depends(get_db)) -> dict:
    result = await db.execute(select(Task).where(Task.completed == False))
    tasks = result.scalars().all()
    now = datetime.now(timezone.utc)
    overdue = 0
    due_today = 0
    upcoming = 0
    for task in tasks:
        if task.deadline_at:
            dl = task.deadline_at if task.deadline_at.tzinfo else task.deadline_at.replace(tzinfo=timezone.utc)
            if dl < now:
                overdue += 1
            elif dl.date() == now.date():
                due_today += 1
            else:
                upcoming += 1
    return {
        "overdue": overdue,
        "due_today": due_today,
        "upcoming": upcoming,
    }
