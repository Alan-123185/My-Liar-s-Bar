import asyncio

from langchain.agents import create_agent
from langchain_openai import ChatOpenAI
from langgraph.checkpoint.memory import InMemorySaver
from loguru import logger
from pydantic import BaseModel, ConfigDict, ValidationError

from agent.Prompt import BASE_PROMPT
from agent.Settings import settings
from langchain.tools import tool, ToolRuntime

from agent.agentManager import agent_manager
from common.exceptions import BusinessException
from common.player import Player
from common.playerManager import PlayManager
from common.room import Room, RoomManager
from config import POCKER_TYPE
from request_schema import ChallengeRequest, ChatRequest, PlayCardRequest
from server.connectionManager import ConnectionManager
from server.handlers import handlers


# agent 记忆：进程内共享，靠 thread_id(=player_id) 区分不同 AI 玩家
saver = InMemorySaver()


class toolResult(BaseModel):
    success: bool
    message: str|None=None
    error: str|None=None


class TalkContext(BaseModel):
    """一个 AI 玩家的行动上下文,由工具经 ToolRuntime 自动注入"""
    model_config = ConfigDict(arbitrary_types_allowed=True)

    player: Player
    room: Room
    manager: ConnectionManager
    player_manager: PlayManager
    room_manager: RoomManager


@tool
async def output(output_list:list[int], runtime:ToolRuntime[TalkContext])->toolResult:
    """
    输出按照索引指定的牌,索引从0开始计数
        output_list (list[int]): 输出的牌的索引列表,注意:从0开始计数,例如[0,1,2]表示出第一张,第二张和第三张牌
    :return:
        返回一个包装好的toolResult对象
    """
    context = runtime.context
    try:
        cards = [context.player.current_pocker[i] for i in output_list]
    except (IndexError, TypeError):
        return toolResult(success=False, error="索引超出你的手牌范围")
    try:
        await handlers.function["play_cards"](
            PlayCardRequest(room_id=context.room.room_id, player_id=context.player.id, card=cards),
            context.manager, context.player_manager, context.room_manager,
        )
    except BusinessException as exc:
        return toolResult(success=False, error=exc.message)
    return toolResult(success=True, message=f"已打出 {len(cards)} 张牌")


@tool
async def chat(content:str, runtime:ToolRuntime[TalkContext])->toolResult:
    """
    在房间里说话。聊天可选，可以诈唬；聊天成功后，若仍轮到你，还需选择出牌或质疑
        content (str): 聊天内容
    :return:
        返回一个包装好的toolResult对象
    """
    context = runtime.context
    try:
        await handlers.function["chat"](
            ChatRequest(room_id=context.room.room_id, player_id=context.player.id, content=content),
            context.manager, context.player_manager, context.room_manager,
        )
    except (BusinessException, ValidationError) as exc:
        return toolResult(success=False, error=str(getattr(exc, "message", exc)))
    return toolResult(success=True, message="已发送")



@tool
async def challenge(runtime:ToolRuntime[TalkContext])->toolResult:
    """
    向上家发起质疑
    :return:
        返回一个包装好的toolResult对象
    """
    context = runtime.context
    try:
        await handlers.function["challenge"](
            ChallengeRequest(room_id=context.room.room_id, player_id=context.player.id),
            context.manager, context.player_manager, context.room_manager,
        )
    except BusinessException as exc:
        return toolResult(success=False, error=exc.message)
    return toolResult(success=True, message="已向上家发起质疑")



async def create_agent_player(name:str):
    return create_agent(
        model=ChatOpenAI(
            api_key=settings.DEFAULT_API_KEY,
            model=settings.DEFAULT_MODEL,
            base_url=settings.DEFAULT_BASE_URL,
        ),
        checkpointer=saver,
        tools=[output, chat, challenge],
        context_schema=TalkContext,
        system_prompt=BASE_PROMPT,
        name=name,
    )



# 牌型编号 -> 中文名，拼提示词时用
POCKER_NAME = {
    POCKER_TYPE.MAGIC: "魔术师",
    POCKER_TYPE.STAR: "星",
    POCKER_TYPE.MOON: "月",
    POCKER_TYPE.SUN: "日",
}


# 根据房间状态生成提示词方便agent了解现状
def current_turn_prompt(room:Room)->str:
    current = room._get_current_player()
    last_player = room.get_last_player()
    # 手牌必须带下标：output 工具按索引出牌
    hand = "、".join(
        f"[{i}]{POCKER_NAME[card.type]}" for i, card in enumerate(current.current_pocker or [])
    )
    # 本轮各玩家累计出牌张数（盖着的牌仍可能虚张声势）
    plays = []
    for p in room.alive_players:
        tag = "（你）" if p.id == current.id else ("（你上家）" if p.id == last_player.id else "")
        plays.append(f"玩家 {p.id}{tag} 已打出 {room.round_plays.get(p.id, 0)} 张")
    lines = [
        f"当前是第 {room.turn} 轮，本轮指定牌是「{POCKER_NAME[room.target_type]}」。",
        "存活玩家：" + "、".join(f"玩家 {p.id}（已扣扳机 {p.pulls} 次）" for p in room.alive_players) + "。",
        "本轮各玩家累计出牌：" + "；".join(plays) + "。",
    ]
    # 质疑裁决结果：上一轮若以质疑收场，这里告诉 AI 谁对谁错、谁出局
    if room.last_challenge:
        c = room.last_challenge
        real = "、".join(POCKER_NAME[t] for t in c["real_cards"]) or "无"
        verdict = "质疑成功，上家确实撒谎" if c["success"] else "质疑失败，上家没说谎"
        death = "，败者中弹出局" if c["dead"] else "，败者只是扣了一次扳机"
        lines.append(
            f"上一次质疑：玩家 {c['challenger']} 质疑玩家 {c['challenged']}，{verdict}，"
            f"翻开的是「{real}」{death}。"
        )
    lines.append(f"现在是你的回合，你的手牌是：{hand}。你只有 30 秒，否则会被随机出牌，请开始行动。")
    return "\n".join(lines)




async def _run_agent_once(agent, room:Room, player:Player, manager:ConnectionManager, player_manager:PlayManager, room_manager:RoomManager):
    """把一个 AI 玩家叫起来行动一次"""
    context = TalkContext(
        player=player, room=room, manager=manager,
        player_manager=player_manager, room_manager=room_manager,
    )
    try:
        await agent.ainvoke(
            {"messages": [{"role": "user", "content": current_turn_prompt(room)}]},
            context=context,
            config={"configurable": {"thread_id": player.id}},
        )
    except Exception as exc:
        logger.opt(exception=exc).error("AI 玩家行动失败: {}", player.id)




def wake_agent(room:Room, manager:ConnectionManager, player_manager:PlayManager, room_manager:RoomManager):
    """如果当前回合是 AI 玩家，就在后台把它叫起来（不阻塞当前请求）"""
    if not room.is_start or not room.current_turn:
        return
    player = room._get_current_player()
    if not player or not player.is_agent:
        return
    agent = agent_manager.agents.get(player.id)
    if agent is None:
        return
    asyncio.create_task(_run_agent_once(agent, room, player, manager, player_manager, room_manager))
