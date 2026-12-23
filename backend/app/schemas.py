from pydantic import BaseModel, ConfigDict, EmailStr, Field, SecretStr


class Input(BaseModel):
    model_config = ConfigDict(extra="forbid")


class Credentials(Input):
    email: EmailStr
    password: SecretStr = Field(min_length=10, max_length=128)
