# LangGraph Incident Evidence Agent

A read-only incident-triage workflow that gathers one signal, chooses whether a second lookup is warranted, and streams the evidence and recommendation as JSON Lines. It shows how to make an agent's tool use and decision path inspectable.

```mermaid
flowchart TD
  A[Known service] --> M[Read request and error counts]
  M --> G{Sufficient volume and elevated errors?}
  G -- yes --> D[Read deployment age]
  G -- no --> S[Summarize observed evidence]
  D --> S
```

The tools have a closed Pydantic schema; the repository contains only the fictional `catalog` and `checkout` service fixtures. A recent deployment is a lead, not a diagnosis. The workflow does not run shell commands, connect to an environment, change anything, or call an LLM. Routing is deterministic so traces can be tested. The sample thresholds (100 requests, 5% errors, 30 minutes) are illustrative, not operational SLOs.

```sh
python -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt pytest==8.4.1
python incident_agent.py catalog
python incident_agent.py checkout
python -m pytest -q
```

`catalog` takes both read steps and recommends reviewing the recent deploy. `checkout` takes only the first read and requests more data. This portfolio example focuses on conditional function calling and evidence traces, rather than multi-agent consensus or automated remediation.
