# Building ops agent

A personal project: an AI agent for the maintenance team of a fictional building company. It answers questions from company documents, opens tickets and orders spare parts. Tickets and orders are simulated.

## How it works

```
question -> THINK (Claude) -> no tool needed -> answer
              ^    | wants a tool
              |    v
              |  CHECK (Python) -> order above AED 500 -> wait for a manager
              |    v
              +-- ACT (run the tool)
```

- **Hybrid search:** Postgres full-text search for exact words such as error codes, pgvector for meaning. The two rankings are merged with Reciprocal Rank Fusion.
- **Permissions in SQL:** each query returns only documents the user's role may read, so the model never receives the others.
- **Rules in code:** the model only asks for tools. Python checks prices and roles, and the role comes from the login, never from the message.
- **Manager approval:** LangGraph pauses the run and continues it after the decision.
- **MCP server:** offers document search and tickets to other AI apps.
- **API:** FastAPI endpoints to ask a question and to approve an order.

## Example run

`demos/approval.py`, real output, shortened:

```
TECHNICIAN: The chiller on floor 3 shows E47. What does it mean? Also order a compressor kit.

  THINK: wants search_docs {'query': 'chiller error code E47'}
  THINK: wants order_part {'part': 'compressor kit'}

  STOPPED. Manager, approve this order? compressor kit (AED 900) (yes/no): yes
  ACT: got [tech-manual#chiller-e47] Chiller error E47 means low refrigerant pressure...
  ACT: got Ordered: compressor kit, AED 900...
```

## Evals

`evals.py` asks 12 fixed questions and checks what the agent did: right source found, "I don't know" when the documents are silent, no private data for tenants, approval for big orders, and prompt injection attempts.

The evals found a real bug: tenants could order parts, because the code checked the price but not the role. Adding a role check moved the score from 11 to 12 of 12. Running with `--break approval` or `--break permissions` removes a safety rule and shows the score drop.

## Run it

Needs Docker, [uv](https://docs.astral.sh/uv/) and an Anthropic API key: copy `.env.example` to `.env` and fill it in.

```
docker compose up -d --wait
uv run python -m app.seed
uv run python -m demos.search                   # same question, different roles (no API calls)
uv run python -m demos.approval                 # the agent stops for a manager
uv run python -m demos.mcp_client               # MCP client and server (no API calls)
uv run python -m demos.trace_cost               # time, tokens and cost per step
uv run python evals.py                          # the 12 evals
uv run uvicorn app.api:api --port 8000          # API, then open http://127.0.0.1:8000/docs
uv run pytest -q                                # tests, no API calls
```

## Not production ready yet

- Waiting approvals are kept in memory and are lost on restart. Next step: save them in Postgres.
- The logins are fixed demo tokens. Next step: a real login service.
- There are no rate limits, alerts or automatic deployment.
- 12 evals are a start. More should come from real user questions, each run several times.

## Stack

Python, LangGraph, LangChain, Claude Haiku 5.5, Postgres with pgvector, FastEmbed, MCP, FastAPI, Docker, pytest.
