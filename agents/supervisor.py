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

def format_proposal_prompt(proposal: ProposalInput) -> str:
    """
    Format a proposal input into a clear prompt for the supervisor.
    """
    return (
        "Review this proposal:\n"
        f"- Title: {proposal.title}\n"
        f"- Department: {proposal.department}\n"
        f"- Vendor: {proposal.vendor}\n"
        f"- Cost (USD): ${proposal.amount:,.2f}\n"
        f"- Expected Annual Benefit (USD): ${proposal.expected_annual_benefit:,.2f}\n"
        f"- Project Horizon: {proposal.project_years} years\n"
        f"- Details: {proposal.description}"
    )

def extract_trace(messages: list[BaseMessage]) -> list[AgentStepTrace]:
    """
    Convert LangGraph messages into a clean, readable trace for UI/CLI.
    """
    trace: list[AgentStepTrace] = []
    for msg in messages:
        speaker = getattr(msg, 'name', None) or msg.type
        content = str(msg.content).strip()
        tool_calls = getattr(msg, 'tool_calls', None) or []
        
        if tool_calls:
            calls_desc = ", ".join(f"{tc['name']} ({tc.get('args', {})})" for tc in tool_calls)
            trace.append(AgentStepTrace(speaker=speaker, step_type='tool_call', content=calls_desc))
        elif content:
            trace.append(AgentStepTrace(speaker=speaker, step_type='resoning', content=content))
    return trace

def _synthesize_memo(
    llm: BaseChatModel,
    proposal: ProposalInput,
    messages: list[BaseMessage]
    ) -> DecisionMemo:
    """
    Extract a structured DecisionMemo and apply deterministic core results
    """
    doa_tier = get_doa_tier(proposal.amount)
    final_text = str(messages[-1].content).strip() if messages else "No Committee output."
    
    try:
        structured_llm = llm.with_structured_output(MemoDraft)
        draft = structured_llm.invoke(
            [
                HumanMessage(
                    content=(
                        "Convert this Fincouncil committee review into the required structured memo.\n\n"
                        f"Proposal: {proposal.title} (${proposal.amount:,.2f})\n\n"
                        f"Committee output: \n{final_text}"
                    )
                )
            ]
        )
        
        decision = (
            draft.decision
            if draft.decision in {"APPROVE", "APPROVE_WITH_CONDITIONS", "REJECT", "ESCALATE"}
            else "ESCALATE"
        )
        risk_level = draft.risk_level if draft.risk_level in {"LOW", "MEDIUM", "HIGH"} else "MEDIUM"
        summary = draft.executive_summary
        compliance_findings = draft.compliance_findings
        financial_findings = draft.financial_findings
        market_findings = draft.market_findings
        recommended_actions = draft.recommended_actions
    
    except Exception:
        # Fallback if a fake/minimal LLM does not implement structured output
        decision = "APPROVE_WITH_CONDITIONS"
        risk_level = "MEDIUM"
        summary = final_text
        compliance_findings = []
        financial_findings = []
        market_findings = []
        recommended_actions = ["Review detailed agent trace before final sign-off."]

    needs_signoff, signoff_reason = evaluate_signoff_requirement(
        amount=proposal.amount,
        decision=decision,
        risk_level=risk_level
    )
    
    return DecisionMemo(
        decision=decision,
        risk_level=risk_level,
        doa_tier=doa_tier,
        need_human_review=needs_signoff,
        signoff_reason=signoff_reason,
        executive_summary=summary,
        compliance_findings=compliance_findings,
        financial_findings=financial_findings,
        market_findings=market_findings,
        recommended_action=recommended_actions,
    )

def run_council(proposal: ProposalInput):
    ...
