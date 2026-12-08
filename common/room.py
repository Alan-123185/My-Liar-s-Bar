import random
from typing import Counter, Literal

from pydantic import BaseModel
from common.exceptions import BusinessException
from common.gun import Gun
from common.player import Player
from common.pocker import PockerHeap, Pocker
from config import PlayerStatus, POCKER_TYPE
from tool import make_room_id


class Room(BaseModel):
    players: list[Player]    #到时候开局把这个打乱
    room_id: str|None=None   #只有一个玩家的时候,房间号为空
    is_start: bool = False
    current_turn: int = 0
    owner_id: str|None = None  #房主id
    pocker_heap: PockerHeap|None = None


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
        target_player.room_id = None
        target_player.status = PlayerStatus.IDLE
        if target_player.id == self.owner_id:
            #随机指定一个房主
            if len(self.players)>0:
                self.owner_id = self.players[0].id
        self.players.remove(target_player)
        return True



    def play_cards(self, player: Player, cards: list[Pocker]) -> bool:
        if player.room_id != self.room_id:
            raise BusinessException("玩家不在房间中")
        if player.id != self.players[self.current_turn].id:
            raise BusinessException("不是该玩家的回合")
        # 检查玩家是否拥有这些牌
        if Counter(cards) - Counter(player.current_pocker):
            raise BusinessException("玩家没有这些牌")
        # 移除玩家手中的牌
        for card in cards:
            player.current_pocker.remove(card)
        # 更新当前回合
        self.current_turn = (self.current_turn + 1) % len(self.players)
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
        random.shuffle(self.players)
        return True

    def challenge(self, player: Player,played_cards: list[Pocker],target_type:Literal[POCKER_TYPE.MOON, POCKER_TYPE.SUN,POCKER_TYPE.STAR]) -> bool:
        if player.room_id != self.room_id:
            raise BusinessException("玩家不在房间中")
        if player.id != self.players[self.current_turn].id:
            raise BusinessException("不是该玩家的回合")
        # 处理挑战逻辑
        return any(card.type != target_type for card in played_cards)


    def new_turn(self) -> Player:
        self.current_turn = (self.current_turn + 1) % len(self.players)
        self.pocker_heap = PockerHeap()
        # 发牌
        hands = self.pocker_heap.output(len(self.players))
        for i, p in enumerate(self.players):
            p.current_pocker = hands[i]

    def judge(self,player:Player)-> bool:
        return player.gun.shot()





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
        if player.room_id != room_id:
            raise BusinessException("玩家已在别的房间中")
        if player.room_id == room_id:
            raise BusinessException("玩家已在房间中")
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



