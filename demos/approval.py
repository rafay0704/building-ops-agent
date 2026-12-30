"""The agent stops and waits for a manager when an order is above AED 500."""

from langgraph.types import Command

from app.agent import agent

# thread_id = which conversation. role = who is logged in. recursion_limit = stop a runaway loop.
config = {"configurable": {"thread_id": "demo", "role": "technician"}, "recursion_limit": 20}
question = "The chiller on floor 3 shows E47. What does it mean? Also order a compressor kit."
print("TECHNICIAN:", question, "\n")


def run(step):
    for update in agent.stream(step, config, stream_mode="updates"):
        for name, data in update.items():
            if name == "__interrupt__":
                return data[0].value
            for m in (data or {}).get("messages", []):
                for call in getattr(m, "tool_calls", []):
                    print(f"  {name.upper()}: wants {call['name']} {call['args']}")
                if m.type == "tool":
                    print(f"  {name.upper()}: got {str(m.content)[:90]}...")
                elif not m.tool_calls:
                    print("\nAGENT:", m.text)


pending = run({"messages": [("user", question)]})
while pending:
    pending = run(Command(resume=input(f"\n  STOPPED. {pending} (yes/no): ").strip().lower()))
