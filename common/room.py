import random
from typing import Any, Counter, Literal
from pydantic import BaseModel

from agent.agentManager import agent_manager
from common.exceptions import BusinessException
from common.gun import Gun
from common.player import Player
from common.pocker import PockerHeap, Pocker
from config import PlayerStatus, POCKER_TYPE
from tool import make_room_id


class PlayerSnapshot(BaseModel):
    """快照里的单个玩家，只含公开信息"""
    id: str
    is_alive: bool | None = None
    is_ready: bool | None = None
    hand_count: int = 0
    pulls: int = 0   #累计扣动扳机的次数


class RoomSnapshot(BaseModel):
    """重连时用来重建牌桌的房间快照（只含公开信息，私有手牌在 Player.current_pocker）"""
    room_id: str | None = None
    owner_id: str | None = None
    is_start: bool = False
    current_turn: str | None = None
    last_player: str | None = None
    target_type: int | None = None
    turn_deadline: float | None = None
    last_count: int = 0   # 桌上扣着几张（不含牌面，牌面对其他玩家保密）
    players: list[PlayerSnapshot] = []
    seat_order: list[str] = []
    turn: int | None = None


class Room(BaseModel):
    players: list[Player]    # 房间加入顺序
    room_id: str|None=None   #只有一个玩家的时候,房间号为空
    is_start: bool = False
    current_turn: str|None=None  #改为存player_id
    target_type: Literal[POCKER_TYPE.MOON, POCKER_TYPE.SUN,POCKER_TYPE.STAR]|None = None
    owner_id: str|None = None  #房主id
    pocker_heap: PockerHeap|None = None
    last_cards: dict[str, list[Pocker]]|None = None   # 只保留最近一手：{出牌者ID: 牌列表}
    seat_order: list[str] = []           # 本局固定座次，淘汰后仍保留原座
    alive_players: list[Player] = []       #游戏中存活的玩家
    turn_task: Any = None                  #该房间唯一的回合驱动任务
    turn_deadline: float|None = None   #当前回合截止时间戳(供前端倒计时)
    turn_event: Any = None                 #当前回合的放行信号(由回合 loop 建,handler 行动落地后触发)
    chat_log: list[dict] = []             #房间聊天历史
    round_plays: list[str] = []          #本轮出牌记录（按时间顺序，每条如“玩家 X 打出 N 张”，new_turn 清空）
    last_challenge: dict | None = None   #最近一次质疑的裁决结果(challenger/challenged/success/dead/real_cards)
    turn:int=0


    def build_snapshot(self) -> RoomSnapshot:
        """按当前房间状态现算一份快照（不缓存，永远是调用那一刻的真相）。"""
        last_player = None
        last_count = 0
        if self.last_cards:
            last_player = self.get_last_player().id
            last_count = len(self.last_cards[last_player])
        return RoomSnapshot(
            room_id=self.room_id,
            owner_id=self.owner_id,
            is_start=self.is_start,
            current_turn=self.current_turn,
            last_player=last_player,
            target_type=self.target_type,
            turn_deadline=self.turn_deadline,
            last_count=last_count,
            seat_order=self.seat_order,
            players=[
                PlayerSnapshot(
                    id=p.id,
                    is_alive=p.is_alive,
                    is_ready=p.is_ready,
                    hand_count=len(p.current_pocker) if p.current_pocker else 0,
                    pulls=p.pulls,
                )
                for p in self.players
            ],
            turn=self.turn,
        )


    def add_player(self,player:Player)-> bool:
        self.players.append(player)
        player.status=PlayerStatus.IN_ROOM
        return True


    def remove_player(self,player:Player,target_player:Player)-> bool:
        if player.room_id != self.room_id:
            raise BusinessException("玩家不在房间中")
        if target_player not in self.players:
            raise BusinessException("该玩家不在房间中")
        if self.is_start:
            raise BusinessException("游戏已开始,无法踢人")
        if player.id != target_player.id and player.id != self.owner_id:
            raise BusinessException("只有房主才能踢人")
        if target_player.is_agent:
            agent_manager.remove_agent(target_player.id)
        target_player.room_id = None
        target_player.status = PlayerStatus.IDLE
        target_player.is_ready = False
        self.players.remove(target_player)
        if target_player.id == self.owner_id:
            self.owner_id = self.players[0].id if self.players else None
        return True



    def must_challenge(self, player: Player) -> bool:
        with_cards = [p for p in self.alive_players if p.current_pocker]
        return len(with_cards) == 1 and with_cards[0].id == player.id



    def play_cards(self, player: Player, cards: list[Pocker]) -> bool:
        if player.room_id != self.room_id:
            raise BusinessException("玩家不在房间中")
        if player.id != self._get_current_player().id:
            raise BusinessException("不是该玩家的回合")
        if self.must_challenge(player):
            raise BusinessException("该玩家只能质疑上家")
        # 检查玩家是否拥有这些牌
        if Counter(card.type for card in cards) - Counter([card.type for card in player.current_pocker]):
            raise BusinessException("玩家没有这些牌")
        # 移除玩家手中的牌
        for card in cards:
            player.current_pocker.remove(card)
        # 更新当前回合：跳过手牌已出完的玩家，否则会轮到他卡死
        next_player = self._get_next_player(self.current_turn)
        while not next_player.current_pocker:
            next_player = self._get_next_player(next_player.id)
        self.current_turn = next_player.id
        self.last_cards = {player.id: cards}
        self.round_plays.append(f"玩家 {player.id} 打出 {len(cards)} 张")
        return True



    def start_game(self, player: Player) -> bool:
        if player.id != self.owner_id:
            raise BusinessException("只有房主才能开始游戏")
        if len(self.players) < 2 or len(self.players) > 4:
            raise BusinessException("玩家数量必须在2到4个之间")
        if self.is_start:
            raise BusinessException("游戏已开始")
        for player in self.players:
            if not player.is_ready:
                raise BusinessException("有玩家未准备")
        self.is_start = True
        for player in self.players:
            player.status = PlayerStatus.PLAYING
            player.gun=Gun()
            player.is_alive=True
            player.pulls=0
        self.alive_players = list(self.players)
        random.shuffle(self.alive_players)
        self.seat_order = [p.id for p in self.alive_players]
        self.current_turn = self.alive_players[0].id
        return True

    def finish_game(self):
        self.is_start = False
        self.current_turn = self.target_type = self.turn_deadline = None
        self.pocker_heap = self.last_cards = None
        self.turn = 0
        self.seat_order.clear()
        self.alive_players.clear()
        for player in self.players:
            player.status = PlayerStatus.IN_ROOM
            player.is_ready = False
            player.is_alive = player.gun = player.current_pocker = None
            player.pulls = 0


    def challenge(self, player: Player) -> bool:
        if player.room_id != self.room_id:
            raise BusinessException("玩家不在房间中")
        if player.id != self._get_current_player().id:
            raise BusinessException("不是该玩家的回合")
        if not player.is_alive:
            raise BusinessException("玩家已死亡,无法挑战")
        if not self.last_cards:
            raise BusinessException("本轮还没人出牌")
        cards = next(iter(self.last_cards.values()))
        return any(
            card.type != self.target_type and card.type != POCKER_TYPE.MAGIC
            for card in cards
        )

    def new_turn(self):
        alive_players = self.alive_players
        self.pocker_heap = PockerHeap()
        self.turn+=1
        self.round_plays = []
        self.last_cards = None
        self.last_challenge = None
        self.target_type= random.choice([POCKER_TYPE.MOON, POCKER_TYPE.SUN,POCKER_TYPE.STAR])
        # 发牌
        hands = self.pocker_heap.output(len(alive_players))
        for i, p in enumerate(alive_players):
            p.current_pocker = hands[i]

    def judge(self,player:Player) :   #返回最后的评判结果以及下一个回合第一个出牌的玩家id
      player.pulls += 1
      if player.gun.shot():
          next_id = self._get_next_player(player.id).id
          player.is_alive = False
          self.alive_players.remove(player)
          return True, next_id
      return False, player.id

    def _get_current_player(self) -> Player:
        for p in self.alive_players:
            if p.id == self.current_turn:
                return p
        raise BusinessException("当前回合玩家不在存活玩家列表中")


    def get_last_player(self) -> Player:
        if not self.last_cards:
            raise BusinessException("本轮还没人出牌")
        for p in self.alive_players:
            if p.id in self.last_cards:
                return p
        raise BusinessException("上家不在存活玩家列表中")


    #这个函数用来找某个玩家的下家
    def _get_next_player(self,player_id:str) -> Player:
        for i, p in enumerate(self.alive_players):
            if p.id == player_id:
                return self.alive_players[(i + 1) % len(self.alive_players)]
        raise BusinessException("当前玩家不在存活玩家列表中")


class RoomManager(BaseModel):
    rooms: dict[str, Room] = {}


    def create_room(self,player:Player)-> Room:
        if player.status == PlayerStatus.IN_ROOM:
            raise BusinessException("玩家已经在房间中")
        room_id = make_room_id()
        while room_id in self.rooms.keys():
            room_id = make_room_id()
        room = Room(room_id=room_id,players=[player])
        self.rooms[room_id] = room
        room.owner_id = player.id
        player.status = PlayerStatus.IN_ROOM
        player.room_id = room_id
        room.room_id = room_id
        return room



    def delete_room(self,room_id:str,player:Player)-> bool:
        if room_id in self.rooms:
            if player.id == self.rooms[room_id].owner_id:
                del self.rooms[room_id]
                player.room_id = None
                player.status = PlayerStatus.IDLE
                return True
            else:
                raise BusinessException("只有房主才能解散房间")
        raise BusinessException("房间不存在")



    def add_player(self,room_id:str,player:Player)-> bool:
        if room_id not in self.rooms:
            raise BusinessException("房间不存在")
        room = self.rooms[room_id]
        if room.is_start:
            raise BusinessException("游戏已开始,无法加入")
        if player.status != PlayerStatus.IDLE:
            raise BusinessException("玩家不在空闲状态")
        if player.room_id is not None and player.room_id != room_id:
            raise BusinessException("玩家已在别的房间中")
        if len(room.players) >= 4:
            raise BusinessException("房间已满")
        room.add_player(player)
        player.room_id = room_id
        player.status = PlayerStatus.IN_ROOM
        return True


    def list_rooms(self)-> list[Room]:
        return list(self.rooms.values())



    def get_room(self,room_id:str) -> Room|None:
        return self.rooms.get(room_id)



