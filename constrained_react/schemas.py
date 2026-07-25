"""
Step Schema, Tool Allow-List, and MAX_STEPS (Constrained ReAct Agent)

These three things live together, at the top of the file, on purpose --
the assignment requires that the schema, the allow-list, and the step
budget be easy to find in the code, not buried inside the loop logic.
"""

from typing import Literal, Optional

from pydantic import BaseModel, Field

# ---------------------------------------------------------------------------
# 1. TOOL ALLOW-LIST
# ---------------------------------------------------------------------------
# The ONLY actions the model is permitted to take. Anything the model
# returns outside this list fails schema validation before it can execute.
ALLOWED_ACTIONS = [
    "get_customer_history",
    "calculate_refund_amount",
    "final_answer",
    "escalate",
]

# ---------------------------------------------------------------------------
# 2. MAX_STEPS
# ---------------------------------------------------------------------------
# Hard budget on reasoning/tool-call turns before the loop is forced to
# stop. This is the guardrail the unconstrained agent does NOT have.
MAX_STEPS = 6

# ---------------------------------------------------------------------------
# 3. STEP SCHEMA
# ---------------------------------------------------------------------------
VALID_FINAL_ACTIONS = [
    "Apologize",
    "Coupon",
    "Refund",
    "Refund + Coupon",
    "Reorder",
    "Manual Review",
]
VALID_PRIORITIES = ["Low", "Medium", "High", "Critical"]


class AgentStep(BaseModel):
    """
    One turn of the ReAct loop. The model MUST return JSON matching this
    shape on every turn -- no free text, no extra/missing fields.
    """

    thought: str = Field(..., description="Brief reasoning for this step.")
    action: Literal[
        "get_customer_history",
        "calculate_refund_amount",
        "final_answer",
        "escalate",
    ]
    action_input: dict = Field(default_factory=dict)

    # Only populated on a terminal step (action == final_answer or escalate).
    final_action: Optional[str] = None
    reason: Optional[str] = None
    priority: Optional[str] = None