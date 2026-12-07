from pydantic import BaseModel, Field


class LoginRequest(BaseModel):
    player_id: str=Field(max_length=20,min_length=1)