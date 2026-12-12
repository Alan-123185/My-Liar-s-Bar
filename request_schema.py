from pydantic import BaseModel, Field

from common.pocker import Pocker


class CommonRequest(BaseModel):
    type:str
    player_id:str

class CreateRoomRequest(CommonRequest):
    type: str = "create_room"
    player_id: str



class StartGameRequest(CommonRequest):
    type: str = "start_game"
    room_id: str
    player_id: str

class ReadyRequest(CommonRequest):
    type: str = "ready_game"
    room_id: str
    player_id: str

class ChallengeRequest(CommonRequest):
    type: str = "challenge"
    room_id: str
    player_id: str


class JoinRoomRequest(CommonRequest):
    type: str = "join_room"
    player_id: str
    room_id: str


class LoginRequest(BaseModel):
    player_id: str=Field(max_length=20,min_length=1)


class LeaveRoomRequest(CommonRequest):
    type: str = "leave_room"
    player_id: str
    target_player_id: str
    room_id: str


class PlayCardRequest(CommonRequest):
    type: str = "play_cards"
    player_id: str
    room_id: str
    card: list[Pocker]|None=None


class ChatRequest(CommonRequest):
    type: str = "chat"
    player_id: str
    room_id: str
    content: str = Field(min_length=1, max_length=200)



class WorldChatRequest(CommonRequest):
    type: str = "world_chat"
    player_id: str
    room_id: str
    content: str = Field(min_length=1, max_length=200)


class AddAgentRequest(CommonRequest):
    type: str = "add_agent"
    player_id: str
    room_id: str
    agent_name: str = Field(min_length=1, max_length=20)


class CallAgentRequest(CommonRequest):
    type: str = "call_agent"
    player_id: str
    room_id: str
    agent_name: str = Field(min_length=1, max_length=20)