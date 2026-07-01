from sqlalchemy.orm import Session, aliased
from database import SessionLocal
from sqlalchemy import and_, or_
from typing import *
from loguru import logger
from fastapi import Request, UploadFile, HTTPException, status
from fastapi.responses import RedirectResponse, StreamingResponse
import models, schemas
import boto3
import jwt
from datetime import datetime, timezone, date, time
import requests
import math
import os
import json
import random
import asyncio
from pathlib import Path
from dotenv import load_dotenv
from agents import (
    Agent,
    Runner,
    RunConfig,
    ModelSettings,
    InputGuardrail,
    OutputGuardrail,
)
import agent_session_store as store


load_dotenv()


def convert_to_datetime(date_string):
    if isinstance(date_string, datetime):
        return date_string
    if date_string is None:
        return datetime.now()
    if not date_string.strip():
        return datetime.now()
    if "T" in date_string:
        try:
            return datetime.fromisoformat(date_string.replace("Z", "+00:00"))
        except ValueError:
            date_part = date_string.split("T")[0]
            try:
                return datetime.strptime(date_part, "%Y-%m-%d")
            except ValueError:
                return datetime.now()
    else:
        # Try to determine format based on first segment
        parts = date_string.split("-")
        if len(parts[0]) == 4:
            # Likely YYYY-MM-DD format
            try:
                return datetime.strptime(date_string, "%Y-%m-%d")
            except ValueError:
                return datetime.now()

        # Try DD-MM-YYYY format
        try:
            return datetime.strptime(date_string, "%d-%m-%Y")
        except ValueError:
            return datetime.now()

        # Fallback: try YYYY-MM-DD if not already tried
        if len(parts[0]) != 4:
            try:
                return datetime.strptime(date_string, "%Y-%m-%d")
            except ValueError:
                return datetime.now()

        return datetime.now()


class SessionStoreAdapter:

    def load_session(self, session_id: str) -> dict:
        return store.load_session_memory(session_id)

    def save_session(self, session_id: str, data: dict) -> None:
        store.save_session_memory(session_id, data)


_memory_adapter = SessionStoreAdapter()


async def agent_create_session(body: str):
    """Start a new chat session."""
    meta = store.create_session(title=body, session_id=body)
    return meta


async def agent_get_history(session_id: str):
    """Return the human-readable message history for a session."""
    if not store.get_session(session_id):
        raise HTTPException(404, "Session not found")
    messages = store.get_chat_history(session_id)
    return {"session_id": session_id, "messages": messages}


async def _agent_generate_title(
    first_message: str, run_config: RunConfig, agent: Agent
) -> str:
    """Ask the LLM for a short 4-word session title from the first user message."""
    try:
        result = await asyncio.wait_for(
            Runner.run(
                agent,
                f"Give a 4-word title (no quotes, no punctuation) that summarises this message: {first_message[:300]}",
                run_config=run_config,
            ),
            timeout=15,
        )
        title = str(result.final_output).strip()[:60]
        return title if title else first_message[:40]
    except Exception:
        return first_message[:40]


async def get_users(
    request: Request,
    db: Session,
):

    query = db.query(models.Users)

    users_all = query.all()
    users_all = (
        [new_data.to_dict() for new_data in users_all] if users_all else users_all
    )

    res = {
        "status": 200,
        "message": "This is the default message.",
        "data": {"users_all": users_all},
    }
    return res


async def get_users_id(
    request: Request,
    db: Session,
    id: Union[int, float],
):

    query = db.query(models.Users)
    query = query.filter(and_(models.Users.id == id))

    users_one = query.first()

    users_one = (
        (users_one.to_dict() if hasattr(users_one, "to_dict") else vars(users_one))
        if users_one
        else users_one
    )

    res = {
        "status": 200,
        "message": "This is the default message.",
        "data": {"users_one": users_one},
    }
    return res


async def post_users(
    request: Request,
    db: Session,
    raw_data: schemas.PostUsers,
):
    email: str = raw_data.email
    password: str = raw_data.password
    created_at_dt: str = convert_to_datetime(raw_data.created_at_dt)

    record_to_be_added = {
        "email": email,
        "password": password,
        "created_at_dt": created_at_dt,
    }
    new_users = models.Users(**record_to_be_added)
    db.add(new_users)
    db.commit()
    db.refresh(new_users)
    users_inserted_record = new_users.to_dict()

    res = {
        "status": 200,
        "message": "This is the default message.",
        "data": {"users_inserted_record": users_inserted_record},
    }
    return res


async def get_todo_lists(
    request: Request,
    db: Session,
):

    query = db.query(models.TodoLists)

    todo_lists_all = query.all()
    todo_lists_all = (
        [new_data.to_dict() for new_data in todo_lists_all]
        if todo_lists_all
        else todo_lists_all
    )

    res = {
        "status": 200,
        "message": "This is the default message.",
        "data": {"todo_lists_all": todo_lists_all},
    }
    return res


async def get_todo_lists_id(
    request: Request,
    db: Session,
    id: Union[int, float],
):

    query = db.query(models.TodoLists)
    query = query.filter(and_(models.TodoLists.id == id))

    todo_lists_one = query.first()

    todo_lists_one = (
        (
            todo_lists_one.to_dict()
            if hasattr(todo_lists_one, "to_dict")
            else vars(todo_lists_one)
        )
        if todo_lists_one
        else todo_lists_one
    )

    res = {
        "status": 200,
        "message": "This is the default message.",
        "data": {"todo_lists_one": todo_lists_one},
    }
    return res


async def post_todo_lists(
    request: Request,
    db: Session,
    raw_data: schemas.PostTodoLists,
):
    user_id: Union[int, float] = raw_data.user_id
    name: str = raw_data.name
    color: str = raw_data.color
    created_at_dt: str = convert_to_datetime(raw_data.created_at_dt)

    record_to_be_added = {
        "name": name,
        "color": color,
        "user_id": user_id,
        "created_at_dt": created_at_dt,
    }
    new_todo_lists = models.TodoLists(**record_to_be_added)
    db.add(new_todo_lists)
    db.commit()
    db.refresh(new_todo_lists)
    todo_lists_inserted_record = new_todo_lists.to_dict()

    res = {
        "status": 200,
        "message": "This is the default message.",
        "data": {"todo_lists_inserted_record": todo_lists_inserted_record},
    }
    return res


async def put_todo_lists_id(
    request: Request,
    db: Session,
    raw_data: schemas.PutTodoListsId,
):
    id: str = raw_data.id
    user_id: Union[int, float] = raw_data.user_id
    name: str = raw_data.name
    color: str = raw_data.color
    created_at_dt: str = convert_to_datetime(raw_data.created_at_dt)

    query = db.query(models.TodoLists)
    query = query.filter(and_(models.TodoLists.id == id))
    todo_lists_edited_record = query.first()

    if todo_lists_edited_record:
        for key, value in {
            "id": id,
            "name": name,
            "color": color,
            "user_id": user_id,
            "created_at_dt": created_at_dt,
        }.items():
            setattr(todo_lists_edited_record, key, value)

        db.commit()

        db.refresh(todo_lists_edited_record)

        todo_lists_edited_record = (
            todo_lists_edited_record.to_dict()
            if hasattr(todo_lists_edited_record, "to_dict")
            else vars(todo_lists_edited_record)
        )

    res = {
        "status": 200,
        "message": "This is the default message.",
        "data": {"todo_lists_edited_record": todo_lists_edited_record},
    }
    return res


async def get_todo_tasks(
    request: Request,
    db: Session,
):

    query = db.query(models.TodoTasks)

    todo_tasks_all = query.all()
    todo_tasks_all = (
        [new_data.to_dict() for new_data in todo_tasks_all]
        if todo_tasks_all
        else todo_tasks_all
    )

    res = {
        "status": 200,
        "message": "This is the default message.",
        "data": {"todo_tasks_all": todo_tasks_all},
    }
    return res


async def get_todo_tasks_id(
    request: Request,
    db: Session,
    id: Union[int, float],
):

    query = db.query(models.TodoTasks)
    query = query.filter(and_(models.TodoTasks.id == id))

    todo_tasks_one = query.first()

    todo_tasks_one = (
        (
            todo_tasks_one.to_dict()
            if hasattr(todo_tasks_one, "to_dict")
            else vars(todo_tasks_one)
        )
        if todo_tasks_one
        else todo_tasks_one
    )

    res = {
        "status": 200,
        "message": "This is the default message.",
        "data": {"todo_tasks_one": todo_tasks_one},
    }
    return res


async def post_todo_tasks(
    request: Request,
    db: Session,
    raw_data: schemas.PostTodoTasks,
):
    list_id: Union[int, float] = raw_data.list_id
    title: str = raw_data.title
    notes: str = raw_data.notes
    is_completed: Union[int, float] = raw_data.is_completed
    priority: str = raw_data.priority
    due_date_dt: str = convert_to_datetime(raw_data.due_date_dt)
    created_at_dt: str = convert_to_datetime(raw_data.created_at_dt)

    record_to_be_added = {
        "notes": notes,
        "title": title,
        "list_id": list_id,
        "priority": priority,
        "due_date_dt": due_date_dt,
        "is_completed": is_completed,
        "created_at_dt": created_at_dt,
    }
    new_todo_tasks = models.TodoTasks(**record_to_be_added)
    db.add(new_todo_tasks)
    db.commit()
    db.refresh(new_todo_tasks)
    todo_tasks_inserted_record = new_todo_tasks.to_dict()

    res = {
        "status": 200,
        "message": "This is the default message.",
        "data": {"todo_tasks_inserted_record": todo_tasks_inserted_record},
    }
    return res


async def put_todo_tasks_id(
    request: Request,
    db: Session,
    raw_data: schemas.PutTodoTasksId,
):
    id: str = raw_data.id
    list_id: Union[int, float] = raw_data.list_id
    title: str = raw_data.title
    notes: str = raw_data.notes
    is_completed: Union[int, float] = raw_data.is_completed
    priority: str = raw_data.priority
    due_date_dt: str = convert_to_datetime(raw_data.due_date_dt)
    created_at_dt: str = convert_to_datetime(raw_data.created_at_dt)

    query = db.query(models.TodoTasks)
    query = query.filter(and_(models.TodoTasks.id == id))
    todo_tasks_edited_record = query.first()

    if todo_tasks_edited_record:
        for key, value in {
            "id": id,
            "notes": notes,
            "title": title,
            "list_id": list_id,
            "priority": priority,
            "due_date_dt": due_date_dt,
            "is_completed": is_completed,
            "created_at_dt": created_at_dt,
        }.items():
            setattr(todo_tasks_edited_record, key, value)

        db.commit()

        db.refresh(todo_tasks_edited_record)

        todo_tasks_edited_record = (
            todo_tasks_edited_record.to_dict()
            if hasattr(todo_tasks_edited_record, "to_dict")
            else vars(todo_tasks_edited_record)
        )

    res = {
        "status": 200,
        "message": "This is the default message.",
        "data": {"todo_tasks_edited_record": todo_tasks_edited_record},
    }
    return res


async def delete_todo_tasks_id(
    request: Request,
    db: Session,
    id: Union[int, float],
):

    query = db.query(models.TodoTasks)
    query = query.filter(and_(models.TodoTasks.id == id))

    record_to_delete = query.first()
    if record_to_delete:
        db.delete(record_to_delete)
        db.commit()
        todo_tasks_deleted = record_to_delete.to_dict()
    else:
        todo_tasks_deleted = record_to_delete

    res = {
        "status": 200,
        "message": "This is the default message.",
        "data": {"todo_tasks_deleted": todo_tasks_deleted},
    }
    return res


async def get_todo_reminders(
    request: Request,
    db: Session,
):

    query = db.query(models.TodoReminders)

    todo_reminders_all = query.all()
    todo_reminders_all = (
        [new_data.to_dict() for new_data in todo_reminders_all]
        if todo_reminders_all
        else todo_reminders_all
    )

    res = {
        "status": 200,
        "message": "This is the default message.",
        "data": {"todo_reminders_all": todo_reminders_all},
    }
    return res


async def get_todo_reminders_id(
    request: Request,
    db: Session,
    id: Union[int, float],
):

    query = db.query(models.TodoReminders)
    query = query.filter(and_(models.TodoReminders.id == id))

    todo_reminders_one = query.first()

    todo_reminders_one = (
        (
            todo_reminders_one.to_dict()
            if hasattr(todo_reminders_one, "to_dict")
            else vars(todo_reminders_one)
        )
        if todo_reminders_one
        else todo_reminders_one
    )

    res = {
        "status": 200,
        "message": "This is the default message.",
        "data": {"todo_reminders_one": todo_reminders_one},
    }
    return res


async def post_todo_reminders(
    request: Request,
    db: Session,
    raw_data: schemas.PostTodoReminders,
):
    task_id: Union[int, float] = raw_data.task_id
    remind_at_dt: str = convert_to_datetime(raw_data.remind_at_dt)
    is_sent: Union[int, float] = raw_data.is_sent
    created_at_dt: str = convert_to_datetime(raw_data.created_at_dt)

    record_to_be_added = {
        "is_sent": is_sent,
        "task_id": task_id,
        "remind_at_dt": remind_at_dt,
        "created_at_dt": created_at_dt,
    }
    new_todo_reminders = models.TodoReminders(**record_to_be_added)
    db.add(new_todo_reminders)
    db.commit()
    db.refresh(new_todo_reminders)
    todo_reminders_inserted_record = new_todo_reminders.to_dict()

    res = {
        "status": 200,
        "message": "This is the default message.",
        "data": {"todo_reminders_inserted_record": todo_reminders_inserted_record},
    }
    return res


async def put_todo_reminders_id(
    request: Request,
    db: Session,
    raw_data: schemas.PutTodoRemindersId,
):
    id: str = raw_data.id
    task_id: Union[int, float] = raw_data.task_id
    remind_at_dt: str = convert_to_datetime(raw_data.remind_at_dt)
    is_sent: Union[int, float] = raw_data.is_sent
    created_at_dt: str = convert_to_datetime(raw_data.created_at_dt)

    query = db.query(models.TodoReminders)
    query = query.filter(and_(models.TodoReminders.id == id))
    todo_reminders_edited_record = query.first()

    if todo_reminders_edited_record:
        for key, value in {
            "id": id,
            "is_sent": is_sent,
            "task_id": task_id,
            "remind_at_dt": remind_at_dt,
            "created_at_dt": created_at_dt,
        }.items():
            setattr(todo_reminders_edited_record, key, value)

        db.commit()

        db.refresh(todo_reminders_edited_record)

        todo_reminders_edited_record = (
            todo_reminders_edited_record.to_dict()
            if hasattr(todo_reminders_edited_record, "to_dict")
            else vars(todo_reminders_edited_record)
        )

    res = {
        "status": 200,
        "message": "This is the default message.",
        "data": {"todo_reminders_edited_record": todo_reminders_edited_record},
    }
    return res


async def delete_todo_reminders_id(
    request: Request,
    db: Session,
    id: Union[int, float],
):

    query = db.query(models.TodoReminders)
    query = query.filter(and_(models.TodoReminders.id == id))

    record_to_delete = query.first()
    if record_to_delete:
        db.delete(record_to_delete)
        db.commit()
        todo_reminders_deleted = record_to_delete.to_dict()
    else:
        todo_reminders_deleted = record_to_delete

    res = {
        "status": 200,
        "message": "This is the default message.",
        "data": {"todo_reminders_deleted": todo_reminders_deleted},
    }
    return res


async def put_users_id(
    request: Request,
    db: Session,
    raw_data: schemas.PutUsersId,
):
    id: str = raw_data.id
    email: str = raw_data.email
    password: str = raw_data.password
    created_at_dt: str = convert_to_datetime(raw_data.created_at_dt)

    query = db.query(models.Users)
    query = query.filter(and_(models.Users.id == id))
    users_edited_record = query.first()

    if users_edited_record:
        for key, value in {
            "id": id,
            "email": email,
            "password": password,
            "created_at_dt": created_at_dt,
        }.items():
            setattr(users_edited_record, key, value)

        db.commit()

        db.refresh(users_edited_record)

        users_edited_record = (
            users_edited_record.to_dict()
            if hasattr(users_edited_record, "to_dict")
            else vars(users_edited_record)
        )

    res = {
        "status": 200,
        "message": "This is the default message.",
        "data": {"users_edited_record": users_edited_record},
    }
    return res


async def delete_users_id(
    request: Request,
    db: Session,
    id: Union[int, float],
):

    query = db.query(models.Users)
    query = query.filter(and_(models.Users.id == id))

    record_to_delete = query.first()
    if record_to_delete:
        db.delete(record_to_delete)
        db.commit()
        users_deleted = record_to_delete.to_dict()
    else:
        users_deleted = record_to_delete

    res = {
        "status": 200,
        "message": "This is the default message.",
        "data": {"users_deleted": users_deleted},
    }
    return res


async def post_platform_auth_package_mayson_auth_user_register(
    request: Request,
    db: Session,
    raw_data: schemas.PostPlatformAuthPackageMaysonAuthUserRegister,
):
    email: str = raw_data.email
    password: str = raw_data.password

    query = db.query(models.Users)
    query = query.filter(and_(models.Users.email == email))

    existing_record = query.first()

    existing_record = (
        (
            existing_record.to_dict()
            if hasattr(existing_record, "to_dict")
            else vars(existing_record)
        )
        if existing_record
        else existing_record
    )

    if existing_record:

        raise HTTPException(status_code=400, detail="User already exists.")
    else:
        pass

    from passlib.hash import md5_crypt

    encrypt_pass = md5_crypt.hash(password)

    record_to_be_added = {"email": email, "password": encrypt_pass}
    new_users = models.Users(**record_to_be_added)
    db.add(new_users)
    db.commit()
    db.refresh(new_users)
    post_user_record = new_users.to_dict()

    res = {"status": 200, "message": "User registered successfully", "data": {}}
    return res


async def get_platform_auth_package_mayson_sso_auth_callback(
    request: Request,
    db: Session,
):

    user_identity: str = "i"

    user_password: str = "top_secret_area_51"

    from passlib.hash import md5_crypt

    encrypt_pass = md5_crypt.hash(user_password)

    # get user email from request

    try:
        param_obj = dict(request.query_params)

        not_found_page = "https://mayson.dev/not-found"
        user_identity = param_obj.get(
            "user_email", "no-user-identity-received-from-backend"
        )
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(500, str(e))

    query = db.query(models.Users)
    query = query.filter(and_(models.Users.email == user_identity))
    has_a_record = query.count() > 0

    if has_a_record:
        pass

    else:

        record_to_be_added = {"email": user_identity, "password": encrypt_pass}
        new_users = models.Users(**record_to_be_added)
        db.add(new_users)
        db.commit()
        db.refresh(new_users)
        post_user_record = new_users.to_dict()

    query = db.query(models.Users)
    query = query.filter(and_(models.Users.email == user_identity))

    user_record = query.first()

    user_record = (
        (
            user_record.to_dict()
            if hasattr(user_record, "to_dict")
            else vars(user_record)
        )
        if user_record
        else user_record
    )

    import jwt
    from datetime import timezone

    secret_key = """-----BEGIN PRIVATE KEY-----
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
mX8w9B96YgSGxoj9St0yseYcuwu7Vc/+
-----END PRIVATE KEY-----"""
    bs_jwt_payload = {
        "exp": int(datetime.now(timezone.utc).timestamp() + 86400),
        "data": user_record,
    }

    generated_jwt = jwt.encode(bs_jwt_payload, secret_key, algorithm="HS256")

    # define client

    try:
        request_token = generated_jwt or "no-generated-jwt"
        request_provider = param_obj.get("provider", "no-provider-from-backend")
        final_url = f'{param_obj.get("frontend-redirect", not_found_page)}?token={request_token}&provider={request_provider}'

        return RedirectResponse(url=final_url)
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(500, str(e))

    res = {
        "status": 200,
        "message": "The request has been successfully processed",
        "data": {"message": "success_response"},
    }
    return res


async def delete_todo_lists_id(
    request: Request,
    db: Session,
    id: Union[int, float],
):

    query = db.query(models.TodoLists)
    query = query.filter(and_(models.TodoLists.id == id))

    record_to_delete = query.first()
    if record_to_delete:
        db.delete(record_to_delete)
        db.commit()
        todo_lists_deleted = record_to_delete.to_dict()
    else:
        todo_lists_deleted = record_to_delete

    res = {
        "status": 200,
        "message": "This is the default message.",
        "data": {"todo_lists_deleted": todo_lists_deleted},
    }
    return res


async def get_platform_auth_package_mayson_sso_auth_login_google(
    request: Request,
    db: Session,
):

    # define client

    try:
        import httpx

        async def google_login():
            async with httpx.AsyncClient() as client:
                headers = {
                    "Authorization": "Bearer v4.public.eyJlbWFpbF9pZCI6ICJtYW5zaS5jaGF1aGFuQG5vdm9zdGFjay5jb20iLCAidXNlcl9pZCI6ICJlOTE3ZTJhZGNiYzc0MWUxYmYxZGQ2OWY0OTJmNTUwOSIsICJvcmdfaWQiOiAiTkEiLCAic3RhdGUiOiAic2lnbnVwIiwgInJvbGVfbmFtZSI6ICJOQSIsICJyb2xlX2lkIjogIk5BIiwgInBsYW5faWQiOiAiMTEzIiwgImFjY291bnRfdmVyaWZpZWQiOiAiMSIsICJhY2NvdW50X3N0YXR1cyI6ICIxIiwgInVzZXJfbmFtZSI6ICJNYW5zaSIsICJzaWdudXBfcXVlc3Rpb24iOiAzLCAidG9rZW5fbGltaXQiOiBudWxsLCAidG9rZW5fdHlwZSI6ICJhY2Nlc3MiLCAiZXhwIjogMTc4MzQyNjY4MCwgImV4cGlyeV90aW1lIjogMTc4MzQyNjY4MH2K84tCTxICmP9QYsKi1sDXu511DtZl_yzluhYA0zOHRzJQ06XD3PYZuVRtp3UZT0tLsS4sfgl01AJewVudG9gE",
                    "Content-Type": "application/json",
                }

                res = await client.get(
                    "https://api-release.beemerbenzbentley.site/sigma/api/v1/sso/auth/google/login?collection_id=coll_dbcdb6daa567476cb54ba766b36670c1",
                    headers=headers,
                )

            res.raise_for_status()

            try:
                response_obj = dict(res.json())
                final_url = response_obj.get("value")
                return final_url
            except Exception as e:
                return f"https://mayson.dev/not-found?reason={str(e)}"

        return RedirectResponse(url=await google_login())
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(500, str(e))

    res = {
        "status": 200,
        "message": "The request has been successfully processed",
        "data": {"message": "success_response"},
    }
    return res


async def post_platform_auth_package_mayson_auth_user_login(
    request: Request,
    db: Session,
    raw_data: schemas.PostPlatformAuthPackageMaysonAuthUserLogin,
):
    email: str = raw_data.email
    password: str = raw_data.password

    query = db.query(models.Users)
    query = query.filter(and_(models.Users.email == email))

    oneRecord = query.first()

    oneRecord = (
        (oneRecord.to_dict() if hasattr(oneRecord, "to_dict") else vars(oneRecord))
        if oneRecord
        else oneRecord
    )

    if oneRecord:
        from passlib.hash import md5_crypt

        password_hash_mayson = oneRecord["password"]
        password_valid = md5_crypt.verify(password, password_hash_mayson)
        if password_valid:
            validated_password = True
        else:
            validated_password = False
    else:
        validated_password = False

    login_status: str = "Login initiated"

    if validated_password:

        login_status = "Login success"

    else:

        raise HTTPException(status_code=401, detail="Bad credentials.")

    query = db.query(models.Users)
    query = query.filter(and_(models.Users.email == email))

    user_record = query.first()

    user_record = (
        (
            user_record.to_dict()
            if hasattr(user_record, "to_dict")
            else vars(user_record)
        )
        if user_record
        else user_record
    )

    import jwt
    from datetime import timezone

    secret_key = """-----BEGIN PRIVATE KEY-----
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
mX8w9B96YgSGxoj9St0yseYcuwu7Vc/+
-----END PRIVATE KEY-----"""
    bs_jwt_payload = {
        "exp": int(datetime.now(timezone.utc).timestamp() + 86400),
        "data": user_record,
    }

    generated_jwt = jwt.encode(bs_jwt_payload, secret_key, algorithm="HS256")

    login_status = "Login successful"

    res = {
        "status": 200,
        "message": "Login successful",
        "data": {"jwt": generated_jwt, "login_status": login_status},
    }
    return res


async def get_platform_auth_package_mayson_sso_auth_me(
    request: Request,
    db: Session,
):

    # get auth header

    try:
        auth_header = request.headers.get("authorization")
        auth_header = (
            auth_header[7:]
            if auth_header and auth_header.lower().startswith("bearer ")
            else auth_header
        )
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(500, str(e))

    import jwt

    try:
        user_profile = jwt.decode(
            auth_header,
            """-----BEGIN PRIVATE KEY-----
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
mX8w9B96YgSGxoj9St0yseYcuwu7Vc/+
-----END PRIVATE KEY-----""",
            algorithms=["HS256"],
        )
    except jwt.ExpiredSignatureError:
        raise HTTPException(status_code=401, detail="Token has expired.")
    except jwt.InvalidTokenError:
        raise HTTPException(status_code=401, detail="Invalid token.")

    # profile_data = user_profile["data"]

    try:
        profile_data = user_profile["data"]
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(500, str(e))

    res = {
        "status": 200,
        "message": "The request has been successfully processed",
        "data": {"user_profile": profile_data},
    }
    return res
