import random
import string



#生成一个6位的房间号
def make_room_id():
    return "".join(random.choices(string.ascii_uppercase + string.digits, k=6))


def judge_game_over(room):
    if len(room.alive_players) <= 1:
        return True
    return False
