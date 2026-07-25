"""
Fixed Workflows (Deterministic Routing Agent)

Per the Session PDF: "Everything after classification is ordinary, testable
code." This module contains ONE function per intent. Each function applies
plain Python business rules to decide the recovery action, reusing the same
ACTIONS / PRIORITY_LEVELS constants as the Reactive Agent so both
architectures stay comparable on the same output vocabulary.

No LLM calls happen anywhere in this file.

Note: the business rules below intentionally mirror the Reactive Agent
(reactive/agent.py). The difference between the two architectures is only
the routing mechanism -- the Reactive Agent reaches these decisions purely
through an if/elif/else chain over the raw order fields, while this agent
reaches the same decisions after a single LLM call first classifies the
order into an intent. The decision logic itself is deliberately unchanged
so the two architectures remain a fair, apples-to-apples comparison.
"""

import os
import sys
# Make shared/constants.py importable regardless of the current working
# directory. routing/ and shared/ are sibling folders under the project root.
_THIS_DIR = os.path.dirname(os.path.abspath(__file__))
_SHARED_DIR = os.path.join(_THIS_DIR, "..", "shared")
if _SHARED_DIR not in sys.path:
    sys.path.append(_SHARED_DIR)

from constants import ACTIONS, PRIORITY_LEVELS  # noqa: E402  (import after sys.path setup)


def handle_order_delay(order: dict) -> dict:
    """
    Fixed workflow for the ORDER_DELAY intent.

    Business logic (plain code, not in any prompt):
    - VIP customer with a long delay (> 40 min) -> Refund + Coupon, Critical.
    - Any customer with a very long delay (> 60 min) -> Escalate, Critical.
    - Moderate delay (15-30 min) -> Coupon, Medium.
    - Minor delay (< 15 min) -> Apologize, Low.
    - Anything else (e.g. delay between 31-60 min, non-VIP) -> Manual Review.

    Parameters:
        order (dict): Order/complaint data.

    Returns:
        dict: Recommended action, reason, and priority.
    """
    delay_minutes = order.get("delay_minutes", 0)
    is_vip = order.get("vip", False)

    # VIP + long delay takes priority over the generic delay bands.
    if is_vip and delay_minutes > 40:
        return {
            "action": "Refund + Coupon",
            "reason": "VIP customer experienced a long delivery delay.",
            "priority": "Critical",
        }

    # Very long delay, regardless of VIP status.
    if delay_minutes > 60:
        return {
            "action": "Escalate",
            "reason": "Very long delivery delay requires escalation.",
            "priority": "Critical",
        }

    # Moderate delay band.
    if 15 <= delay_minutes <= 30:
        return {
            "action": "Coupon",
            "reason": "Moderate delivery delay.",
            "priority": "Medium",
        }

    # Minor delay band.
    if delay_minutes < 15:
        return {
            "action": "Apologize",
            "reason": "Minor delivery delay.",
            "priority": "Low",
        }

    # Anything falling outside the defined bands (e.g. 31-60 min, non-VIP).
    # Routed to Manual Review because no delay-based rule above covers this
    # exact combination confidently enough for an automatic decision.
    return {
        "action": "Manual Review",
        "reason": "Delay does not clearly match a defined delay band.",
        "priority": "Medium",
    }


def handle_wrong_order(order: dict) -> dict:
    """
    Fixed workflow for the WRONG_ORDER intent.

    Business logic: the customer received the wrong items entirely,
    so the correct recovery action is to reorder.

    Parameters:
        order (dict): Order/complaint data.

    Returns:
        dict: Recommended action, reason, and priority.
    """
    return {
        "action": "Reorder",
        "reason": "Customer received the wrong order.",
        "priority": "High",
    }


def handle_missing_items(order: dict) -> dict:
    """
    Fixed workflow for the MISSING_ITEMS intent.

    Business logic: an incomplete order is refunded for the missing portion.

    Parameters:
        order (dict): Order/complaint data.

    Returns:
        dict: Recommended action, reason, and priority.
    """
    return {
        "action": "Refund",
        "reason": "Customer received an incomplete order.",
        "priority": "High",
    }


def handle_cold_food(order: dict) -> dict:
    """
    Fixed workflow for the COLD_FOOD intent.

    Business logic: cold food is a quality complaint rather than a
    fulfillment error, so it is routed for manual review rather than
    an automatic refund -- consistent with test_cases.json's TC-07
    expectation ("Cold Food" -> "Manual Review").

    Parameters:
        order (dict): Order/complaint data.

    Returns:
        dict: Recommended action, reason, and priority.
    """
    # Routed to Manual Review because "cold food" is a subjective quality
    # complaint (not a clear-cut fulfillment error like a wrong or missing
    # item), so a human should judge it rather than an automatic refund.
    return {
        "action": "Manual Review",
        "reason": "Cold food complaint requires manual review of quality issue.",
        "priority": "Medium",
    }


def handle_general(order: dict) -> dict:
    """
    Fixed workflow for the GENERAL intent (catch-all / fallback).

    Business logic: used when the complaint does not fit a specific
    category, or when the classifier could not confidently assign one
    of the other four intents.

    Parameters:
        order (dict): Order/complaint data.

    Returns:
        dict: Recommended action, reason, and priority.
    """
    # Routed to Manual Review because the classifier could not (or should
    # not) confidently place this complaint into one of the four specific
    # intents -- a human needs to look at it rather than guess an action.
    return {
        "action": "Manual Review",
        "reason": "Complaint does not match a specific recovery workflow.",
        "priority": "Medium",
    }


# Maps each allowed intent to its corresponding fixed workflow function.
# This dictionary IS the "Fixed Workflow: Deterministic code" box from the
# Session PDF's routing diagram -- plain code, no model call.
WORKFLOW_MAP = {
    "ORDER_DELAY": handle_order_delay,
    "WRONG_ORDER": handle_wrong_order,
    "MISSING_ITEMS": handle_missing_items,
    "COLD_FOOD": handle_cold_food,
    "GENERAL": handle_general,
}


def run_workflow(intent: str, order: dict) -> dict:
    """
    Look up and execute the fixed workflow for a given intent.

    Parameters:
        intent (str): One of classifier.ALLOWED_INTENTS.
        order (dict): Order/complaint data.

    Returns:
        dict: Recommended action, reason, and priority. Falls back to the
              GENERAL workflow if an unrecognized intent somehow arrives
              here (defensive coding; classifier.py already guarantees
              a valid intent).
    """
    # Look up the workflow function, defaulting to handle_general for safety.
    workflow_fn = WORKFLOW_MAP.get(intent, handle_general)
    decision = workflow_fn(order)

    # Defensive validation: every workflow's output must use the same
    # action/priority vocabulary defined in shared/constants.py, so the
    # Routing Agent stays directly comparable to the Reactive Agent.
    if decision["action"] not in ACTIONS:
        raise ValueError(
            f"Workflow for intent '{intent}' returned an action "
            f"'{decision['action']}' that is not in shared/constants.py ACTIONS."
        )
    if decision["priority"] not in PRIORITY_LEVELS:
        raise ValueError(
            f"Workflow for intent '{intent}' returned a priority "
            f"'{decision['priority']}' that is not in shared/constants.py PRIORITY_LEVELS."
        )

    return decision