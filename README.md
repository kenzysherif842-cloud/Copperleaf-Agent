# Copperleaf Intelligent Order Recovery Agent

## Team Members
- Mostafa
- Retag
- Kenzy

---

## Company

**Copperleaf Kitchens B**

A restaurant chain that wants to automate customer order recovery using intelligent agents.

---

## Project Overview

This project implements and compares four different intelligent agent architectures to solve the same real-world business problem.

### Business Problem

Customers may experience different issues after placing an order, such as:

- Late Delivery
- Wrong Order
- Missing Items
- Cold Food

Instead of allowing customer service employees to make inconsistent decisions, the system recommends the most appropriate recovery action automatically.

---

## Project Objectives

- Build four different intelligent agents.
- Use the same dataset for all agents.
- Compare the performance of each architecture.
- Demonstrate the strengths and limitations of each approach.

---

## Agent Architectures

### 1. Reactive Agent — ✅ Complete
Uses fixed business rules (if / elif / else).
No AI model is used.

### 2. Deterministic Routing Agent — ✅ Complete
Uses a single constrained Gemini API call, used ONLY for Intent
Classification, to classify each complaint into one of five fixed intents.
All business decisions are implemented in deterministic Python workflows —
the LLM never recommends a Refund, Coupon, Escalate, Reorder, or any other
recovery action; it only outputs an intent label, which Python code then
routes to a fixed, testable workflow.

### 3. Unconstrained ReAct Agent — ✅ Complete
Gives the Gemini model two tools — `get_customer_history` and
`calculate_refund_amount` — and lets it decide freely which to call, in
what order, how many times, and when it's done reasoning. There is no
schema validating its output, no allow-list restricting tool use beyond
what's available, and no step limit. The loop only ends when the model
itself stops requesting tool calls and returns a plain-text final answer.
This is the version that shows what happens with zero guardrails: fast to
build, but nothing stops it from looping longer than necessary or
producing an inconsistently formatted final answer.

### 4. Constrained ReAct Agent — ✅ Complete
Same reasoning loop and same two tools as the Unconstrained agent, but
every step is schema-validated (Pydantic `AgentStep`), every action is
checked against a fixed tool allow-list (`ALLOWED_ACTIONS`), and the loop
is capped at `MAX_STEPS = 6`. It must terminate in either `final_answer`
or `escalate` — there is no path where it can run indefinitely or return
malformed output. Invalid model output triggers a bounded retry (via
`tenacity`) before the agent fails safe into an escalation, rather than
crashing.

---

## Project Structure
Copperleaf-Agent/
├── reactive/
├── routing/
├── unconstrained_react/
│ ├── agent.py
│ ├── tools.py
│ └── main.py
├── constrained_react/
│ ├── schemas.py # AgentStep schema, ALLOWED_ACTIONS, MAX_STEPS
│ ├── tools.py
│ ├── agent.py
│ └── main.py
├── shared/
│ ├── constants.py
│ ├── sample_orders.json
│ └── test_cases.json
├── .env.example
├── .gitignore
├── PROJECT_DESIGN.md
├── README.md
└── requirements.txt
---

## Input Data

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

## Possible Recovery Actions

The intelligent agent may recommend one of the following actions:

- Apologize
- Coupon
- Refund
- Reorder
- Refund + Coupon
- Escalate
- Manual Review

---

## Routing Agent: How to Run

1. Install dependencies:

```bash
pip install -r requirements.txt
```

2. Create a `.env` file in the project root with your Gemini API key:

```env
GEMINI_API_KEY=your_key_here
```

3. Run from inside the `routing/` folder:

```bash
cd routing
python main.py
```

The Routing Agent uses the Google Gemini API strictly for intent
classification. It does not use LangChain and does not implement any
ReAct-style reasoning loop.

---

## Unconstrained ReAct Agent: How to Run

Same `.env` setup as above (shared across all Gemini-backed agents).

Run from inside the `unconstrained_react/` folder:

```bash
cd unconstrained_react
python main.py
```

For each order, the agent decides on its own which tools to call and how
many times before producing a final free-text recommendation. The console
output lists every tool call made, in order, so you can see exactly how
many steps it took and where it diverged from the constrained version on
the same input.

---

## Constrained ReAct Agent: How to Run

Same `.env` setup as above.

Run from inside the `constrained_react/` folder:

```bash
cd constrained_react
python main.py
```

The schema, tool allow-list, and `MAX_STEPS` constant are defined together
at the top of `constrained_react/schemas.py`. The console output prints
the full step-by-step trace (thought, action, tool result) for every
order, plus how many of the `MAX_STEPS` budget it actually used.

---

## Technologies

- Python 3
- JSON
- Visual Studio Code
- Google Gemini API (all three LLM-backed agents)
- Pydantic (schema validation — Constrained ReAct Agent)
- tenacity (bounded retries — Constrained ReAct Agent)

---

## Current Progress

- ✅ Project structure created
- ✅ Shared dataset prepared
- ✅ Test cases created
- ✅ Reactive Agent implemented
- ✅ Deterministic Routing Agent implemented
- ✅ Unconstrained ReAct Agent implemented
- ✅ Constrained ReAct Agent implemented
- ⏳ Comparison table (calls per request, cost/tokens, latency, what broke)
- ⏳ Presentation

---

## Authors

Faculty of Computing and Data Science

Alexandria University