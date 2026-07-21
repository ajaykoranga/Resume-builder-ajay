# utils/retrieval.py
from utils.vectorizer import generate_embeddings_for_chunks
from db import resumes_collection

# basic what this is doing -->
"""
    How this works in simple terms:
    1. It converts your plain-text search question into a mathematical vector (list of numbers).
    2. It sends that vector to MongoDB Atlas's native vector engine.
    3. Atlas calculates the "closeness" between your query vector and the stored resume chunks.
    
    NOTE ON SCORING (Cosine vs Dot Product):
    MongoDB Atlas $vectorSearch calculates similarity scores using the metric defined 
    in your Atlas Index configuration (usually 'cosine', 'dotProduct', or 'euclidean').
    - If your index uses COSINE, Atlas measures the angle between vectors (1.0 is a perfect match).
    - The score returned by {"$meta": "vectorSearchScore"} tells you exactly how relevant the match is.
    """


async def retrieve_top_chunks(resume_id: str, query: str, top_k: int) -> list[dict]:
    """
    Vectorizes the query, then runs Atlas's native $vectorSearch against the
    chunks.embedding field, filtered to a single resume_id.
    """
    query_vector = generate_embeddings_for_chunks([query])[0]

    pipeline = [
        {
            "$vectorSearch": {
                "index": "vector_index",
                "path": "chunks.embedding",
                "queryVector": query_vector,
                "numCandidates": 100,
                "limit": top_k * 5,  # over-fetch before filtering by resume_id
            }
        },
        {"$unwind": "$chunks"},
        {"$match": {"_id": resume_id}},
        {
            "$project": {
                "_id": 0,
                "text": "$chunks.text",
                "score": {"$meta": "vectorSearchScore"},
            }
        },
        {"$sort": {"score": -1}},
        {"$limit": top_k},
    ]

    cursor = resumes_collection.aggregate(pipeline)
    return await cursor.to_list(length=top_k)
