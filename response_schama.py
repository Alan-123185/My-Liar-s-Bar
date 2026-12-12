from typing import Literal

from pydantic import BaseModel
from common.player import Player
from common.pocker import Pocker
from common.room import RoomSnapshot


class CommonResponse(BaseModel):
    type:str


class CreateRoomResponse(CommonResponse):
    type:str="create_room"
    room_id: str


class StartGameResponse(CommonResponse):
    type:str="start_game"
    player_id:str
    seat_order: list[str]
    current_cards:list[Pocker]
    target_type:int
    current_turn:str
    turn_deadline:float
    turn: int


class NewTurnResponse(CommonResponse):
    type:str="new_turn"
    player_id:str
    current_cards:list[Pocker]
    target_type:int
    current_turn:str
    turn_deadline:float
    turn: int
    hand_count: int


class JoinRoomResponse(CommonResponse):
    type: str = "join_room"
    room_id: str
    player_list: list[Player]


class ReadyResponse(CommonResponse):
    type: str = "ready_game"
    player_id: str
    is_ready: bool
    player_list: list[Player]


class GameOverResponse(CommonResponse):
    type: str = "game_over"
    winner_id: str


class LeaveRoomResponse(CommonResponse):
    type : str = "leave_room"
    player_id:str
    player_list: list[Player]|None=None
    room_id:str


class SelfPlayCardResponse(CommonResponse):
    type: str = "play_cards"
    player_id: str
    card: list[Pocker]
    current_turn: str
    turn_deadline: float

class OtherPlayCardResponse(CommonResponse):
    type: str = "play_cards"
    player_id: str
    card_count: int
    current_turn: str
    turn_deadline: float


class ChallengeResponse(CommonResponse):
    type: str = "challenge"
    player_id: str
    result: bool
    judge_result:bool
    really_cards: list[Pocker]
    current_turn: str
    turn_deadline: float


class ChatResponse(CommonResponse):
    type: str = "chat"
    player_id: str
    content: str


class SnapshotResponse(CommonResponse):
    type: str = "snapshot"
    snapshot: RoomSnapshot
    current_cards: list[Pocker] | None = None   # 重连者自己的手牌（私有）


class LoginResponse(CommonResponse):
    type: str = "connect_world"
    player_id: str


class WorldChatResponse(CommonResponse):
    type: str = "world_chat"
    player_id: str
    content: str



class WorldPlayerListResponse(BaseModel):



    class SimplePlayer(BaseModel):
        id: str
        status: Literal['idle','in_room','playing']



    player_list: list[SimplePlayer]

