import random

from agent.agentManager import AgentManager, agent_manager
from agent.agent_player import create_agent_player
from common.exceptions import BusinessException
from common.player import Player
from common.playerManager import PlayManager
from common.room import RoomManager
from request_schema import CreateRoomRequest, JoinRoomRequest, LeaveRoomRequest, PlayCardRequest, ChallengeRequest, \
    StartGameRequest, ReadyRequest, ChatRequest, WorldChatRequest, LoginRequest, AddAgentRequest
from response_schama import CreateRoomResponse, JoinRoomResponse, LeaveRoomResponse, SelfPlayCardResponse, \
    OtherPlayCardResponse, ChallengeResponse, StartGameResponse, NewTurnResponse, ReadyResponse, GameOverResponse, \
    ChatResponse, LoginResponse, WorldChatResponse
from server.connectionManager import ConnectionManager
from server.handlers import handlers
from tool import judge_game_over
from server.turnTimer import arm_turn_deadline, signal_turn, start_turn_loop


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
    room=room_manager.get_room(room_id)
    players=room.players
    #进入房间广播出去
    for p in players:
        await manager.send_to_player(p.id,JoinRoomResponse(player_list=players,room_id=room_id).model_dump())
    #把房间的聊天历史回放给刚进房的玩家
    for msg in room.chat_log:
        await manager.send_to_player(player.id, msg)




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
    if not room.players:
        del room_manager.rooms[room_id]
    # 广播给房间里剩下的人
    for p in room.players:
        await manager.send_to_player(p.id,LeaveRoomResponse(player_list=room.players,room_id=room_id,player_id=target_player.id).model_dump())
    # 通知离开的玩家
    await manager.send_to_player(target_player.id,LeaveRoomResponse(player_id=target_player.id,room_id=room_id).model_dump())





@handlers.register("play_cards")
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
    if not cards:
        #超时随机打出一张牌
        cards=[player.current_pocker[random.randint(0,len(player.current_pocker)-1)]]
    room.play_cards(player, cards)
    # 出牌成功，进入下家的回合，刷新截止时间（广播要带它）
    arm_turn_deadline(room)
    # 广播给房间里的其他玩家
    for p in room.players:
        if p.id==player.id:
            await manager.send_to_player(p.id, SelfPlayCardResponse(player_id=player.id,card=cards,current_turn=room.current_turn,turn_deadline=room.turn_deadline).model_dump())
        else:
            await manager.send_to_player(p.id, OtherPlayCardResponse(player_id=player.id,card_count=len(cards),current_turn=room.current_turn,turn_deadline=room.turn_deadline).model_dump())
    # 广播完毕再放行回合 loop
    signal_turn(room)






@handlers.register("start_game")
async def handle_begin_game(start_game_request: StartGameRequest, manager: ConnectionManager, player_manager: PlayManager, room_manager: RoomManager):
    """
    处理开始游戏的请求
    """
    room_id = start_game_request.room_id
    player_id=start_game_request.player_id
    player = player_manager.get_player(player_id)
    if not player:
        raise BusinessException("玩家不存在")
    room = room_manager.get_room(room_id)
    if not room:
        raise BusinessException("房间不存在")
    # 开始游戏 初始化
    room.start_game(player)
    room.new_turn()
    # 刷新截止时间（广播要带它）
    arm_turn_deadline(room)
    for p in room.players:
        await manager.send_to_player(p.id, StartGameResponse(
            target_type=room.target_type, player_id=p.id, current_cards=p.current_pocker,
            current_turn=room.current_turn, turn_deadline=room.turn_deadline, turn=room.turn,
        ).model_dump())
    # 广播完毕，起这个房间唯一的回合驱动
    start_turn_loop(room, manager, player_manager, room_manager)





@handlers.register("challenge")
async def handle_challenge(challenge_request: ChallengeRequest, manager: ConnectionManager, player_manager: PlayManager, room_manager: RoomManager):
    """
    处理玩家质疑的请求
    """
    player_id = challenge_request.player_id
    player = player_manager.get_player(player_id)
    if not player :
        raise BusinessException("玩家不存在")
    room = room_manager.get_room(challenge_request.room_id)
    if not room:
        raise BusinessException("房间不存在")
    # 处理质疑逻辑
    result = room.challenge(player)
    challenged_id = room.get_last_player().id   #被质疑的上家,须在 current_turn 改变前取
    is_die:bool
    if not result:
        # 如果质疑失败，玩家死亡
        is_die,next_one=room.judge(player)
        room.current_turn=next_one
    else:
        is_die,next_one=room.judge(room.get_last_player())
        room.current_turn=next_one
    really_card = room.last_cards
    room.last_cards = None
    game_over = judge_game_over(room)
    if game_over:
        # 先在裁决时就把终局消息定死（finish_game 会清掉 current_turn/deadline），再放行 loop 让它退出
        result_message = ChallengeResponse(judge_result=is_die, player_id=player.id, result=result,
            really_cards=really_card, current_turn=room.current_turn, turn_deadline=room.turn_deadline).model_dump()
        winner_message = GameOverResponse(winner_id=room.alive_players[0].id).model_dump()
        recipients = [p.id for p in room.players]
        room.finish_game()
        for recipient in recipients:
            await manager.send_to_player(recipient, result_message)
            await manager.send_to_player(recipient, winner_message)
        signal_turn(room)
        return
    # 结算完进入下一轮：先把状态（含发牌）全部落定，再刷新截止时间、广播、最后放行 loop
    room.new_turn()
    # new_turn 会清空 last_challenge，所以裁决结果在它之后才写入，存活到下一次 new_turn
    room.last_challenge = {
        "challenger": player.id,
        "challenged": challenged_id,
        "success": result,
        "dead": is_die,
        "real_cards": [card.type for card in really_card] if really_card else [],
    }
    arm_turn_deadline(room)
    result_message = ChallengeResponse(judge_result=is_die, player_id=player.id, result=result,
        really_cards=really_card, current_turn=room.current_turn, turn_deadline=room.turn_deadline).model_dump()
    for p in room.players:
        await manager.send_to_player(p.id, result_message)
    hand_count = len(room.alive_players[0].current_pocker)
    for p in room.players:
        await manager.send_to_player(p.id, NewTurnResponse(
            player_id=p.id, current_cards=p.current_pocker if p.is_alive else [],
            target_type=room.target_type, current_turn=room.current_turn,
            turn_deadline=room.turn_deadline, turn=room.turn, hand_count=hand_count,
        ).model_dump())
    # 广播完毕再放行回合 loop
    signal_turn(room)



@handlers.register("ready_game")
async def handle_ready_game(ready_game_request: ReadyRequest, manager: ConnectionManager, player_manager: PlayManager, room_manager: RoomManager):
    """
    处理玩家准备的请求
    """
    player_id = ready_game_request.player_id
    player = player_manager.get_player(player_id)
    if not player:
        raise BusinessException("玩家不存在")
    room = room_manager.get_room(ready_game_request.room_id)
    if not room:
        raise BusinessException("房间不存在")
    # 设置玩家为准备状态
    player.set_ready()
    # 广播给房间里的所有玩家
    for p in room.players:
        await manager.send_to_player(p.id, ReadyResponse(player_id=player.id,is_ready=player.is_ready,player_list=room.players).model_dump())


@handlers.register("chat")
async def handle_chat(chat_request: ChatRequest, manager: ConnectionManager, player_manager: PlayManager, room_manager: RoomManager):
    """
    处理聊天请求
    """
    player_id = chat_request.player_id
    player = player_manager.get_player(player_id)
    if not player:
        raise BusinessException("玩家不存在")
    room = room_manager.get_room(chat_request.room_id)
    if not room:
        raise BusinessException("房间不存在")
    # 存进历史并广播给房间里的所有人（随时可聊，不受游戏状态限制）
    message = ChatResponse(player_id=player.id, content=chat_request.content).model_dump()
    room.chat_log.append(message)
    for p in room.players:
        await manager.send_to_player(p.id, message)


@handlers.register("world_chat")
async def handle_world_chat(chat_request: WorldChatRequest, manager: ConnectionManager, player_manager: PlayManager, room_manager: RoomManager):
    """
    处理世界聊天请求
    """
    player_id = chat_request.player_id
    player = player_manager.get_player(player_id)
    if not player:
        raise BusinessException("玩家不存在")
    # 广播给所有在线玩家
    message = WorldChatResponse(player_id=player.id, content=chat_request.content).model_dump()
    for p in player_manager.list_players():
        await manager.send_to_player(p.id, message)



@handlers.register("connect_world")
async def handle_connect_world(chat_request: LoginRequest, manager: ConnectionManager, player_manager: PlayManager, room_manager: RoomManager):
    """
    处理连接世界请求
    """
    player_id = chat_request.player_id
    player = player_manager.get_player(player_id)
    if not player:
        raise BusinessException("玩家不存在")
    # 广播给所有在线玩家
    message = LoginResponse(player_id=player.id).model_dump()
    for p in player_manager.list_players():
        await manager.send_to_player(p.id, message)




@handlers.register("add_agent")
async def handler_add_agent(add_agent_request: AddAgentRequest, manager:ConnectionManager, player_manager: PlayManager, room_manager: RoomManager):
    room_id = add_agent_request.room_id
    requester = player_manager.get_player(add_agent_request.player_id)
    if not requester or requester.room_id != room_id:
        raise BusinessException("玩家不存在")
    room = room_manager.get_room(room_id)
    if not room:
        raise BusinessException("房间不存在")
    if room.owner_id != add_agent_request.player_id:
        raise BusinessException("只有房间所有者可以设置AI代理")
    name = add_agent_request.agent_name
    agent = await create_agent_player(name)
    agent_manager.add_agent(agent)
    player = Player(id=name, is_agent=True,is_ready=True)
    player_manager.add_player(player)
    room_manager.add_player(room_id, player)
    for p in room.players:
        await manager.send_to_player(p.id, JoinRoomResponse(player_list=room.players, room_id=room_id).model_dump())
