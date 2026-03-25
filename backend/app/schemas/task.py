from pydantic import BaseModel, Field, HttpUrl


class CreateTaskRequest(BaseModel):
    url: HttpUrl


class BatchDeleteTasksRequest(BaseModel):
    task_ids: list[str] = Field(min_length=1)
