"""
Unconstrained ReAct Agent

Free-form ReAct loop: the model chooses its own tool calls, in whatever
order and however many times it wants, and decides for itself when it's
done. No schema validation, no tool allow-list enforcement, no MAX_STEPS.

Compare this file directly against constrained_react/agent.py -- same
tools, same order data, same underlying problem. The only difference is
what this file does NOT do.
"""

import json
import os

import google.generativeai as genai
from dotenv import load_dotenv

from tools import get_customer_history, calculate_refund_amount, TOOL_MAP

load_dotenv()

GEMINI_MODEL_NAME = "gemini-3.1-flash-lite"

SYSTEM_INSTRUCTIONS = """You are a restaurant order-recovery agent.

Decide what should happen to the order below: Apologize, Coupon, Refund,
Refund + Coupon, Reorder, or Manual Review.

You have two tools available:
- get_customer_history(customer_name): look up past complaints.
- calculate_refund_amount(order_value, missing_items): compute a suggested refund.

Use them however you think is useful -- you decide if, when, and how many
times to call them. When you are done reasoning, give your final answer as
plain text: state the action, the reason, and a priority
(Low/Medium/High/Critical).
"""


class UnconstrainedReactAgent:
    """
    Runs a free-form ReAct loop for a single order. Nothing here validates
    the model's output or caps its steps -- that absence is the entire
    point of this architecture.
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
            tools=[get_customer_history, calculate_refund_amount],
        )

    def decide_action(self, order: dict) -> dict:
        """
        Run the unconstrained loop for one order.

        Returns:
            dict: {
                "final_text": str,          # model's free-text final answer
                "tool_calls": list[dict],   # every tool call made, for the comparison table
                "steps_used": int,
            }
        """
        # Strip previous_complaints out of what the model sees up front --
        # otherwise it can just read the number instead of actually calling
        # get_customer_history, which defeats the point of giving it a tool.
        order_for_prompt = {k: v for k, v in order.items() if k != "previous_complaints"}

        chat = self.model.start_chat(enable_automatic_function_calling=False)
        response = chat.send_message(
            f"Order to evaluate:\n{json.dumps(order_for_prompt, indent=2)}"
        )

        tool_calls = []
        step = 0

        # No MAX_STEPS on purpose. If the model never stops requesting
        # tools, this keeps going -- that is the honest, intentional
        # behavior of this architecture, not a bug to patch with a cap.
        while True:
            candidate = response.candidates[0]
            function_call_parts = [
                part for part in candidate.content.parts if part.function_call
            ]

            if not function_call_parts:
                final_text = response.text if hasattr(response, "text") else ""
                return {
                    "final_text": final_text,
                    "tool_calls": tool_calls,
                    "steps_used": step,
                }

            step += 1
            fc = function_call_parts[0].function_call
            tool_name = fc.name
            tool_args = dict(fc.args)

            tool_fn = TOOL_MAP.get(tool_name)
            if tool_fn is None:
                # Nothing here rejects an unknown tool outright -- there
                # is no allow-list. We just report back that it doesn't
                # exist and let the model decide what to do next.
                result = {"error": f"Unknown tool requested: {tool_name}"}
            else:
                try:
                    result = tool_fn(**tool_args)
                except TypeError as exc:
                    result = {"error": f"Bad arguments for {tool_name}: {exc}"}

            tool_calls.append(
                {"step": step, "tool": tool_name, "args": tool_args, "result": result}
            )

            response = chat.send_message(
                genai.protos.Content(
                    parts=[
                        genai.protos.Part(
                            function_response=genai.protos.FunctionResponse(
                                name=tool_name,
                                response={"result": result},
                            )
                        )
                    ]
                )
            )