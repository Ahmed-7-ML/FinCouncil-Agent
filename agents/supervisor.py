"""
! Supervisor orchestration graph  and the main run_council() entrypoint.
"""

import uuid
from langchain_core.language_models.chat_models import BaseChatModel
from langchain_core.messages import BaseMessage, HumanMessage
from langgraph_supervisor import create_supervisor
from pydantic import Field, BaseModel

from agents.prompts import SUPERVISOR_SYSTEM_PROMPT
from agents.workers import create_workers
from core.models import AgentStepTrace, CouncilResult, DecisionMemo, ProposalInput
from core.rules import evaluate_signoff_requirement, get_doa_tier
from infra.config import get_settings
from infra.llm import get_groq_llm

class MemoDraft(BaseModel):
    """
    > Schema used to convert the committe discussion into a typed DecisionMemo.
    """
    decision: str = Field(default="ESCALATE", description='One of: APPROVE, APPROVE_WITH_CONDITIONS, REJECT, ESALATE')
    risk_level: str = Field(default='MEDIUM', description='One of: LOW, MEDIUM, HIGH')
    executive_summary: str
    compliance_findings: list[str] = Field(default_factory=list)
    financial_findings: list[str] = Field(default_factory=list)
    market_findings: list[str] = Field(default_factory=list)
    recommended_actions: list[str] = Field(default_factory=list)


def build_council_graph(llm: BaseChatModel):
    """
    Build and compile the LangGraph Supervisor workflow.
    Accepting `llm` as an argument (Dependency Injection) lets tests swap in a Fake LLM.
    """
    workers = create_workers(llm)
    workflow = create_supervisor(
        agents=workers,
        model=llm,
        prompt=SUPERVISOR_SYSTEM_PROMPT,
        supervisor_name='council_chair',
        output_mode='full_history'
    )
    # The compiled graph implements the Runnable interface and can be invoked, streamed, batched, and run asynchronously.
    return workflow.compile()
