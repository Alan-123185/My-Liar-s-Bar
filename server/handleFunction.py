from common.exceptions import BusinessException
from common.playerManager import PlayManager
from common.room import RoomManager
from request_schema import CreateRoomRequest, JoinRoomRequest, LeaveRoomRequest, PlayCardRequest
from response_schama import CreateRoomResponse, JoinRoomResponse, LeaveRoomResponse, PlayCardResponse
from server.connectionManager import ConnectionManager
from server.handlers import handlers


@handlers.register("create_room")
async def handle_create_room(create_room_request:CreateRoomRequest,manager:ConnectionManager,player_manager:PlayManager,room_manager:RoomManager):
    """
    创建房间接口，返回房间信息
    """
    player_id = create_room_request.player_id
    player = player_manager.get_player(player_id)
    if not player:
        raise BusinessException("玩家不存在")
    room = room_manager.create_room(player)
    await manager.send_to_player(player_id,CreateRoomResponse(room_id=room.room_id).model_dump())



@handlers.register("join_room")
async def handle_join_room(join_room_request:JoinRoomRequest,manager:ConnectionManager,player_manager:PlayManager,room_manager:RoomManager):
    """
    加入房间接口，返回房间信息
    """
    room_id = join_room_request.room_id
    player = player_manager.get_player(join_room_request.player_id)
    if not player:
        raise BusinessException("玩家不存在")
    room_manager.add_player(room_id,player)
    players=room_manager.get_room(room_id).players
    #进入房间广播出去
    for player in players:
        await manager.send_to_player(player.id,JoinRoomResponse(player_list=players,room_id=room_id).model_dump())




@handlers.register("leave_room")
async def handle_leave_room(leave_room_request:LeaveRoomRequest,manager:ConnectionManager,player_manager:PlayManager,room_manager:RoomManager):
    """
    离开房间接口，返回房间信息
    """
    room_id = leave_room_request.room_id
    player = player_manager.get_player(leave_room_request.player_id)
    target_player=player_manager.get_player(leave_room_request.target_player_id)
    if not player:
        raise BusinessException("玩家不存在")
    if not target_player:
        raise BusinessException("玩家不存在")
    room=room_manager.get_room(room_id)
    if not room:
        raise BusinessException("房间不存在")
    room.remove_player(player,target_player)
    # 广播给房间里剩下的人
    for p in room.players:
        await manager.send_to_player(p.id,LeaveRoomResponse(player_list=room.players,room_id=room_id,player_id=target_player.id).model_dump())
    # 通知离开的玩家
    await manager.send_to_player(target_player.id,LeaveRoomResponse(player_id=target_player.id,room_id=room_id).model_dump())



@handlers.register("play cards")
async def handle_play_cards(play_card_request:PlayCardRequest, manager: ConnectionManager, player_manager: PlayManager, room_manager: RoomManager):
    """
    处理玩家出牌的请求
    """
    room_id = play_card_request.room_id
    cards = play_card_request.card
    player_id=play_card_request.player_id
    player = player_manager.get_player(player_id)
    if not player:
        raise BusinessException("玩家不存在")
    room = room_manager.get_room(room_id)
    if not room:
        raise BusinessException("房间不存在")
    # 处理出牌逻辑
    room.play_cards(player, cards)
    # 广播给房间里的其他玩家
    for p in room.players:
        await manager.send_to_player(p.id, PlayCardResponse(player_id=player.id,card=cards).model_dump())


@handlers.register("begin_game")
async def handle_begin_game(data: dict, manager: ConnectionManager, player_manager: PlayManager, room_manager: RoomManager):
    """
    处理开始游戏的请求
    """
    room_id = data.get("room_id")
    player_id = data.get("player_id")
    player = player_manager.get_player(player_id)
    if not player:
        raise BusinessException("玩家不存在")
    room = room_manager.get_room(room_id)
    if not room:
        raise BusinessException("房间不存在")
    # 开始游戏逻辑
    room.start_game()
    # 广播给房间里的所有玩家
    for p in room.players:
        await manager.send_to_player(p.id, {"type": "game_started", "data": {"room_id": room.room_id}})