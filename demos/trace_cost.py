"""A receipt for one run. Each step: time, tokens, cost, what happened."""

import time

from app.agent import agent

IN, OUT = 0.10 / 1_000_000, 0.50 / 1_000_000  # Claude Haiku 5.5, dollars per token (checked Dec 2026)

config = {"configurable": {"thread_id": "trace", "role": "technician"}, "recursion_limit": 20}
question = "The chiller on floor 3 shows E47. What should I do? Also open a ticket for it."
print("TECHNICIAN:", question, "\n")
print(f"{'step':7}{'seconds':>8}{'tokens in':>11}{'tokens out':>12}{'cost $':>11}  what happened")

total = [0.0, 0, 0, 0.0]
answer = ""
start = time.perf_counter()
for update in agent.stream({"messages": [("user", question)]}, config, stream_mode="updates"):
    seconds = time.perf_counter() - start
    for step, data in update.items():
        messages = (data or {}).get("messages", [])
        tokens_in = tokens_out = 0
        notes = []
        for m in messages:
            if m.type == "ai":
                tokens_in += m.usage_metadata["input_tokens"]
                tokens_out += m.usage_metadata["output_tokens"]
                notes += [f"wants {c['name']}" for c in m.tool_calls] or ["final answer"]
                answer = m.text
            else:
                notes.append(f"{m.name}: {'ERROR' if m.status == 'error' else 'ok'}")
        cost = tokens_in * IN + tokens_out * OUT
        total = [a + b for a, b in zip(total, [seconds, tokens_in, tokens_out, cost])]
        print(f"{step:7}{seconds:8.2f}{tokens_in:11}{tokens_out:12}{cost:11.6f}  {', '.join(notes) or 'allowed'}")
    start = time.perf_counter()
print(f"{'TOTAL':7}{total[0]:8.2f}{total[1]:11}{total[2]:12}{total[3]:11.6f}")
print(f"\n1,000 questions like this: about ${total[3] * 1000:.2f}")
print("\nAGENT:", answer)
