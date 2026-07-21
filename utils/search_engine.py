import numpy as np


def calculate_similarity(query_vector: list[float], chunk_vectors: list[list[float]]) -> list[float]:
    """
    Calculates the cosine similarity between a single query vector and a list of chunk vectors.
    Returns a list of float scores.
    """
    # Convert inputs to numpy arrays
    q = np.array(query_vector)
    vectors = np.array(chunk_vectors)

    # Calculate cosine similarity: (A dot B) / (||A|| * ||B||)
    dot_products = np.dot(vectors, q)
    query_norm = np.linalg.norm(q)
    vector_norms = np.linalg.norm(vectors, axis=1)

    # Avoid division by zero in case of an empty vector
    scores = dot_products / (query_norm * vector_norms + 1e-9)

    return scores.tolist()
