import pytest
from httpx import AsyncClient


@pytest.mark.asyncio
async def test_task_crud_and_filtering(client: AsyncClient, auth_headers: dict[str, str]):
    # Create task
    create_resp = await client.post(
        "/tasks",
        headers=auth_headers,
        json={
            "title": "Book Flight to Paris",
            "description": "Book Air France Flight",
            "category": "Travel",
            "priority": "High",
            "status": "Pending",
            "due_date": "2027-04-01",
        },
    )
    assert create_resp.status_code == 201
    task = create_resp.json()
    task_id = task["id"]
    assert task["title"] == "Book Flight to Paris"

    # List with filter
    list_resp = await client.get("/tasks?category=Travel&status=Pending", headers=auth_headers)
    assert list_resp.status_code == 200
    assert list_resp.json()["total"] == 1

    # Update task
    update_resp = await client.put(
        f"/tasks/{task_id}",
        headers=auth_headers,
        json={"status": "Completed"},
    )
    assert update_resp.status_code == 200
    assert update_resp.json()["status"] == "Completed"

    # Delete task
    del_resp = await client.delete(f"/tasks/{task_id}", headers=auth_headers)
    assert del_resp.status_code == 200

    # Verify deleted
    get_resp = await client.get(f"/tasks/{task_id}", headers=auth_headers)
    assert get_resp.status_code == 404
