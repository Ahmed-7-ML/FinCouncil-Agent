"""
! Specialist Worker Agents managed by Fincouncil Supervisor Agent
"""

from langchain.agents import create_agent
from langchain_core.language_models.chat_models import BaseChatModel

from agents.prompts import COMPLIANCE_AUDITOR_SYSTEM_PROMPT, QUANT_ANALYST_SYSTEM_PROMPT, MARKET_RESEARCHER_SYSTEM_PROMPT
from agents.tools import calculate_financials, check_policy, search_web

def create_workers(llm: BaseChatModel) -> list:
    """
    Create 3 specialist worker agents with focused tools and prompts
    """
    compliance_auditor = create_agent(
        model=llm,
        tools=[check_policy],
        name='Compliance Auditor',
        system_prompt=COMPLIANCE_AUDITOR_SYSTEM_PROMPT
    )
    
    quant_analyst = create_agent(
        model=llm,
        tools=[calculate_financials],
        name='Quantitative Analyst',
        system_prompt=QUANT_ANALYST_SYSTEM_PROMPT
    )
    
    market_researcher = create_agent(
        model=llm,
        tools=[search_web],
        name='Market Researcher',
        system_prompt=MARKET_RESEARCHER_SYSTEM_PROMPT
    )
    
    return [compliance_auditor, quant_analyst, market_researcher]
