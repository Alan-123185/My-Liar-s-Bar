from typing import Literal
import random
from pydantic import BaseModel

from common.exceptions import BusinessException
from config import POCKER_TYPE

"""
牌类
"""
class Pocker(BaseModel):
    type:Literal[POCKER_TYPE.MAGIC,POCKER_TYPE.STAR,POCKER_TYPE.MOON,POCKER_TYPE.SUN]


"""
牌堆类
"""
origin_list = [1,1,1,1,1,1,2,2,2,2,2,2,3,3,3,3,3,3,0,0]

class PockerHeap(BaseModel):
    pokers: list[Pocker] =random.sample(origin_list, len(origin_list))


    def output(self,count:int) -> list[list[Pocker]]:
        if count<2 or count>4:
            raise BusinessException("游戏人数必须在2-4之间")
        ret=[]
        c=count*5
        for i in range(count):
            ret.append(self.pokers[i-1:c])
            c+=5
        return ret
