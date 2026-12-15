from fastapi import APIRouter, HTTPException, Depends, Response, status
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, or_
from datetime import datetime, timezone
from typing import List

from database import get_db
from models.task import Task
from models.user import User, UserRole
from schemas import TaskCreate, TaskUpdate, TaskResponse
from utils import calculate_urgency, calculate_quadrant, enrich_task_with_deadline_info
from dependencies import get_current_user

router = APIRouter(prefix="/tasks", tags=["tasks"], responses={404: {"description": "Task not found"}})

def _user_filter(stmt, user: User):
    return stmt if user.role == UserRole.ADMIN else stmt.where(Task.user_id == user.id)

@router.get("", response_model=List[TaskResponse])
async def get_all_tasks(db: AsyncSession = Depends(get_db), current_user: User = Depends(get_current_user)):
    stmt = _user_filter(select(Task).order_by(Task.id), current_user)
    result = await db.execute(stmt)
    return [enrich_task_with_deadline_info(t) for t in result.scalars().all()]

@router.get("/today", response_model=List[TaskResponse])
async def get_tasks_today(db: AsyncSession = Depends(get_db), current_user: User = Depends(get_current_user)):
    stmt = _user_filter(select(Task).where(Task.completed == False), current_user)
    result = await db.execute(stmt)
    today = datetime.now(timezone.utc).date()
    return [enrich_task_with_deadline_info(t) for t in result.scalars().all() if t.deadline_at and t.deadline_at.date() == today]

@router.get("/search", response_model=List[TaskResponse])
async def search_tasks(q: str, db: AsyncSession = Depends(get_db), current_user: User = Depends(get_current_user)):
    keyword = q.strip()
    if len(keyword) < 2:
        raise HTTPException(status_code=400, detail="Ключевое слово должно содержать минимум 2 символа")
    pattern = f"%{keyword}%"
    stmt = _user_filter(select(Task).where(or_(Task.title.ilike(pattern), Task.description.ilike(pattern))), current_user)
    result = await db.execute(stmt)
    tasks = [enrich_task_with_deadline_info(t) for t in result.scalars().all()]
    if not tasks:
        raise HTTPException(status_code=404, detail="По данному запросу ничего не найдено")
    return tasks

@router.get("/status/{status_value}", response_model=List[TaskResponse])
async def get_tasks_by_status(status_value: str, db: AsyncSession = Depends(get_db), current_user: User = Depends(get_current_user)):
    if status_value not in ["completed", "pending"]:
        raise HTTPException(status_code=404, detail="Статус не найден. Используйте: completed или pending")
    stmt = _user_filter(select(Task).where(Task.completed == (status_value == "completed")), current_user)
    result = await db.execute(stmt)
    return [enrich_task_with_deadline_info(t) for t in result.scalars().all()]

@router.get("/quadrant/{quadrant}", response_model=List[TaskResponse])
async def get_tasks_by_quadrant(quadrant: str, db: AsyncSession = Depends(get_db), current_user: User = Depends(get_current_user)):
    if quadrant not in ["Q1", "Q2", "Q3", "Q4"]:
        raise HTTPException(status_code=400, detail="Неверный квадрант. Используйте: Q1, Q2, Q3, Q4")
    stmt = _user_filter(select(Task).where(Task.quadrant == quadrant), current_user)
    result = await db.execute(stmt)
    return [enrich_task_with_deadline_info(t) for t in result.scalars().all()]

@router.get("/{task_id}", response_model=TaskResponse)
async def get_task_by_id(task_id: int, db: AsyncSession = Depends(get_db), current_user: User = Depends(get_current_user)):
    result = await db.execute(select(Task).where(Task.id == task_id))
    task = result.scalar_one_or_none()
    if not task:
        raise HTTPException(status_code=404, detail="Задача не найдена")
    if current_user.role != UserRole.ADMIN and task.user_id != current_user.id:
        raise HTTPException(status_code=403, detail="Нет доступа к чужой задаче")
    return enrich_task_with_deadline_info(task)

@router.post("/", response_model=TaskResponse, status_code=status.HTTP_201_CREATED)
async def create_task(task: TaskCreate, db: AsyncSession = Depends(get_db), current_user: User = Depends(get_current_user)):
    is_urgent = calculate_urgency(task.deadline_at) if task.deadline_at else task.is_urgent
    quadrant = calculate_quadrant(task.is_important, is_urgent)
    new_task = Task(
        title=task.title,
        description=task.description,
        is_important=task.is_important,
        is_urgent=is_urgent,
        quadrant=quadrant,
        deadline_at=task.deadline_at,
        user_id=current_user.id,
    )
    db.add(new_task)
    await db.commit()
    await db.refresh(new_task)
    return enrich_task_with_deadline_info(new_task)

@router.put("/{task_id}", response_model=TaskResponse)
async def update_task(task_id: int, task_update: TaskUpdate, db: AsyncSession = Depends(get_db), current_user: User = Depends(get_current_user)):
    result = await db.execute(select(Task).where(Task.id == task_id))
    task = result.scalar_one_or_none()
    if not task:
        raise HTTPException(status_code=404, detail="Задача не найдена")
    if current_user.role != UserRole.ADMIN and task.user_id != current_user.id:
        raise HTTPException(status_code=403, detail="Нет доступа к чужой задаче")

    update_data = task_update.model_dump(exclude_unset=True)
    for field, value in update_data.items():
        setattr(task, field, value)
    if "deadline_at" in update_data and task.deadline_at is not None:
        task.is_urgent = calculate_urgency(task.deadline_at)
    if any(k in update_data for k in ("is_important", "is_urgent", "deadline_at")):
        task.quadrant = calculate_quadrant(task.is_important, task.is_urgent)

    await db.commit()
    await db.refresh(task)
    return enrich_task_with_deadline_info(task)

@router.patch("/{task_id}/complete", response_model=TaskResponse)
async def complete_task(task_id: int, db: AsyncSession = Depends(get_db), current_user: User = Depends(get_current_user)):
    result = await db.execute(select(Task).where(Task.id == task_id))
    task = result.scalar_one_or_none()
    if not task:
        raise HTTPException(status_code=404, detail="Задача не найдена")
    if current_user.role != UserRole.ADMIN and task.user_id != current_user.id:
        raise HTTPException(status_code=403, detail="Нет доступа к чужой задаче")

    task.completed = True
    task.completed_at = datetime.now(timezone.utc)
    await db.commit()
    await db.refresh(task)
    return enrich_task_with_deadline_info(task)

@router.delete("/{task_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_task(task_id: int, db: AsyncSession = Depends(get_db), current_user: User = Depends(get_current_user)):
    result = await db.execute(select(Task).where(Task.id == task_id))
    task = result.scalar_one_or_none()
    if not task:
        raise HTTPException(status_code=404, detail="Задача не найдена")
    if current_user.role != UserRole.ADMIN and task.user_id != current_user.id:
        raise HTTPException(status_code=403, detail="Нет доступа к чужой задаче")

    await db.delete(task)
    await db.commit()
    return Response(status_code=status.HTTP_204_NO_CONTENT)
