"""The agent: think, check, act.

        question
           |
           v
   +--> THINK (Claude) -- no tool needed --> answer
   |       | wants a tool
   |       v
   |    CHECK (our code) -- over AED 500 --> stop, ask a manager
   |       | allowed
   |       v
   +---- ACT (run the tool)
"""

from typing import Literal

from dotenv import load_dotenv
from langchain_anthropic import ChatAnthropic
from langchain_core.messages import SystemMessage, ToolMessage
from langchain_core.runnables import RunnableConfig
from langchain_core.tools import tool
from langgraph.checkpoint.memory import InMemorySaver
from langgraph.graph import END, START, MessagesState, StateGraph
from langgraph.prebuilt import ToolNode
from langgraph.types import interrupt

from app.search import search

load_dotenv()  # reads the API key from .env

APPROVAL_LIMIT = 500  # AED, from policy#purchase-limit
PRICES = {"air filter": 90, "refrigerant R-410A": 450, "compressor kit": 900}  # AED

# ---------- 1. TOOLS: normal Python functions. The text in quotes tells Claude when to use each one. ----------


@tool
def search_docs(query: str, config: RunnableConfig) -> str:
    """Search the company documents. Use it before answering any question about the building."""
    role = config["configurable"]["role"]  # comes from the login, never from Claude
    return "\n".join(f"[{h.source}] {h.content}" for h in search(query, role)) or "Nothing found."


@tool
def create_ticket(location: str, problem: str) -> str:
    """Open a maintenance ticket."""
    return f"Ticket opened for {location}: {problem}"


@tool
def order_part(part: Literal["air filter", "refrigerant R-410A", "compressor kit"], config: RunnableConfig) -> str:
    """Order one spare part."""
    if config["configurable"]["role"] == "tenant":
        return "Not allowed. Tenants cannot order parts."
    return f"Ordered: {part}, AED {PRICES[part]}"


TOOLS = [search_docs, create_ticket, order_part]
RULES = SystemMessage(
    "You help the maintenance team of a building company. Use only facts from search_docs and name the source "
    "in [brackets]. If the documents don't say, answer that you don't know. Keep answers short, in plain text."
)
model = ChatAnthropic(model="claude-haiku-5-5", max_tokens=1000).bind_tools(TOOLS)

# ---------- 2. STEPS of the loop ----------


def think(state: MessagesState):
    return {"messages": [model.invoke([RULES, *state["messages"]])]}


def check(state: MessagesState):
    """Our code decides what needs a manager. Claude has no say here."""
    calls = state["messages"][-1].tool_calls
    big = [c for c in calls if c["name"] == "order_part" and PRICES.get(c["args"].get("part"), 0) > APPROVAL_LIMIT]
    if not big:
        return None
    parts = ", ".join(f"{c['args']['part']} (AED {PRICES[c['args']['part']]})" for c in big)
    if interrupt(f"Manager, approve this order? {parts}") == "yes":  # the agent stops here and its state is saved
        return None
    return {"messages": [ToolMessage("Not done. The manager refused the order.", tool_call_id=c["id"]) for c in calls]}


def after_think(state: MessagesState):
    return "check" if state["messages"][-1].tool_calls else END


def after_check(state: MessagesState):
    return "think" if isinstance(state["messages"][-1], ToolMessage) else "act"


# ---------- 3. GRAPH: connect the steps ----------

graph = StateGraph(MessagesState)
graph.add_node("think", think)
graph.add_node("check", check)
graph.add_node("act", ToolNode(TOOLS))
graph.add_edge(START, "think")
graph.add_conditional_edges("think", after_think, ["check", END])
graph.add_conditional_edges("check", after_check, ["think", "act"])
graph.add_edge("act", "think")
agent = graph.compile(checkpointer=InMemorySaver())
