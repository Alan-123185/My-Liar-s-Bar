import random
import string
from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from common.room import Room


#生成一个6位的房间号
def make_room_id():
    return "".join(random.choices(string.ascii_uppercase + string.digits, k=6))

def judge_game_over(room: "Room"):
    if len(room.alive_players) == 1:
        return True
    return False
