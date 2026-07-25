"""
Intent Classifier (Deterministic Routing Agent)

Per the Session PDF's "Deterministic Routing" pattern:
    "Use the model only to classify a request, then follow fixed code paths."

This module makes exactly ONE constrained call to the Gemini API per order.
The model's only job is to pick a single label from a fixed, predefined set.
No business rules, no action logic, and no reasoning about WHAT TO DO live
in the prompt -- that decision is made afterwards, in plain Python
(see workflows.py).
"""

import os

import google.generativeai as genai
from dotenv import load_dotenv

load_dotenv()

ALLOWED_INTENTS = [
    "ORDER_DELAY",
    "WRONG_ORDER",
    "MISSING_ITEMS",
    "COLD_FOOD",
    "GENERAL",
]

GEMINI_MODEL_NAME = "gemini-3.5-flash"

# max_output_tokens raised to 200 (not 10) because Gemini 3.x "thinking"
# models consume part of the token budget on internal reasoning tokens
# before writing the answer. The google.generativeai SDK has no field to
# disable thinking, so the fix is giving enough headroom for both the
# hidden thinking tokens and the actual one-word label.
CLASSIFICATION_GENERATION_CONFIG = {
    "temperature": 0,
    "top_p": 0,
    "top_k": 1,
    "max_output_tokens": 200,
}


class IntentClassifier:
    """
    Wraps a single Gemini API call whose only purpose is to classify
    an order's complaint into one of ALLOWED_INTENTS.
    """

    def __init__(self, api_key: str = None, model_name: str = GEMINI_MODEL_NAME):
        resolved_key = api_key or os.getenv("GEMINI_API_KEY")

        if not resolved_key:
            raise ValueError(
                "GEMINI_API_KEY is not set. Add it to your .env file "
                "(see .env.example / README for the expected variable name)."
            )

        genai.configure(api_key=resolved_key)

        self.model = genai.GenerativeModel(
            model_name,
            generation_config=CLASSIFICATION_GENERATION_CONFIG,
        )

    def _build_prompt(self, order: dict) -> str:
        complaint_type = order.get("complaint_type", "None")
        delay_minutes = order.get("delay_minutes", 0)
        missing_items = order.get("missing_items", False)

        prompt = (
            "You are an INTENT CLASSIFIER ONLY for a restaurant order-support "
            "system. You are not a customer support agent and you do not "
            "decide what happens to the order.\n\n"
            "Your ONLY job is to read the order details below and return "
            "exactly one label from the allowed list.\n\n"
            f"Allowed labels: {', '.join(ALLOWED_INTENTS)}\n\n"
            "Strict rules:\n"
            "- Return ONLY one label from the allowed list. Nothing else.\n"
            "- Do NOT explain your reasoning.\n"
            "- Do NOT answer or address the customer.\n"
            "- Do NOT recommend, mention, or imply any business action "
            "(e.g. refund, coupon, reorder, escalate, apologize).\n"
            "- Do NOT generate any extra text, punctuation, or formatting -- "
            "the label word alone is the entire response.\n"
            "- If the situation is ambiguous or does not clearly match any "
            "specific category, return GENERAL.\n\n"
            "Order details:\n"
            f"- complaint_type: {complaint_type}\n"
            f"- delay_minutes: {delay_minutes}\n"
            f"- missing_items: {missing_items}\n\n"
            "Respond with exactly one label from the allowed list above."
        )
        return prompt

    def classify_intent(self, order: dict) -> str:
        prompt = self._build_prompt(order)

        response = self.model.generate_content(prompt)

        candidate = response.candidates[0] if response.candidates else None

        if candidate is None or candidate.finish_reason != 1:  # 1 = STOP (normal completion)
            # 2 = MAX_TOKENS, 3 = SAFETY, 4 = RECITATION, 5 = OTHER
            reason = candidate.finish_reason if candidate else "no candidate"
            print(f"Warning: classification blocked or incomplete (finish_reason={reason}). Falling back to GENERAL.")
            return "GENERAL"

        raw_label = (response.text or "").strip().upper()

        if raw_label not in ALLOWED_INTENTS:
            print(f"Warning: model returned unrecognized label '{raw_label}'. Falling back to GENERAL.")
            return "GENERAL"

        return raw_label