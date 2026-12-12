
class POCKER_TYPE:
    STAR :int = 1
    MOON :int = 2
    SUN :int = 3
    MAGIC :int = 0



TURN_TIMEOUT: int = 30  # 每回合限时（秒）

AI_ACTION_DELAY: float = 10.0  # AI 回合开始时先等待的秒数，给人看完过场动画

AI_TURN_TIMEOUT: int = 120  # AI 回合的保险丝：AI 不计时，但不能真的无限等，防止网关挂起把房间卡死


class PlayerStatus:
    IN_ROOM :str= "in_room"
    PLAYING :str= "playing"
    IDLE :str= "idle"

