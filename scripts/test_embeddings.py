
from sentence_transformers import SentenceTransformer
from sklearn.metrics.pairwise import cosine_similarity

import numpy as np

MODEL_NAME = "BAAI/bge-small-en-v1.5"

print("Loading embedding model...")

model = SentenceTransformer(MODEL_NAME)

print("Model loaded successfully!")
print("Device:", model.device)

sentences = [
    "Employees can work from home two days per week.",
    "Remote work is allowed for two days every week.",
    "Python is a popular programming language."
]

print("\nGenerating embeddings...")

embeddings = model.encode(
    sentences,
    normalize_embeddings=True
)

print("Embedding shape:", embeddings.shape)
print("Vector dimensions:", embeddings.shape[1])

similarity = cosine_similarity(embeddings)

print("\nSimilarity Matrix:")

for i in range(len(sentences)):
    for j in range(len(sentences)):
        print(f"{similarity[i][j]:.4f}", end="  ")
    print()

print("\nEmbedding test completed successfully!")
