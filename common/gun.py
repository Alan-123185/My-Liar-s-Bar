import random

from pydantic import BaseModel


class Gun(BaseModel):

    position: int=random.randint(0, 5)  #子弹的位置 随机数

    def shot(self) -> bool:
        if self.position == 0:
            return True
        else:
            self.position -= 1
            if self.position < 0:
                self.position = 5
            return False
