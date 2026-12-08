import json
from fastapi.responses import FileResponse
from fastapi import FastAPI, WebSocket, WebSocketDisconnect, APIRouter, HTTPException
from fastapi.exceptions import RequestValidationError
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
from request_schema import LoginRequest
from server.connectionManager import ConnectionManager
from server.server_game import dispatch

manager = ConnectionManager()
player_manager=PlayManager()
room_manager = RoomManager()
app = FastAPI()

router = APIRouter(prefix="/Mini Liar's Bar", tags=["Mini Liar's Bar"])


app.add_exception_handler(BusinessException, business_exception_handler) # type: ignore
app.add_exception_handler(HTTPException, http_exception_handler) # type: ignore
app.add_exception_handler(RequestValidationError, validation_exception_handler) # type: ignore
app.add_exception_handler(Exception, unhandled_exception_handler)

@app.get("/")
def index():
    return FileResponse("index.html")

app.include_router(router)

@app.websocket("/ws")
async def websocket_endpoint(websocket: WebSocket):
    await websocket.accept()
    player_id = websocket.query_params.get("player_id")
    if player_id is None:
        await websocket.close()
        return
    await manager.connect(player_id, websocket)
    try:
        while True:
            data = await websocket.receive_json()
            await dispatch(player_id, data, manager, player_manager, room_manager)






    except WebSocketDisconnect:
        manager.disconnect(player_id)








async def send(ws, msg):
    await ws.send_text(json.dumps(msg, ensure_ascii=False))

















@app.post("/login")
async def login(login_request: LoginRequest):
    """
    登录接口，返回玩家信息
    """
    player = Player(id=login_request.player_id)
    player_manager.add_player(player)
    return player