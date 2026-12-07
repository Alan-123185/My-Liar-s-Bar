from fastapi import WebSocket

class ConnectionManager:
    def __init__(self):
        # player_id -> 该玩家的 WebSocket 连接
        self.active: dict[str, WebSocket] = {}

    async def connect(self, player_id: str, websocket: WebSocket):
        self.active[player_id] = websocket

    def disconnect(self, player_id: str):
        self.active.pop(player_id, None)

    async def send_to_player(self, player_id: str, message: dict):
        ws = self.active.get(player_id)
        if ws is not None:
            await ws.send_json(message)