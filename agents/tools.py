"""
Deterministic and External @tool functions used by workers agents
"""

import json
from pathlib import Path
from langchain_core.tools import tool

from core.rules import compute_financial_metrics, get_doa_tier
from infra.config import get_settings

MAX_WEB_SEARCH_CHARS = 1000

def load_policies(policies_path: Path | None = None) -> list[dict]:
    """
    Load corporate policies from json
    """
    path = policies_path or get_settings().policies_path
    if not path.exists():
        raise FileNotFoundError(f"Policies file not found: {path}")
    with path.open('r', encoding='utf-8') as f:
        return json.load(f)

def search_policies_text(topic: str, policies_path: Path | None = None) -> str:
    """
    Match a topic query against policies.json and return readable clauses.
    """
    policies = load_policies(policies_path)
    tokens = {
        word.strip(".,?!").lower()
        for word in topic.split() 
        if len(word) > 2
    }
    scored: list[tuple[int, dict]] = []
    
    for policy in policies:
        haystack = " ".join([
            policy.get("topic", ""),
            policy.get("rule", ""),
            " ".join(policy.get("clauses", []))
        ]).lower()
        
        hits = sum(
            1 for tok in tokens
            if tok in haystack
        )
        
        if hits > 0:
            scored.append((hits, policy))
    
    scored.sort(key=lambda item: item[0], reverse=True)
    
    if not scored:
        return (
            "NO_MATCHING_POLICY: "
            "No relevant policy was found. "
            "Do not assume compliance. "
            "Escalate for manual review."
        )
    top_items = [item for _ , item in scored[: 3]] or policies[:3]
    lines = [
        (
            f"[{policy.get('id', 'UNKNOWN')}] "
            f"{policy.get('topic', '')} - "
            f"{policy.get('rule', '')}\n"
            + "\n".join(policy.get("clauses", []))
        )
    for policy in top_items
    ]

    return "\n\n".join(lines)

@tool
def check_policy(topic: str) -> str:
    """
    Look uo internal dlegation of authority and regulatory compliance tools
    """
    return search_policies_text(topic)

@tool
def calculate_financials(
    amount: float,
    expected_annual_benefit: float,
    project_years: int,
    discount_rate: float = 0.10
) -> str:
    """
    Calculate exact DOA APPROVAL TIER, NPV (10% discount), ROI, PAYBACK MONTHS
    """
    metrics = compute_financial_metrics(
        amount=amount,
        expected_annual_benefit=expected_annual_benefit,
        project_years=project_years,
        discount_rate=discount_rate
    )
    result = {
        'doa_tier': get_doa_tier(amount),
        **metrics
    }
    return json.dumps(result, indent=2)

@tool
def search_web(query: str) -> str:
    """
    Search the web for vendor reputation, SaaS compliance, or marketing pricing
    """
    if not query.strip():
        return "SEARCH_ERROR: Search query cannot be empty."
    
    try:
        from ddgs import DDGS # DuckDuck Go Search
        with DDGS() as ddgs:
            results = list(ddgs.text(query, max_results=3))
        if not results:
            return "No results found for query: " + query
        formatted = [
            (
                f"- {result.get('title', 'Untitled')}\n"
                f"  Summary: {result.get('body', '')}\n"
                f"  URL: {result.get('href', '')}"
            )
            for result in results
        ]

        return "\n\n".join(formatted)
    
    except Exception as e:
        return f"Error during web search: {str(e)}"
