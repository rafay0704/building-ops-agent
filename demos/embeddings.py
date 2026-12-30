"""An embedding is a text turned into numbers. Runs locally, no Claude calls."""

from app.db import embed_documents, embed_query

question = "my flat is too hot"
texts = [
    "The air conditioning is not cooling",
    "Visitor parking is on level B1",
    "Drilling is allowed until 6 PM",
]

numbers = embed_query(question)
print(f'"{question}" becomes {len(numbers)} numbers. The first 5: {[round(float(n), 2) for n in numbers[:5]]}\n')

print("How close is each text in meaning? (higher = closer)")
for text, vector in zip(texts, embed_documents(texts)):
    print(f"  {float(numbers @ vector):.2f}  {text}")
