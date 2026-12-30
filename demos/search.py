"""Same question, different roles, different results. No Claude calls."""

from app.search import search

for question, role in [
    ("my flat is too hot", "tenant"),
    ("what do we pay CoolFix per visit", "manager"),
    ("what do we pay CoolFix per visit", "tenant"),
]:
    print(f"\n{role} asks: {question}")
    for hit in search(question, role):
        print("  -", hit.source)
