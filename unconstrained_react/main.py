import json
import os
import time

from agent import UnconstrainedReactAgent

_THIS_DIR = os.path.dirname(os.path.abspath(__file__))
_ORDERS_PATH = os.path.join(_THIS_DIR, "..", "shared", "sample_orders.json")


def load_orders():
    with open(_ORDERS_PATH, "r", encoding="utf-8") as file:
        return json.load(file)


def main():
    orders = load_orders()
    agent = UnconstrainedReactAgent()

    print("\n===== Unconstrained ReAct Agent Results =====\n")

    for i, order in enumerate(orders):
        decision = agent.decide_action(order)

        print("=" * 50)
        print(f"Order ID        : {order['order_id']}")
        print(f"Customer        : {order['customer_name']}")
        print(f"Delay           : {order['delay_minutes']} minutes")
        print(f"Complaint       : {order['complaint_type']}")
        print(f"VIP             : {order['vip']}")
        print("-" * 50)
        print(f"Tool Calls Used : {decision['steps_used']}")
        for tc in decision["tool_calls"]:
            print(f"  [{tc['step']}] {tc['tool']}({tc['args']}) -> {tc['result']}")
        print("-" * 50)
        print("Final Answer:")
        print(decision["final_text"])
        print("=" * 50)
        print()

        # Same free-tier pacing precaution as routing/main.py.
        if i < len(orders) - 1:
            time.sleep(13)


if __name__ == "__main__":
    main()