from typing import Literal
from pydantic import BaseModel
from common.exceptions import BusinessException
from common.gun import Gun
from common.pocker import Pocker

"""
玩家类
"""
class Player(BaseModel):
    id:str
    gun:Gun|None=None
    current_pocker:list[Pocker]|None=None
    is_alive:bool|None=None
    is_ready:bool|None=None
    pulls:int=0   #累计扣动扳机的次数
    room_id:str|None=None
    # 玩家状态:空闲,游戏中,在房间
    status:Literal["playing","in_room","idle"]="idle"
    is_agent:bool=False   #是否是AI代理玩家


    def input(self,pocker_list:list[Pocker])->list[Pocker]:
        if len(pocker_list) != 5:
            raise BusinessException("发牌异常")
        self.current_pocker = pocker_list
        return pocker_list


    def get_current_pocker(self)->list[Pocker]:
        return self.current_pocker


    def output(self,pocker_list:list[Pocker]) -> list[Pocker]:
        if len(pocker_list)<1 or len(pocker_list)>3:
            raise BusinessException("出牌数仅限于1-3张")
        for pocker in pocker_list:
            try:
                self.current_pocker.remove(pocker)
            except Exception as e:
                raise BusinessException(f"出牌异常:{e}")
        return pocker_list


    def set_ready(self):
        if not self.is_ready:
            self.is_ready = True
        else:
            self.is_ready = False












