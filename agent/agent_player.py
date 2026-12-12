from langchain.agents import create_agent
from langchain_openai import ChatOpenAI
from pydantic import BaseModel, ConfigDict, ValidationError

from agent.Prompt import BASE_PROMPT
from agent.Settings import settings
from langchain.tools import tool, ToolRuntime

from common.exceptions import BusinessException
from common.player import Player
from common.playerManager import PlayManager
from common.room import Room, RoomManager
from main import player_manager, room_manager
from request_schema import ChallengeRequest, ChatRequest, PlayCardRequest, AddAgentRequest
from server.connectionManager import ConnectionManager
from server.handlers import handlers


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



async def create_agent_player(name:str,saver):
    return create_agent(
        model=ChatOpenAI(
            api_key=settings.DEFAULT_API_KEY,
            model=settings.DEFAULT_MODEL,
            base_url=settings.DEFAULT_BASE_URL,
        ),
        checkpointer=saver,
        tool=[output, chat, challenge],
        context_schema=TalkContext,
        system_prompt=BASE_PROMPT,
        name=name,
    )



# #根据房间状态生成提示词方便agent了解现状
def current_turn_prompt(room:Room)->str:
    output_prompts = []
    for key in room.round_plays.keys():
        output_prompts+=f'玩家 {key} 在本轮打出{room.round_plays[key]}张"{room.target_type}"\n'
    return  f"本轮的目标牌是{room.target_type}\n你的上家出牌情况:"+"\n".join(output_prompts)+"\n"+ "现在是你的回合，你的手牌是："+str(room._get_current_player().current_pocker)+f"你的时间只有30秒，否则会随机出牌,请你开始行动"

