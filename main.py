from fastapi import FastAPI, WebSocket, WebSocketDisconnect, APIRouter, HTTPException
from fastapi.exceptions import RequestValidationError
from loguru import logger

from agent.agentManager import AgentManager
from common.exceptions import BusinessException
from common.exceptionHandlers import (
    business_exception_handler,
    http_exception_handler,
    validation_exception_handler,
    unhandled_exception_handler,
)
from common.player import Player
from common.playerManager import PlayManager
from common.room import RoomManager
from request_schema import LoginRequest, AddAgentRequest
from response_schama import SnapshotResponse, WorldPlayerListResponse
from server.connectionManager import ConnectionManager
from server.server_game import dispatch
import server.handleFunction
manager = ConnectionManager()
player_manager=PlayManager()
room_manager = RoomManager()
agent_manager=AgentManager()
app = FastAPI()

router = APIRouter(prefix="/Mini Liar's Bar", tags=["My Liar's Bar"])


app.add_exception_handler(BusinessException, business_exception_handler) # type: ignore
app.add_exception_handler(HTTPException, http_exception_handler) # type: ignore
app.add_exception_handler(RequestValidationError, validation_exception_handler) # type: ignore
app.add_exception_handler(Exception, unhandled_exception_handler)

app.include_router(router)

@app.websocket("/ws")
async def websocket_endpoint(websocket: WebSocket):
    await websocket.accept()
    player_id = websocket.query_params.get("player_id")
    if player_id is None:
        await websocket.close()
        return
    await manager.connect(player_id, websocket)
    # 断线重连：该玩家还在某个房间里，就连上即推一份全量快照，供其重建牌桌
    player = player_manager.get_player(player_id)
    room = room_manager.get_room(player.room_id) if player and player.room_id else None
    if room:
        await manager.send_to_player(player_id, SnapshotResponse(
            snapshot=room.build_snapshot(),
            current_cards=player.current_pocker,
        ).model_dump())
    try:
        while True:
            data = await websocket.receive_json()
            # WebSocket 上不能用全局 HTTP 异常处理器，就地捕获并翻译成一条 error 消息，连接保持存活
            try:
                await dispatch(player_id, data, manager, player_manager, room_manager)
            except BusinessException as exc:
                await manager.send_to_player(player_id, {"type": "error", "message": exc.message})
            except ValueError as exc:
                await manager.send_to_player(player_id, {"type": "error", "message": f"参数错误:{exc}"})
            except Exception as exc:
                logger.opt(exception=exc).error("WebSocket 处理异常: {}", player_id)
                await manager.send_to_player(player_id, {"type": "error", "message": "服务器内部错误"})
    except WebSocketDisconnect:
        manager.disconnect(player_id)
        # 断线时只清理已经回到大厅的玩家；还在房间里的保留，以便重连恢复
        player = player_manager.get_player(player_id)
        if player and player.room_id is None:
            player_manager.remove_player(player)



@app.post("/login")
async def login(login_request: LoginRequest):
    """
    登录接口，返回玩家信息
    """
    player = Player(id=login_request.player_id)
    player_manager.add_player(player)
    return player


@app.post("/agent_player")
async def set_agent_player(add_agent_request: AddAgentRequest):
    """
    设置玩家为AI代理
    """
    player = player_manager.get_player(add_agent_request.player_id)
    if not player:
        raise HTTPException(status_code=404, detail="玩家不存在")

    return {"message": f"玩家 {name} 已设置为AI代理"}



@app.post("/world")
async def world_player():
    """
    查看世界在线人员列表
    """
    player_list=player_manager.list_players()
    return WorldPlayerListResponse(player_list=[WorldPlayerListResponse.SimplePlayer(id=player.id, status=player.status) for player in player_list])