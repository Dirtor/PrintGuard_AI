from pydantic import BaseModel


class JobBase(BaseModel):
    name: str


class JobCreate(JobBase):
    pass


class Job(JobBase):
    id: int
    status: str
    success: bool

    class Config:
        orm_mode = True
