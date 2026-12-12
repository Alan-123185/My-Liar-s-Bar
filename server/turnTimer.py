import asyncio
import time

from loguru import logger
from agent.agentManager import agent_manager
from agent.agent_player import run_agent_turn
from common.exceptions import BusinessException
from common.player import Player
from common.playerManager import PlayManager
from common.room import Room, RoomManager
from config import AI_ACTION_DELAY, AI_TURN_TIMEOUT, TURN_TIMEOUT
from request_schema import ChallengeRequest, PlayCardRequest
from server.connectionManager import ConnectionManager
from server.handlers import handlers


async def _auto_action(room: Room, player_id: str, manager: ConnectionManager, player_manager: PlayManager, room_manager: RoomManager):
    """替当前玩家行动一次：能出牌就随机出一张，只剩自己能出时必须质疑。"""
    try:
        await handlers.function["play_cards"](
            PlayCardRequest(room_id=room.room_id, player_id=player_id, card=[]),
            manager, player_manager, room_manager,
        )
    except BusinessException:
        await handlers.function["challenge"](
            ChallengeRequest(room_id=room.room_id, player_id=player_id),
            manager, player_manager, room_manager,
        )


async def _delayed_agent_turn(agent, room: Room, player: Player, manager: ConnectionManager, player_manager: PlayManager, room_manager: RoomManager):
    """AI 的一手：先停一会，让玩家看完开局 / 新一轮的过场动画再行动。"""
    await asyncio.sleep(AI_ACTION_DELAY)
    await run_agent_turn(agent, room, player, manager, player_manager, room_manager)


async def run_room_loop(room: Room, manager: ConnectionManager, player_manager: PlayManager, room_manager: RoomManager):
    """一个房间唯一的回合驱动：轮谁、等谁的一手、超时兜底、进下一轮。

    handler 只负责校验/改状态/广播，并在行动落地、广播完毕后 signal_turn 放行；
    推进回合只发生在这里。AI 的一手也走这条路：loop 把它叫起来一起等，
    它这一手落地后就取消它余下的思考，保证同一 thread 上只有一次 ainvoke。
    """
    while room.is_start:
        # 每次等回合都在开头现建信号：handler 只可能 signal 到当前这一个
        event = asyncio.Event()
        room.turn_event = event
        player = room._get_current_player()
        # 轮到 AI 就让它一边想，loop 一边等它
        agent = agent_manager.agents.get(player.id) if player.is_agent else None
        thinker = None
        if player.is_agent and room.last_cards and room.must_challenge(player):
            # 只剩 AI 有手牌，直接质疑，跳过等待和模型调用。
            thinker = asyncio.create_task(
                handlers.function["challenge"](
                    ChallengeRequest(room_id=room.room_id, player_id=player.id),
                    manager, player_manager, room_manager,
                )
            )
        elif agent is not None:
            thinker = asyncio.create_task(
                _delayed_agent_turn(agent, room, player, manager, player_manager, room_manager)
            )
        waiter = asyncio.create_task(event.wait())
        watch = {waiter, thinker} if thinker is not None else {waiter}
        # AI 不计时（但给个保险丝防止网关挂起把房间卡死）；人类按 turn_deadline 倒计时，没设过就退回一整个回合时长
        if player.is_agent:
            timeout = AI_TURN_TIMEOUT
        else:
            remaining = (room.turn_deadline or 0) - time.time()
            timeout = remaining if remaining > 0 else TURN_TIMEOUT
        await asyncio.wait(watch, timeout=timeout, return_when=asyncio.FIRST_COMPLETED)
        # 先把 AI 余下的思考停掉并等它收尾，再去判断这一手是否已经落地
        waiter.cancel()
        if thinker is not None:
            thinker.cancel()
        for task in watch:
            try:
                await task
            except asyncio.CancelledError:
                pass
            except Exception as exc:
                logger.opt(exception=exc).error("回合任务异常: {}", room.room_id)
        # 信号没来：要么超时，要么 AI 想完却没出手，都由 loop 替它行动
        if not event.is_set():
            try:
                await _auto_action(room, player.id, manager, player_manager, room_manager)
            except BusinessException as exc:
                # 极少见：AI 的最后一手正改到一半就被取消。当作已行动，下一轮自会接上
                logger.opt(exception=exc).debug("回合兜底被抢先: {} {}", room.room_id, player.id)
            except Exception as exc:
                # 兜底都失败说明回合推不动了，停掉这个房间的循环免得空转
                logger.opt(exception=exc).error("回合循环终止: {}", room.room_id)
                room.turn_task = None
                return


def start_turn_loop(room: Room, manager: ConnectionManager, player_manager: PlayManager, room_manager: RoomManager):
    """开局时为一个房间起唯一的回合驱动。"""
    room.turn_task = asyncio.create_task(
        run_room_loop(room, manager, player_manager, room_manager)
    )


def arm_turn_deadline(room: Room):
    """推进到新回合：刷新截止时间（广播要用它，所以在广播前调用）。"""
    room.turn_deadline = time.time() + TURN_TIMEOUT


def signal_turn(room: Room):
    """玩家这一手已经落地（广播完毕），放行回合 loop 推进回合。"""
    event = room.turn_event
    if event is not None and not event.is_set():
        event.set()
