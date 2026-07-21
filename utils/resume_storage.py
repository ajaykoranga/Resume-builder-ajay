import uuid
from datetime import datetime, timezone
from typing import Optional

from utils.spilt_text_into_chunks import split_text_into_chunks
from utils.vectorizer import generate_embeddings_for_chunks
from db import resumes_collection
from schemas.resume_structure import StructuredResume


async def save_resume_version(
    raw_text: str,
    filename: str,
    source_type: str,
    parent_resume_id: Optional[str] = None,
    version_label: Optional[str] = None,
    user_id: Optional[str] = None,
    structured_data: Optional[StructuredResume] = None,
) -> dict:
    """
    Chunks + embeds raw_text and saves it as a resume document in the SAME
    collection every other endpoint already reads from. This is the key design
    choice: /search, /ask-resume, /analyze-resume, /enhance-resume all just do
    resumes_collection.find_one({"_id": resume_id}) - they don't know or care
    whether a document is an original upload, a tailored version, a from-scratch
    build, or an imported profile. Because of that, all of them work UNCHANGED
    on any version this function creates, immediately, with zero extra code.

    source_type: "uploaded" | "tailored" | "scratch" | "imported"
    parent_resume_id: set for versions DERIVED from an existing resume (e.g. a
      tailored version points back at the original upload it was generated
      from). Left None for original uploads, scratch-built resumes, and
      imported profiles - those don't have a resume "parent" in this system.
      NOTE: this is a flat, one-level link (a tailored version always points
      at an original, never at another tailored version) - good enough for
      now, would need rethinking if we ever allow "tailor a tailored resume."
    version_label: human-readable label - e.g. the target_role for a tailored
      version, or a user-given name for a scratch-built/imported resume.
    """
    structured_chunks = split_text_into_chunks(
        raw_text, chunk_size=500, chunk_overlap=100)
    chunk_vectors = generate_embeddings_for_chunks(structured_chunks)

    resume_doc = {
        "_id": str(uuid.uuid4()),
        "user_id": user_id,   # <-- new
        "filename": filename,
        "raw_text": raw_text,
        "structured_data": structured_data.model_dump() if structured_data else None,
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


async def list_versions(parent_resume_id: str) -> list[dict]:
    """
    Returns every version derived from a given original resume_id - e.g. all
    the tailored versions generated from one uploaded resume.
    """
    cursor = resumes_collection.find({"parent_resume_id": parent_resume_id})
    return await cursor.to_list(length=None)
