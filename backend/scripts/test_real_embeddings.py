from time import perf_counter

import numpy as np

from app.embeddings.local_provider import LocalEmbeddingProvider


def cosine_similarity(a, b):
    a = np.array(a)
    b = np.array(b)

    return float(
        np.dot(a, b) / (np.linalg.norm(a) * np.linalg.norm(b))
    )


def main():

    print("Loading embedding model...")

    start = perf_counter()

    provider = LocalEmbeddingProvider()

    load_time = perf_counter() - start

    print(f"Model: {provider.model_name}")
    print(f"Model loading time: {load_time:.2f}s")

    texts = [
        "def add(a, b): return a + b",
        "def sum_numbers(x, y): return x + y",
        "def connect_to_database(): return psycopg.connect()",
        "def subtract(a, b): return a - b",
    ]

    print("\nGenerating embeddings...")

    start = perf_counter()

    embeddings = provider.embed_texts(texts)

    inference_time = perf_counter() - start

    print(f"Total embeddings: {len(embeddings)}")
    print(f"Embedding dimensions: {len(embeddings[0])}")
    print(f"Inference time: {inference_time:.2f}s")

    print("\nVector norms:")

    for i, embedding in enumerate(embeddings):
        norm = np.linalg.norm(embedding)
        print(f"Embedding {i}: {norm:.6f}")

    print("\nCosine similarity results:")

    for i in range(1, len(texts)):

        similarity = cosine_similarity(
            embeddings[0],
            embeddings[i],
        )

        print(f"\nCode 1 vs Code {i + 1}")
        print(f"Code: {texts[i]}")
        print(f"Similarity: {similarity:.4f}")

    print("\nValidation:")

    assert len(embeddings) == len(texts)
    assert all(len(vector) == 384 for vector in embeddings)

    assert all(
        np.isclose(np.linalg.norm(vector), 1.0, atol=1e-5)
        for vector in embeddings
    )

    print("Embedding dimension validation: PASSED")
    print("Normalization validation: PASSED")


if __name__ == "__main__":
    main()