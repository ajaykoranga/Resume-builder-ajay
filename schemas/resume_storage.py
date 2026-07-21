from typing import Optional
from schemas.resume_structure import StructuredResume


async def save_resume_version(
    raw_text: str,
    filename: str,
    source_type: str,
    parent_resume_id: Optional[str] = None,
    version_label: Optional[str] = None,
    user_id: Optional[str] = None,
    structured_data: Optional[StructuredResume] = None,   # <-- new
) -> dict:
    structured_chunks = split_text_into_chunks(
        raw_text, chunk_size=500, chunk_overlap=100)
    chunk_vectors = generate_embeddings_for_chunks(structured_chunks)

    resume_doc = {
        "_id": str(uuid.uuid4()),
        "user_id": user_id,
        "filename": filename,
        "raw_text": raw_text,
        "structured_data": structured_data.model_dump() if structured_data else None,   # <-- new
        "chunks": [
            {"index": chunk.chunk_index, "text": chunk.text, "embedding": vector}
            for chunk, vector in zip(structured_chunks, chunk_vectors)
        ],
        "created_at": datetime.now(timezone.utc),
        "source_type": source_type,
        "parent_resume_id": parent_resume_id,
        "version_label": version_label,
    }

    await resumes_collection.insert_one(resume_doc)

    return {
        "resume_id": resume_doc["_id"],
        "filename": filename,
        "total_chunks": len(structured_chunks),
        "chunks": structured_chunks,
    }
