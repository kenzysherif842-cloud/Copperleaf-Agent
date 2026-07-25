import json

from agent import ReactiveAgent


from pathlib import Path

def load_orders():
    project_root = Path(__file__).resolve().parent.parent
    json_file = project_root / "shared" / "sample_orders.json"

    with open(json_file, "r", encoding="utf-8") as file:
        return json.load(file)

def main():
    # Load orders
    orders = load_orders()

    # Create agent
    agent = ReactiveAgent()

    print("\n===== Reactive Agent Results =====\n")

    # Process each order
    for order in orders:
        decision = agent.decide_action(order)

        print("=" * 50)
        print(f"Order ID        : {order['order_id']}")
        print(f"Customer        : {order['customer_name']}")
        print(f"Delay           : {order['delay_minutes']} minutes")
        print(f"Complaint       : {order['complaint_type']}")
        print(f"VIP             : {order['vip']}")
        print("-" * 50)
        print(f"Matched Rule    : {decision['rule_id']}")
        print(f"Action          : {decision['action']}")
        print(f"Reason          : {decision['reason']}")
        print(f"Priority        : {decision['priority']}")
        print("=" * 50)
        print()


if __name__ == "__main__":
    main()