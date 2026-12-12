import asyncio
import time

from agent.agent_player import wake_agent
from common.exceptions import BusinessException
from common.playerManager import PlayManager
from common.room import Room, RoomManager
from config import TURN_TIMEOUT
from request_schema import ChallengeRequest, PlayCardRequest
from server.connectionManager import ConnectionManager
from server.handlers import handlers


async def _on_timeout(room: Room, player_id: str, manager: ConnectionManager, player_manager: PlayManager, room_manager: RoomManager):
    """回合超时：替当前玩家行动一次。"""
    await asyncio.sleep(TURN_TIMEOUT)
    # 醒来先验身份：如果这已经不是该玩家的回合，说明是过期任务，什么都不做
    if not room.is_start or room.current_turn != player_id:
        return
    # 把它自己从句柄上摘掉，否则接下来的重起表会取消当前正在跑的任务
    room.turn_task = None
    try:
        # 能出牌就随机出一张（handle_play_cards 里 cards 为空时自动处理）
        await handlers.function["play_cards"](
            PlayCardRequest(room_id=room.room_id, player_id=player_id, card=[]),
            manager, player_manager, room_manager,
        )
    except BusinessException:
        # 只剩这一人有牌时必须质疑，出牌会被拒，改为自动质疑上家
        await handlers.function["challenge"](
            ChallengeRequest(room_id=room.room_id, player_id=player_id),
            manager, player_manager, room_manager,
        )


def start_turn_timer(room: Room, manager: ConnectionManager, player_manager: PlayManager, room_manager: RoomManager):
    """为一个新回合起表：取消旧表、记录截止时间、起新任务。"""
    cancel_turn_timer(room)
    room.turn_deadline = time.time() + TURN_TIMEOUT
    room.turn_task = asyncio.create_task(
        _on_timeout(room, room.current_turn, manager, player_manager, room_manager)
    )
    # 如果轮到 AI 玩家，就在后台把它叫起来（与超时表并行，谁先动谁生效）
    wake_agent(room, manager, player_manager, room_manager)


def cancel_turn_timer(room: Room):
    """玩家提前行动或游戏结束时，取消当前回合的表。"""
    if room.turn_task is not None:
        room.turn_task.cancel()
        room.turn_task = None
