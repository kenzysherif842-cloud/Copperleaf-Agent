# Copperleaf Intelligent Order Recovery Agent

## 1. Company

**Company Name:** Copperleaf Kitchens B

**Industry:** Restaurant Chain

---

## 2. Problem Statement

Customers may experience different issues after placing an order such as:

- Late Delivery
- Wrong Order
- Missing Items
- Cold Food

Currently, customer support agents make different decisions depending on their own judgment.

The goal of this project is to build intelligent agents that recommend the most appropriate recovery action consistently.

---

## 3. Inputs

Each order contains:

- Order ID
- Customer Name
- VIP Status
- Order Value
- Delay Minutes
- Complaint Type
- Missing Items
- Previous Complaints

---

## 4. Possible Actions

The agent may recommend one of the following:

- Apologize
- Coupon
- Refund
- Refund + Coupon
- Reorder
- Escalate
- Manual Review

---

## 5. Agent Architectures

The project compares four different architectures:

1. Reactive Agent
2. Deterministic Routing Agent
3. Unconstrained ReAct Agent
4. Constrained ReAct Agent

Each architecture solves the same problem using the same input data.

---

## 6. Shared Dataset

All agents use:

- sample_orders.json
- test_cases.json

to ensure a fair comparison.

---

## 7. Objective

Compare:

- Accuracy
- Flexibility
- Cost
- Response Time
- Decision Quality

for each architecture.