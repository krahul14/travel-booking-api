from datetime import date, datetime
from enum import Enum
from pydantic import BaseModel, Field


class TaskStatus(str, Enum):
    PENDING = "Pending"
    IN_PROGRESS = "In Progress"
    COMPLETED = "Completed"


class TaskPriority(str, Enum):
    LOW = "Low"
    MEDIUM = "Medium"
    HIGH = "High"


class TaskCreate(BaseModel):
    title: str = Field(..., min_length=2, max_length=150)
    description: str = Field(default="", max_length=1000)
    category: str = Field(default="Travel", min_length=2, max_length=50)
    priority: TaskPriority = TaskPriority.MEDIUM
    status: TaskStatus = TaskStatus.PENDING
    due_date: date | None = None


class TaskUpdate(BaseModel):
    title: str | None = Field(default=None, min_length=2, max_length=150)
    description: str | None = Field(default=None, max_length=1000)
    category: str | None = Field(default=None, min_length=2, max_length=50)
    priority: TaskPriority | None = None
    status: TaskStatus | None = None
    due_date: date | None = None


class TaskOut(BaseModel):
    id: str
    user_id: str
    title: str
    description: str
    category: str
    priority: TaskPriority
    status: TaskStatus
    due_date: date | None = None
    created_at: datetime
    updated_at: datetime
