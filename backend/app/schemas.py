from datetime import time

from pydantic import BaseModel, ConfigDict, EmailStr, Field, SecretStr, field_validator


class Input(BaseModel):
    model_config = ConfigDict(extra="forbid")


class Credentials(Input):
    email: EmailStr
    password: SecretStr = Field(min_length=10, max_length=128)


class Slot(Input):
    day: int = Field(ge=1, le=7, description="Monday=1, Sunday=7")
    start_time: time
    end_time: time

    @field_validator("start_time", "end_time")
    @classmethod
    def local_time(cls, value):
        if value.tzinfo is not None:
            raise ValueError("Use campus local time")
        return value


class Profile(Input):
    first_name: str = Field("", max_length=80)
    last_name: str = Field("", max_length=80)
    bio: str = Field("", max_length=1000)
    experience: str = Field("", max_length=2000)
    skill_ids: list[int] = Field(default_factory=list, max_length=100)
    interest_ids: list[int] = Field(default_factory=list, max_length=100)
    availability: list[Slot] = Field(default_factory=list, max_length=100)
