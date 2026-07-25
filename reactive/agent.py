"""
Reactive Agent

This agent uses fixed business rules.
No AI model is used.
"""


class ReactiveAgent:

    def __init__(self):
        """Initialize the reactive agent."""
        pass

    def decide_action(self, order):
        """
        Decide the best recovery action
        based on predefined rules.

        Parameters:
            order (dict): Customer order information

        Returns:
            dict: Recommended action
        """

        # Rule R1: VIP customer with long delay
        if order["vip"] and order["delay_minutes"] > 40:
            return {
                "rule_id": "R1",
                "action": "Refund + Coupon",
                "reason": "VIP customer experienced a long delay.",
                "priority": "Critical"
            }

        # Rule R2: Very long delay
        elif order["delay_minutes"] > 60:
            return {
                "rule_id": "R2",
                "action": "Escalate",
                "reason": "Very long delivery delay.",
                "priority": "Critical"
            }

        # Rule R3: Wrong order
        elif order["complaint_type"] == "Wrong Order":
            return {
                "rule_id": "R3",
                "action": "Reorder",
                "reason": "Customer received the wrong order.",
                "priority": "High"
            }

        # Rule R4: Missing items
        elif order["complaint_type"] == "Missing Items":
            return {
                "rule_id": "R4",
                "action": "Refund",
                "reason": "Customer received an incomplete order.",
                "priority": "High"
            }

        # Rule R7: Cold food
        # Added to make the Cold Food complaint type (documented in
        # PROJECT_DESIGN.md / README.md and listed in constants.py)
        # an explicit, traceable rule instead of silently falling through
        # to DEFAULT. Placed alongside R3/R4 since, like them, it is a
        # complaint-type rule that should be checked before the delay-band
        # rules (R5/R6), consistent with the existing rule ordering.
        elif order["complaint_type"] == "Cold Food":
            return {
                "rule_id": "R7",
                "action": "Manual Review",
                "reason": "Customer reported cold food quality issue.",
                "priority": "Medium"
            }

        # Rule R5: Moderate delay
        elif 15 <= order["delay_minutes"] <= 30:
            return {
                "rule_id": "R5",
                "action": "Coupon",
                "reason": "Moderate delivery delay.",
                "priority": "Medium"
            }

        # Rule R6: Minor delay
        elif order["delay_minutes"] < 15:
            return {
                "rule_id": "R6",
                "action": "Apologize",
                "reason": "Minor delivery delay.",
                "priority": "Low"
            }

        # Default
        else:
            return {
                "rule_id": "DEFAULT",
                "action": "Manual Review",
                "reason": "No matching rule found.",
                "priority": "Medium"
            }