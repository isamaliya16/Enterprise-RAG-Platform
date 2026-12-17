import sys
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(PROJECT_ROOT / "backend"))

from app.services.rag import answer_question


questions = [
    "How many paid leaves do employees receive?",
    "How many days can employees work from home?",
    "What is the company's annual revenue?",
]

for question in questions:

    print("\nQuestion:", question)

    result = answer_question(
        question=question,
        limit=5,
    )

    print("Answer:", result["answer"])
    print("Sources retrieved:", len(result["sources"]))

    for source in result["sources"]:
        print("Score:", source["score"])

    if "annual revenue" in question.lower():
        assert len(result["sources"]) == 0
        assert "could not find" in result["answer"].lower()

print("\nRAG threshold test: PASSED!")
