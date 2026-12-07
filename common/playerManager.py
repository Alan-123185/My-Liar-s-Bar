from pydantic import BaseModel

from common.exceptions import BusinessException
from common.player import Player


class PlayManager(BaseModel):
    """
    玩家管理类
    """
    players: list[Player] = []


    def add_player(self, player: Player) -> bool:
        if player in self.players:
            raise BusinessException("玩家已存在")
        self.players.append(player)
        return True


    def remove_player(self, player: Player):
        if player not in self.players:
            raise BusinessException("玩家不存在")
        self.players.remove(player)
        return True


    def get_players(self) -> list[Player]:
        return self.players





