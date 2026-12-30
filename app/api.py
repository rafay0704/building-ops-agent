"""The agent behind a web API, so a website can use it.

   uv run uvicorn app.api:api --port 8000     then open http://127.0.0.1:8000/docs
"""

from uuid import uuid4

from fastapi import Depends, FastAPI, HTTPException
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from langgraph.types import Command
from pydantic import BaseModel

from app.agent import agent

# Demo logins only. A real deployment uses a login service (for example Microsoft Entra ID).
LOGINS = {"tenant-demo": "tenant", "tech-demo": "technician", "manager-demo": "manager"}
asked_by: dict[str, str] = {}  # conversation id -> role of the person who asked

api = FastAPI(title="Building ops agent", swagger_ui_parameters={"persistAuthorization": True})  # /docs remembers the login


class Question(BaseModel):
    text: str


class Decision(BaseModel):
    approve: bool


def role_of(login: HTTPAuthorizationCredentials = Depends(HTTPBearer())) -> str:
    """The role comes from the login, never from the request text."""
    if login.credentials not in LOGINS:
        raise HTTPException(401, "Unknown login")
    return LOGINS[login.credentials]


def run(step, conversation: str):
    # Always the role of the person who ASKED, also when a manager continues the conversation.
    config = {"configurable": {"thread_id": conversation, "role": asked_by[conversation]}, "recursion_limit": 20}
    result = agent.invoke(step, config)
    if waiting := agent.get_state(config).interrupts:
        return {"conversation": conversation, "status": "waiting for manager", "message": waiting[0].value}
    return {"conversation": conversation, "status": "done", "message": result["messages"][-1].text}


@api.post("/ask")
def ask(question: Question, role: str = Depends(role_of)):
    conversation = str(uuid4())
    asked_by[conversation] = role
    return run({"messages": [("user", question.text)]}, conversation)


@api.post("/approve/{conversation}")
def approve(conversation: str, decision: Decision, role: str = Depends(role_of)):
    if role != "manager":
        raise HTTPException(403, "Only a manager can approve")
    if conversation not in asked_by:
        raise HTTPException(404, "Unknown conversation")
    if not agent.get_state({"configurable": {"thread_id": conversation}}).interrupts:
        raise HTTPException(409, "Nothing is waiting for approval")
    return run(Command(resume="yes" if decision.approve else "no"), conversation)
