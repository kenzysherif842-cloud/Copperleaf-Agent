"""
Tools available to the Constrained ReAct Agent.

Every function here is registered in TOOL_MAP, which is the runtime
enforcement of schemas.ALLOWED_ACTIONS: the agent can only ever execute
something that appears in both places.
"""

import json
import os

_THIS_DIR = os.path.dirname(os.path.abspath(__file__))
_HISTORY_PATH = os.path.join(_THIS_DIR, "..", "shared", "customer_history.json")


def get_customer_history(customer_name: str) -> dict:
    """
    Look up a customer's past complaints.

    This is the tool that gives the agent's decision a genuine dependency
    on a previous result -- complaints_last_30_days is NOT in
    sample_orders.json, so the agent has to call this before it can use it.
    """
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
    """
    Compute a suggested refund amount.

    Full refund when items are missing (they didn't get what they paid
    for); half refund otherwise (delay/quality issue, not a fulfillment
    failure).
    """
    pct = 1.0 if missing_items else 0.5
    return {"suggested_refund": round(float(order_value) * pct, 2)}


# Runtime allow-list enforcement: the agent loop looks functions up here,
# so an action can only execute if it is registered in this dict.
TOOL_MAP = {
    "get_customer_history": get_customer_history,
    "calculate_refund_amount": calculate_refund_amount,
}