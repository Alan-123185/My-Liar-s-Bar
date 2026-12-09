from typing import Literal
import random
from pydantic import BaseModel, Field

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
    pokers: list[Pocker] = Field(default_factory=lambda: [
        Pocker(type=t) for t in random.sample(origin_list, len(origin_list))
    ])

    def output(self, count: int) -> list[list[Pocker]]:
        if not 2 <= count <= 4:
            raise BusinessException("游戏人数必须在2-4之间")

        return [self.pokers[i * 5:(i + 1) * 5] for i in range(count)]