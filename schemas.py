from pydantic import BaseModel, Field
from typing import Optional
from datetime import datetime

class TaskBase(BaseModel):
    title: str = Field(..., min_length=3, max_length=100)
    description: Optional[str] = Field(None, max_length=500)
    is_important: bool
    is_urgent: bool
    deadline_at: Optional[datetime] = None

class TaskCreate(TaskBase):
    pass

class TaskUpdate(BaseModel):
    title: Optional[str] = Field(None, min_length=3, max_length=100)
    description: Optional[str] = Field(None, max_length=500)
    is_important: Optional[bool] = None
    is_urgent: Optional[bool] = None
    completed: Optional[bool] = None
    deadline_at: Optional[datetime] = None

class TaskResponse(TaskBase):
    id: int
    quadrant: str
    completed: bool = False
    created_at: datetime
    completed_at: Optional[datetime] = None
    days_until_deadline: Optional[int] = None
    is_overdue: bool = False

    class Config:
        from_attributes = True
