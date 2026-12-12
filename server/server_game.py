from common.playerManager import PlayManager
from common.room import RoomManager
from request_schema import (
    ChallengeRequest,
    ChatRequest,
    CreateRoomRequest,
    JoinRoomRequest,
    LeaveRoomRequest,
    PlayCardRequest,
    ReadyRequest,
    StartGameRequest, LoginRequest, AddAgentRequest,
)
from server.connectionManager import ConnectionManager
from server.handlers import handlers


# 消息类型 -> 对应的 request 模型，用来把客户端发来的 data 还原成强类型对象
REQUEST_TYPES = {
    "create_room": CreateRoomRequest,
    "join_room": JoinRoomRequest,
    "leave_room": LeaveRoomRequest,
    "play_cards": PlayCardRequest,
    "start_game": StartGameRequest,
    "challenge": ChallengeRequest,
    "ready_game": ReadyRequest,
    "chat": ChatRequest,
    "world_chat": ChatRequest,
    "connect_world": LoginRequest,
    "add_agent": AddAgentRequest,
}


async def dispatch(
    player_id: str,
    message: dict,
    manager: ConnectionManager,
    player_manager: PlayManager,
    room_manager: RoomManager,
):
    msg_type = message.get("type")
    handler = handlers.function.get(msg_type)
    request_cls = REQUEST_TYPES.get(msg_type)
    if handler is None or request_cls is None:
        await manager.send_to_player(player_id, {"type": "error", "message": f"未知消息类型:{msg_type}"})
        return
    # player_id 只信连接本身，不取客户端在 data 里传的
    data = dict(message.get("data", {}))
    data["player_id"] = player_id
    request = request_cls(**data)
    await handler(request, manager, player_manager, room_manager)

