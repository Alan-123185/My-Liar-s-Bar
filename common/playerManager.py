from pydantic import BaseModel

from common.exceptions import BusinessException
from common.player import Player


class PlayManager(BaseModel):
    """
    玩家管理类
    """
    players: dict[str,Player]={}


    def add_player(self, player: Player) -> bool:
        if player.id in self.players:
            raise BusinessException("玩家已存在")
        self.players[player.id] = player
        return True


    def remove_player(self, player: Player):
        if player.id not in self.players:
            raise BusinessException("玩家不存在")
        del self.players[player.id]
        return True

    def get_player(self, player_id: str) -> Player|None:
        return self.players.get(player_id)

    def list_players(self) -> list[Player]:
        return list(self.players.values())





