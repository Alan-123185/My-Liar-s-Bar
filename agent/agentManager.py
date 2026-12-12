from pydantic import BaseModel

from common.exceptions import BusinessException


class AgentManager(BaseModel):
    agents:dict={}


    def add_agent(self,agent):
        if self.agents.get(agent.name):
            raise BusinessException("代理已存在")
        self.agents[agent.name]=agent



    def remove_agent(self,agent):
        if agent.name in self.agents:
            del self.agents[agent.name]
            return
        raise BusinessException("代理不存在")



# 全局单例：agent_player / handler 直接引用它，避免再从 main 导入造成循环依赖
agent_manager = AgentManager()
