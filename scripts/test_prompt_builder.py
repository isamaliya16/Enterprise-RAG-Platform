
import sys
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(PROJECT_ROOT / "backend"))

from app.services.prompt_builder import build_rag_prompt


question = "How many paid leaves do employees receive?"

retrieved_chunks = [
    {
        "text": (
            "Employees receive 20 paid leaves every year."
        )
    },
    {
        "text": (
            "Employees must submit leave requests to their managers."
        )
    },
]

prompt = build_rag_prompt(
    question=question,
    retrieved_chunks=retrieved_chunks,
)

print("Generated RAG Prompt:\n")
print(prompt)

assert question in prompt
assert "20 paid leaves" in prompt
assert "ONLY the provided context" in prompt

print("\nRAG prompt builder test: PASSED!")
