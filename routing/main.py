import json
import os
from agent import RoutingAgent
_THIS_DIR = os.path.dirname(os.path.abspath(__file__))
_ORDERS_PATH = os.path.join(_THIS_DIR, "..", "shared", "sample_orders.json")
import time
# ... inside your for-loop over orders, after processing each one:
time.sleep(13)  # keeps you under 5 requests/minute with margin

def load_orders():
    with open(_ORDERS_PATH, "r", encoding="utf-8") as file:
        return json.load(file)
def main():
    # Load orders from the same shared dataset used by every architecture,
    # so results stay directly comparable (per PROJECT_DESIGN.md Section 6).
    orders = load_orders()

    # Create the routing agent. Requires GEMINI_API_KEY to be set in .env.
    agent = RoutingAgent()

    print("\n===== Deterministic Routing Agent Results =====\n")

    # Process each order: one classification call + one fixed workflow each.
    for order in orders:
        decision = agent.decide_action(order)

        print("=" * 50)
        print(f"Order ID        : {order['order_id']}")
        print(f"Customer        : {order['customer_name']}")
        print(f"Delay           : {order['delay_minutes']} minutes")
        print(f"Complaint       : {order['complaint_type']}")
        print(f"VIP             : {order['vip']}")
        print("-" * 50)
        print(f"Classified Intent : {decision['intent']}")
        print(f"Action            : {decision['action']}")
        print(f"Reason            : {decision['reason']}")
        print(f"Priority          : {decision['priority']}")
        print("=" * 50)
        print()


if __name__ == "__main__":
    main()