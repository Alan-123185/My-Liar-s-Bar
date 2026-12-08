from pydantic import BaseModel
from common.player import Player
from common.pocker import Pocker


class CommonResponse(BaseModel):
    type:str


class CreateRoomResponse(CommonResponse):
    type:str="create_room"
    room_id: str


class JoinRoomResponse(CommonResponse):
    type: str = "join_room"
    room_id: str
    player_list: list[Player]


class LeaveRoomResponse(CommonResponse):
    type : str = "leave_room"
    player_id:str
    player_list: list[Player]|None=None
    room_id:str


class PlayCardResponse(CommonResponse):
    type: str = "play_card"
    player_id: str
    card: list[Pocker]
