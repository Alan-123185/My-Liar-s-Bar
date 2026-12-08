from common.playerManager import PlayManager
from common.room import RoomManager
from server.connectionManager import ConnectionManager
from server.handlers import handlers


async def dispatch(
    player_id: str,
    message: dict,
    manager: ConnectionManager,
    player_manager: PlayManager,
    room_manager: RoomManager,
):
    msg_type = message.get("type")
    handler = handlers.get(msg_type)
    if handler is None:
        await manager.send_to_player(player_id, {"type": "error", "data": {"message": f"未知消息类型:{msg_type}"}})
        return
    await handler(player_id, message.get("data", {}), manager, player_manager, room_manager)


