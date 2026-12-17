
import sys
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(PROJECT_ROOT / "backend"))

from app.services.llm import generate_response


prompt = """
Explain Retrieval Augmented Generation (RAG)
in two simple sentences.
"""

print("Testing Ollama LLM service...")

answer = generate_response(prompt)

print("\nGenerated Answer:")
print(answer)

assert isinstance(answer, str)
assert len(answer) > 0

print("\nOllama LLM service test: PASSED!")
