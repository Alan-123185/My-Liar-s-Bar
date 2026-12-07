from pydantic import BaseModel
from common.exceptions import BusinessException
from common.player import Player
from common.pocker import PockerHeap
from config import PlayerStatus
from tool import make_room_id


class Room(BaseModel):
    players: list[Player]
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
        if player.id != self.owner_id:
            raise BusinessException("只有房主才能踢人")
        target_player.room_id = None
        target_player.status = PlayerStatus.IDLE
        if target_player.id == self.owner_id:
            #随机指定一个房主
            if len(self.players)>0:
                self.owner_id = self.players[0].id
        self.players.remove(target_player)
        return True


    def leave_room(self,player:Player)-> bool:
        if player.room_id != self.room_id:
            raise BusinessException("玩家不在房间中")
        player.room_id = None
        player.status = PlayerStatus.IDLE
        self.players.remove(player)
        return True






class RoomManager(BaseModel):
    rooms: dict[str, Room] = {}


    def create_room(self,player:Player)-> Room:
        if player.room_id:
            raise BusinessException("玩家已经在房间中")
        room_id = make_room_id()
        while room_id in self.rooms:
            room_id = make_room_id()
        room = Room(room_id=room_id,players=[player])
        self.rooms[room_id] = room
        room.owner_id = player.id
        player.status = PlayerStatus.IN_ROOM
        player.room_id = room_id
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


    def get_rooms(self)-> list[Room]:
        return list(self.rooms.values())












