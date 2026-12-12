"""
! The Way of Communication between agents and between user and agents
"""
from typing import Literal
from pydantic import BaseModel, Field

class ProposalInput(BaseModel):
    """
    > Input descriping the business, vendor or proposal for the ai council
    """
    title: str = Field(..., description='Short title for proposal')
    department: str = Field(..., description='Department submitting proposal')
    vendor: str = Field(..., description='Vendor submitting proposal')
    amount: float = Field(..., gt=0, description='Amount requested for proposal')
    expected_annual_benefit: float = Field(..., ge=0, description='Expected annual benefit of proposal')
    description: str = Field(..., description='Description of proposal')
    project_years: int = Field(..., gt=0, description='Number of years for project hoizon')

class FinancialMetrics(BaseModel):
    """
    > Deterministic financial calculation output produced by python tools
    """
    total_cost: float = Field(..., gt=0, description='Total cost of proposal')
    total_benefit: float = Field(..., ge=0, description='Total benefit of proposal')
    net_benefit: float = Field(..., description='Net benefit of proposal')
    roi: float = Field(..., description='Return on investment of proposal')
    payback_months: float = Field(..., description='Payback period in months of proposal')
    npv: float = Field(..., description='Net present value of proposal')

class DecisionMemo(BaseModel):
    """
    > Structured decision memo output
    """
    decision: Literal["APPROVE", "APPROVE_WITH_CONDITIONS", "REJECT", "ESCALATE"] = Field(..., description='Decision of proposal')
    risk_level: Literal['LOW', 'MEDIUM', 'HIGH'] = Field(..., description='Risk level of proposal')
    doa_tier: Literal['1', '2', '3'] = Field(..., description='Delegation of authority tier of proposal')
    need_human_review: bool = Field(..., description='Whether propsal needs human review')
    signoff_reason: str
    executive_summary: str = Field(..., description='Executive summary of proposal')
    compliance_findings: list[str] = Field(default_factory=list)
    financial_findings: list[str] = Field(default_factory=list)
    market_findings: list[str] = Field(default_factory=list)
    recommended_action: str = Field(..., description='Recommendation of proposal')

class AgentStepTrace(BaseModel):
    """
    > Human-readable log entry of one agent tool for ui and cli display
    """
    speaker: str = Field(..., description='Speaker of agent step trace')
    step_type: Literal['tool_call', 'resoning'] = Field(..., description='Step type of agent step trace')
    content: str = Field(..., description='Content of agent step trace')

class CouncilResult(BaseModel):
    """
    > Complete output returned by ai council for a proposal
    """
    proposal: ProposalInput
    memo: DecisionMemo
    trace: list[AgentStepTrace] = Field(default_factory=list)
    run_id: str | None = None
