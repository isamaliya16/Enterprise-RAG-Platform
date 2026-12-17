
import sys
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(PROJECT_ROOT / "backend"))

from app.services.rag import answer_question


question = "How many paid leaves do employees receive?"

print("User Question:", question)
print("\nRunning Basic RAG...\n")

result = answer_question(
    question=question,
    limit=5,
)

print("Generated Answer:")
print(result["answer"])

print("\nRetrieved Sources:")

for source in result["sources"]:
    print(source)

assert result["success"] is True
assert len(result["answer"]) > 0

print("\nBasic RAG integration test: PASSED!")
