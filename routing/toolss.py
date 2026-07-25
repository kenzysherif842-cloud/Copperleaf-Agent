"""
Tools available to the Unconstrained ReAct Agent.

Same two tools as constrained_react/tools.py, on purpose -- the fairness
guardrail requires identical inputs/capabilities across all four
architectures so the comparison table means something. TOOL_MAP here is
just a lookup table for execution; unlike the constrained agent, nothing
enforces that the model can ONLY use what's in this dict as a hard rule --
it simply has no other tools available to ask for.
"""

import json
import os

_THIS_DIR = os.path.dirname(os.path.abspath(__file__))
_HISTORY_PATH = os.path.join(_THIS_DIR, "..", "shared", "customer_history.json")


def get_customer_history(customer_name: str) -> dict:
    """Look up a customer's past complaints and how many they filed in the
    last 30 days."""
    with open(_HISTORY_PATH, "r", encoding="utf-8") as f:
        history = json.load(f)

    record = history.get(customer_name)
    if record is None:
        return {
            "customer_name": customer_name,
            "past_complaints": [],
            "complaints_last_30_days": 0,
        }
    return record


def calculate_refund_amount(order_value: float, missing_items: bool = False) -> dict:
    """Compute a suggested refund amount for an order. Full refund when
    items are missing, half refund otherwise."""
    pct = 1.0 if missing_items else 0.5
    return {"suggested_refund": round(float(order_value) * pct, 2)}


TOOL_MAP = {
    "get_customer_history": get_customer_history,
    "calculate_refund_amount": calculate_refund_amount,
}