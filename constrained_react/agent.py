"""
Constrained ReAct Agent

Same reasoning loop as the unconstrained agent, but every step is:
  - schema-validated       (schemas.AgentStep, via Pydantic)
  - restricted to an allow-list (schemas.ALLOWED_ACTIONS / tools.TOOL_MAP)
  - capped                 (schemas.MAX_STEPS)
  - required to terminate in "final_answer" or "escalate"

Invalid model output (bad JSON, or JSON that doesn't match AgentStep) is
retried a bounded number of times before the agent gives up and escalates
on its own -- it never guesses or crashes the pipeline.
"""

import json
import os

import google.generativeai as genai
from dotenv import load_dotenv
from pydantic import ValidationError
from tenacity import retry, stop_after_attempt, wait_fixed

from schemas import AgentStep, ALLOWED_ACTIONS, MAX_STEPS
from tools import TOOL_MAP

load_dotenv()

GEMINI_MODEL_NAME = "gemini-3.1-flash-lite"

SYSTEM_INSTRUCTIONS = f"""You are a restaurant order-recovery agent.

On EVERY turn you must respond with ONLY a single JSON object -- no
markdown fences, no commentary outside the JSON -- matching this shape:

{{
  "thought": "<why you're doing this>",
  "action": "<one of: {', '.join(ALLOWED_ACTIONS)}>",
  "action_input": {{...arguments for the action, or {{}} if none...}},
  "final_action": "<Apologize|Coupon|Refund|Refund + Coupon|Reorder|Manual Review, ONLY when action is final_answer>",
  "reason": "<short justification, ONLY when action is final_answer or escalate>",
  "priority": "<Low|Medium|High|Critical, ONLY when action is final_answer or escalate>"
}}

Tools you may call:
- get_customer_history(customer_name): returns past complaints and how
  many complaints this customer filed in the last 30 days.
- calculate_refund_amount(order_value, missing_items): returns a
  suggested refund amount.

Rules:
- You MUST end the conversation with action "final_answer" (final_action,
  reason, and priority filled in) or "escalate" (reason and priority
  filled in). Never stop on any other action.
- You have a maximum of {MAX_STEPS} steps. Use them wisely.
- Never invent an action outside the allowed list above.
"""


class ConstrainedReactAgent:
    """
    Runs the schema-validated, allow-listed, step-capped ReAct loop for a
    single order and returns a final recovery decision.
    """

    def __init__(self, api_key: str = None, model_name: str = GEMINI_MODEL_NAME):
        resolved_key = api_key or os.getenv("GEMINI_API_KEY")
        if not resolved_key:
            raise ValueError(
                "GEMINI_API_KEY is not set. Add it to your .env file "
                "(see .env.example / README)."
            )
        genai.configure(api_key=resolved_key)
        self.model = genai.GenerativeModel(
            model_name,
            system_instruction=SYSTEM_INSTRUCTIONS,
            generation_config={
                "temperature": 0.3,
                "response_mime_type": "application/json",
            },
        )

    @retry(stop=stop_after_attempt(3), wait=wait_fixed(1))
    def _get_validated_step(self, chat) -> AgentStep:
        """
        Ask the model for one step and validate it against AgentStep.
        Retries (bounded, via tenacity) on invalid JSON or a schema
        mismatch before giving up to the caller.
        """
        response = chat.send_message("Continue.")
        raw_text = (response.text or "").strip()
        raw_json = json.loads(raw_text)  # raises json.JSONDecodeError -> retried
        step = AgentStep(**raw_json)  # raises pydantic.ValidationError -> retried

        # Belt-and-suspenders: even though `action` is a Literal in the
        # schema, re-check against the allow-list explicitly so the
        # enforcement is visible here, not only inferred from the type.
        if step.action not in ALLOWED_ACTIONS:
            raise ValueError(f"Action '{step.action}' is not in ALLOWED_ACTIONS.")
        return step

    def decide_action(self, order: dict) -> dict:
        """
        Run the constrained ReAct loop for one order.

        Returns:
            dict: {
                "action": str,       # final recovery action ("Escalate" if forced)
                "reason": str,
                "priority": str,
                "steps_used": int,
                "trace": list[dict], # every step taken, for the comparison table
            }
        """
        chat = self.model.start_chat(history=[])
        chat.send_message(f"Order to evaluate:\n{json.dumps(order, indent=2)}")

        trace = []

        for step_num in range(1, MAX_STEPS + 1):
            try:
                step = self._get_validated_step(chat)
            except (json.JSONDecodeError, ValidationError, ValueError) as exc:
                # Retries already exhausted -- fail safe instead of crashing
                # or guessing an action.
                trace.append({"step": step_num, "error": str(exc)})
                return {
                    "action": "Escalate",
                    "reason": "Agent failed to produce a valid step after retries.",
                    "priority": "High",
                    "steps_used": step_num,
                    "trace": trace,
                }

            trace.append(step.model_dump())

            if step.action == "final_answer":
                return {
                    "action": step.final_action,
                    "reason": step.reason,
                    "priority": step.priority,
                    "steps_used": step_num,
                    "trace": trace,
                }

            if step.action == "escalate":
                return {
                    "action": "Escalate",
                    "reason": step.reason or "Agent chose to escalate.",
                    "priority": step.priority or "High",
                    "steps_used": step_num,
                    "trace": trace,
                }

            # Otherwise this step is a tool call. TOOL_MAP.get() is the
            # runtime allow-list check: only registered tools can execute.
            tool_fn = TOOL_MAP.get(step.action)
            if tool_fn is None:
                observation = {"error": f"'{step.action}' is not an executable tool."}
            else:
                try:
                    observation = tool_fn(**step.action_input)
                except TypeError as exc:
                    observation = {"error": f"Bad arguments for {step.action}: {exc}"}

            chat.send_message(f"Observation: {json.dumps(observation)}")

        # MAX_STEPS exceeded without a final_answer/escalate -- forced stop.
        # This is the guardrail an unconstrained agent could blow straight
        # through; here it can't.
        return {
            "action": "Escalate",
            "reason": f"MAX_STEPS ({MAX_STEPS}) reached without a final decision.",
            "priority": "High",
            "steps_used": MAX_STEPS,
            "trace": trace,
        }