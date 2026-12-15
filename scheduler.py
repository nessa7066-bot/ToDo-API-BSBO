from apscheduler.schedulers.asyncio import AsyncIOScheduler
from sqlalchemy import select
from database import async_session_maker
from models import Task
from utils import calculate_urgency, calculate_quadrant

async def update_all_tasks_urgency():
    async with async_session_maker() as db:
        result = await db.execute(select(Task).where(Task.completed == False))
        tasks = result.scalars().all()
        updated_count = 0
        for task in tasks:
            if task.deadline_at is not None:
                new_urgency = calculate_urgency(task.deadline_at)
                new_quadrant = calculate_quadrant(task.is_important, new_urgency)
                if task.is_urgent != new_urgency or task.quadrant != new_quadrant:
                    task.is_urgent = new_urgency
                    task.quadrant = new_quadrant
                    updated_count += 1
        if updated_count > 0:
            await db.commit()
            print(f"[Scheduler] Обновлено задач: {updated_count}")

def start_scheduler():
    scheduler = AsyncIOScheduler()
    scheduler.add_job(update_all_tasks_urgency, "interval", hours=1)
    scheduler.start()
    print("Планировщик задач запущен")
    return scheduler
