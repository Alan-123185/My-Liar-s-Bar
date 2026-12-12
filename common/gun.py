import random

from pydantic import BaseModel, Field


class Gun(BaseModel):

    position: int = Field(default_factory=lambda: random.randint(0, 5))

    def shot(self) -> bool:
        if self.position == 0:
            return True
        else:
            self.position -= 1
            if self.position < 0:
                self.position = 5
            return False
