"""
Deterministic Routing Agent

Implements the "Deterministic Routing" architecture from the Session PDF:

    User Request (unstructured) -> Classifier (one constrained call)
    -> Fixed Workflow (deterministic code)

The agent makes exactly ONE Gemini API call per order (for intent
classification) and then hands control entirely to plain Python code
in workflows.py. No ReAct loop, no tool-use loop, no multi-step reasoning
happens here -- that is intentionally out of scope for this architecture
(see unconstrained_react/ and constrained_react/ for those patterns).
"""

from classifier import IntentClassifier
from workflows import run_workflow


class RoutingAgent:
    """
    Deterministic Routing Agent.

    Combines:
      1. IntentClassifier -- the single, constrained LLM call.
      2. workflows.run_workflow -- fixed, testable business logic.

    This mirrors the Session PDF's "Example: Intent Classification" code
    snippet, generalized to this project's five intents.
    """

    def __init__(self, api_key: str = None):
        """
        Initialize the routing agent.

        Parameters:
            api_key (str): Optional explicit Gemini API key, passed through
                            to IntentClassifier. If omitted, the classifier
                            reads GEMINI_API_KEY from the environment/.env.
        """
        # The classifier is the ONLY component in this agent that talks to
        # an LLM. Everything downstream of it is deterministic code.
        self.classifier = IntentClassifier(api_key=api_key)

    def decide_action(self, order: dict) -> dict:
        """
        Decide the recovery action for a single order using the
        deterministic routing pattern: classify once, then run a
        fixed workflow.

        Parameters:
            order (dict): Order/complaint data (see shared/sample_orders.json).

        Returns:
            dict: {
                "intent": str,      # the classified intent label
                "action": str,      # recommended recovery action
                "reason": str,      # human-readable justification
                "priority": str,    # priority level
            }
        """
        # Step 1: one constrained LLM call to classify the complaint.
        intent = self.classifier.classify_intent(order)

        # Step 2: ordinary, testable code decides the actual business outcome.
        decision = run_workflow(intent, order)

        # Attach the intent to the decision so callers/tests can see which
        # category the classifier chose, in addition to the resulting action.
        decision_with_intent = {"intent": intent}
        decision_with_intent.update(decision)

        return decision_with_intent