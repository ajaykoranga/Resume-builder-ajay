from pydantic import BaseModel, Field
import json
from schemas import ChunkModel


def split_text_into_chunks(text: str, chunk_size: int = 500, chunk_overlap: int = 100) -> list[ChunkModel]:
    cleaned_text = " ".join(text.split())

    chunks = []
    start = 0
    index = 0
    text_length = len(cleaned_text)

    while start < text_length:
        end = start + chunk_size
        chuck_content = cleaned_text[start:end]
        chunks.append(ChunkModel(chunk_index=index, text=chuck_content))

        start += (chunk_size - chunk_overlap)
        index += 1

        if end >= text_length:
            break

    return chunks
