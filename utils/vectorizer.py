from sentence_transformers import SentenceTransformer

embedding_model = SentenceTransformer("all-MiniLM-L6-v2")


def generate_embeddings_for_chunks(chunks: list) -> list:
    """
    Accepts either a list of raw strings or a list of ChunkModel objects
    (anything with a .text attribute). Returns a list of plain Python
    float lists (one embedding vector per input item).
    """
    raw_texts = [
        chunk.text if hasattr(chunk, "text") else chunk
        for chunk in chunks
    ]
    vectors = embedding_model.encode(raw_texts)
    return [vec.tolist() for vec in vectors]


if __name__ == "__main__":
    sample_text = ["Python developer with 8 years of experience",
                   "React frontend architecture expert"]
    sample_vectors = embedding_model.encode(sample_text)

    print("Vector 1 Length (Dimensions):", len(sample_vectors[0]))
    print("First few coordinates of Vector 1:", sample_vectors[0][:5])
