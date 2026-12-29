"""TaskFlow: a small task management REST API."""
import os
import uuid
from datetime import datetime, timezone
from pathlib import Path
from secrets import compare_digest

from fastapi import Depends, FastAPI, Header, HTTPException
from pydantic import BaseModel, Field

from app.store import build_store

app = FastAPI(title="TaskFlow")
store = build_store()


class NewTask(BaseModel):
    title: str = Field(min_length=1, max_length=200)


class TaskUpdate(BaseModel):
    title: str | None = Field(default=None, min_length=1, max_length=200)
    done: bool | None = None


def check_api_key(x_api_key: str = Header(default="")):
    # On AKS the key is a file mounted from Key Vault. Locally there is no key.
    key_file = os.getenv("API_KEY_FILE")
    if not key_file:
        return
    expected = Path(key_file).read_text().strip()
    if not compare_digest(x_api_key.encode(), expected.encode()):
        raise HTTPException(401, "Invalid or missing API key")


def find_task(task_id: str):
    task = store.get(task_id)
    if not task:
        raise HTTPException(404, "Task not found")
    return task


@app.get("/healthz")
def healthz():
    return {"status": "ok"}


@app.get("/tasks", dependencies=[Depends(check_api_key)])
def list_tasks():
    return sorted(store.list(), key=lambda t: t["created_at"])


@app.post("/tasks", status_code=201, dependencies=[Depends(check_api_key)])
def create_task(body: NewTask):
    return store.save({
        "id": str(uuid.uuid4()),
        "title": body.title,
        "done": False,
        "created_at": datetime.now(timezone.utc).isoformat(),
    })


@app.get("/tasks/{task_id}", dependencies=[Depends(check_api_key)])
def get_task(task_id: str):
    return find_task(task_id)


@app.patch("/tasks/{task_id}", dependencies=[Depends(check_api_key)])
def update_task(task_id: str, body: TaskUpdate):
    task = find_task(task_id)
    task.update(body.model_dump(exclude_none=True))
    return store.save(task)


@app.delete("/tasks/{task_id}", status_code=204, dependencies=[Depends(check_api_key)])
def delete_task(task_id: str):
    find_task(task_id)
    store.delete(task_id)
