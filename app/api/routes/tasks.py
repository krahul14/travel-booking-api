import math
from datetime import datetime, timezone
from fastapi import APIRouter, Depends, HTTPException, Query, status
from motor.motor_asyncio import AsyncIOMotorDatabase

from app.core.database import get_db
from app.core.exceptions import parse_object_id
from app.core.security import get_current_user
from app.schemas.common import MessageResponse, PaginatedResponse
from app.schemas.task import TaskCreate, TaskOut, TaskStatus, TaskUpdate

router = APIRouter(prefix="/tasks", tags=["Booking Tasks"])


def _serialize_task(doc: dict) -> dict:
    return {
        "id": str(doc["_id"]),
        "user_id": doc["user_id"],
        "title": doc["title"],
        "description": doc.get("description", ""),
        "category": doc["category"],
        "priority": doc["priority"],
        "status": doc["status"],
        "due_date": doc.get("due_date"),
        "created_at": doc["created_at"],
        "updated_at": doc["updated_at"],
    }


@router.post("", response_model=TaskOut, status_code=status.HTTP_201_CREATED)
async def create_task(
    payload: TaskCreate,
    current_user: dict = Depends(get_current_user),
    db: AsyncIOMotorDatabase = Depends(get_db),
):
    """Create a new personal booking-related task."""
    now = datetime.now(timezone.utc)
    doc = {
        "user_id": current_user["id"],
        "title": payload.title.strip(),
        "description": payload.description.strip(),
        "category": payload.category.strip(),
        "priority": payload.priority.value,
        "status": payload.status.value,
        "due_date": payload.due_date.isoformat() if payload.due_date else None,
        "created_at": now,
        "updated_at": now,
    }
    result = await db.tasks.insert_one(doc)
    doc["_id"] = result.inserted_id
    return _serialize_task(doc)


@router.get("", response_model=PaginatedResponse[TaskOut])
async def list_tasks(
    category: str | None = Query(default=None),
    status_filter: TaskStatus | None = Query(default=None, alias="status"),
    sort_order: str = Query(default="asc", pattern="^(asc|desc)$"),
    page: int = Query(default=1, ge=1),
    limit: int = Query(default=10, ge=1, le=50),
    current_user: dict = Depends(get_current_user),
    db: AsyncIOMotorDatabase = Depends(get_db),
):
    """List tasks for the authenticated user with filtering, due_date sorting, and pagination."""
    query: dict = {"user_id": current_user["id"]}
    if category:
        query["category"] = {"$regex": f"^{category}$", "$options": "i"}
    if status_filter is not None:
        query["status"] = status_filter.value

    sort_dir = 1 if sort_order == "asc" else -1
    total = await db.tasks.count_documents(query)
    skip = (page - 1) * limit
    cursor = db.tasks.find(query).sort("due_date", sort_dir).skip(skip).limit(limit)
    items = [_serialize_task(doc) async for doc in cursor]

    return {
        "items": items,
        "total": total,
        "page": page,
        "limit": limit,
        "pages": max(1, math.ceil(total / limit)) if total else 1,
        "cache_hit": False,
    }


@router.get("/{task_id}", response_model=TaskOut)
async def get_task(
    task_id: str,
    current_user: dict = Depends(get_current_user),
    db: AsyncIOMotorDatabase = Depends(get_db),
):
    """Retrieve a single task by ID."""
    oid = parse_object_id(task_id, "task ID")
    doc = await db.tasks.find_one({"_id": oid, "user_id": current_user["id"]})
    if not doc:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Task not found.")
    return _serialize_task(doc)


@router.put("/{task_id}", response_model=TaskOut)
async def update_task(
    task_id: str,
    payload: TaskUpdate,
    current_user: dict = Depends(get_current_user),
    db: AsyncIOMotorDatabase = Depends(get_db),
):
    """Update an existing task."""
    oid = parse_object_id(task_id, "task ID")
    existing = await db.tasks.find_one({"_id": oid, "user_id": current_user["id"]})
    if not existing:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Task not found.")

    updates: dict = {"updated_at": datetime.now(timezone.utc)}
    if payload.title is not None:
        updates["title"] = payload.title.strip()
    if payload.description is not None:
        updates["description"] = payload.description.strip()
    if payload.category is not None:
        updates["category"] = payload.category.strip()
    if payload.priority is not None:
        updates["priority"] = payload.priority.value
    if payload.status is not None:
        updates["status"] = payload.status.value
    if payload.due_date is not None:
        updates["due_date"] = payload.due_date.isoformat()

    await db.tasks.update_one({"_id": oid}, {"$set": updates})
    updated = await db.tasks.find_one({"_id": oid})
    return _serialize_task(updated)


@router.delete("/{task_id}", response_model=MessageResponse)
async def delete_task(
    task_id: str,
    current_user: dict = Depends(get_current_user),
    db: AsyncIOMotorDatabase = Depends(get_db),
):
    """Permanently delete a task."""
    oid = parse_object_id(task_id, "task ID")
    result = await db.tasks.delete_one({"_id": oid, "user_id": current_user["id"]})
    if result.deleted_count == 0:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Task not found.")
    return MessageResponse(message="Task deleted successfully.")
