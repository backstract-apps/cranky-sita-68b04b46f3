from pydantic import BaseModel,Field,field_validator

import datetime

import uuid

from typing import Any, Dict, List,Optional,Tuple,Union

import re



class PostUsers(BaseModel):
    email: str = Field(..., max_length=255)
    password: str = Field(..., max_length=255)
    created_at_dt: Optional[str]=None

    class Config:
        from_attributes = True



class PostTodoLists(BaseModel):
    user_id: Union[int, float] = Field(...)
    name: str = Field(..., max_length=100)
    color: Optional[str]=None
    created_at_dt: Optional[str]=None

    class Config:
        from_attributes = True



class PutTodoListsId(BaseModel):
    id: str = Field(..., max_length=100)
    user_id: Union[int, float] = Field(...)
    name: str = Field(..., max_length=100)
    color: Optional[str]=None
    created_at_dt: Optional[str]=None

    class Config:
        from_attributes = True



class PostTodoTasks(BaseModel):
    list_id: Union[int, float] = Field(...)
    title: str = Field(..., max_length=255)
    notes: Optional[str]=None
    is_completed: Optional[Union[int, float]]=None
    priority: Optional[str]=None
    due_date_dt: Optional[str]=None
    created_at_dt: Optional[str]=None

    class Config:
        from_attributes = True



class PutTodoTasksId(BaseModel):
    id: str = Field(..., max_length=100)
    list_id: Union[int, float] = Field(...)
    title: str = Field(..., max_length=255)
    notes: Optional[str]=None
    is_completed: Optional[Union[int, float]]=None
    priority: Optional[str]=None
    due_date_dt: Optional[str]=None
    created_at_dt: Optional[str]=None

    class Config:
        from_attributes = True



class PostTodoReminders(BaseModel):
    task_id: Union[int, float] = Field(...)
    remind_at_dt: Optional[str]=None
    is_sent: Optional[Union[int, float]]=None
    created_at_dt: Optional[str]=None

    class Config:
        from_attributes = True



class PutTodoRemindersId(BaseModel):
    id: str = Field(..., max_length=100)
    task_id: Union[int, float] = Field(...)
    remind_at_dt: Optional[str]=None
    is_sent: Optional[Union[int, float]]=None
    created_at_dt: Optional[str]=None

    class Config:
        from_attributes = True



class PutUsersId(BaseModel):
    id: str = Field(..., max_length=100)
    email: str = Field(..., max_length=255)
    password: str = Field(..., max_length=255)
    created_at_dt: Optional[str]=None

    class Config:
        from_attributes = True



class PostPlatformAuthPackageMaysonAuthUserRegister(BaseModel):
    email: str = Field(..., max_length=100)
    password: str = Field(..., max_length=100)

    class Config:
        from_attributes = True



class PostPlatformAuthPackageMaysonAuthUserLogin(BaseModel):
    email: str = Field(..., max_length=100)
    password: str = Field(..., max_length=100)

    class Config:
        from_attributes = True



# Query Parameter Validation Schemas

class GetUsersIdQueryParams(BaseModel):
    """Query parameter validation for get_users_id"""
    id: int = Field(..., ge=1, description="Id")

    class Config:
        populate_by_name = True


class GetTodoListsIdQueryParams(BaseModel):
    """Query parameter validation for get_todo_lists_id"""
    id: int = Field(..., ge=1, description="Id")

    class Config:
        populate_by_name = True


class GetTodoTasksIdQueryParams(BaseModel):
    """Query parameter validation for get_todo_tasks_id"""
    id: int = Field(..., ge=1, description="Id")

    class Config:
        populate_by_name = True


class DeleteTodoTasksIdQueryParams(BaseModel):
    """Query parameter validation for delete_todo_tasks_id"""
    id: int = Field(..., ge=1, description="Id")

    class Config:
        populate_by_name = True


class GetTodoRemindersIdQueryParams(BaseModel):
    """Query parameter validation for get_todo_reminders_id"""
    id: int = Field(..., ge=1, description="Id")

    class Config:
        populate_by_name = True


class DeleteTodoRemindersIdQueryParams(BaseModel):
    """Query parameter validation for delete_todo_reminders_id"""
    id: int = Field(..., ge=1, description="Id")

    class Config:
        populate_by_name = True


class DeleteUsersIdQueryParams(BaseModel):
    """Query parameter validation for delete_users_id"""
    id: int = Field(..., ge=1, description="Id")

    class Config:
        populate_by_name = True


class DeleteTodoListsIdQueryParams(BaseModel):
    """Query parameter validation for delete_todo_lists_id"""
    id: int = Field(..., ge=1, description="Id")

    class Config:
        populate_by_name = True
