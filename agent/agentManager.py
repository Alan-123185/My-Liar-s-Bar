from pydantic import BaseModel

from common.exceptions import BusinessException


class AgentManager(BaseModel):
    agents:dict={}


    def add_agent(self,agent):
        self.agents[agent.name]=agent


    def remove_agent(self,agent):
        if agent.name in self.agents:
            del self.agents[agent.name]
            return
        raise BusinessException("代理不存在")


    def call_agent(self,agent_name:str,):
        if agent_name not in self.agents:
            raise BusinessException("代理不存在")
        agent=self.agents[agent_name]
        return agent.call(**kwargs)