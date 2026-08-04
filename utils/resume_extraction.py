import json
from schemas.resume_structure import StructuredResume

EXTRACTION_SYSTEM_PROMPT = """You are a resume parser. You will be given messy, raw
extracted text from an uploaded PDF or DOCX resume - it may have odd spacing, broken
line wraps, or merged sections from the extraction process.

Your job: extract the candidate's information into a clean structured form. Do NOT
polish, improve, or rewrite the wording - preserve the candidate's original phrasing
in bullets and summary exactly as written, just reorganize it into structured fields.
This is extraction, not enhancement.

Hard rules:
- NEVER invent contact info, employers, titles, dates, metrics, or achievements not
  present in the source text. If a field isn't in the text (e.g. no GPA mentioned),
  omit it (use null) - do not guess or fabricate.
- If the source text has a section that doesn't cleanly map to a bullet-point format,
  do your best to split it into logical bullets without changing the wording used.
- If NO email is found, use null for contact.email rather than omitting the key.
- Group skills into logical categories (e.g. "Programming Languages", "Frameworks",
  "Tools", "Databases") based on how they're grouped in the source text. If the
  source lists skills without categories, use a single group like "Skills" with
  proficiency set to null.
- Only include awards/languages if the resume text actually has them - return
  empty arrays if not present, do not fabricate.
- Only include an experience entry's "location" if a location is actually stated
  for that role in the text - use null otherwise.
- The source text may contain stray formatting artifacts (odd spacing, repeated
  bullet symbols, broken line wraps) - ignore these, extract the underlying content.

You MUST respond with ONLY a single valid JSON object - no prose before or after it,
no markdown code fences, no explanations. Your entire response must be parseable by
json.loads().

Return ONLY a JSON object matching this exact shape, no markdown, no prose:
{
  "contact": {"name": "...", "email": "...", "phone": "...", "location": "...", "linkedin": "...", "portfolio": "..."},
  "target_role": null,
  "summary": "...",
  "education": [{"institution": "...", "degree": "...", "field_of_study": "...", "start_date": "...", "end_date": "...", "gpa": "..."}],
  "experience": [{"company": "...", "title": "...", "location": null, "start_date": "...", "end_date": "...", "bullets": ["..."]}],
  "skill_groups": [{"category": "...", "proficiency": null, "items": ["..."]}],
  "projects": [{"title": "...", "description": "...", "technologies": ["..."]}],
  "awards": [{"title": "...", "issuer": "...", "date": "..."}],
  "languages": [{"language": "...", "proficiency": "..."}]
}
Keep every key present even if empty (use [] for lists, null for missing strings).
"""


async def extract_structured_resume(ai_client, raw_text: str, max_retries: int = 2) -> StructuredResume:
    last_error = None

    for attempt in range(max_retries + 1):
        try:
            response = await ai_client.chat.completions.create(
                model="llama-3.3-70b-versatile",
                temperature=0.1,
                max_tokens=8000,   # <-- NEW: long/dense resumes were getting truncated mid-JSON
                response_format={"type": "json_object"},
                messages=[
                    {"role": "system", "content": EXTRACTION_SYSTEM_PROMPT},
                    {"role": "user", "content": f"Raw resume text:\n\n{raw_text}"},
                ],
            )
            data = json.loads(response.choices[0].message.content)
            return StructuredResume(**data)
        except Exception as e:
            last_error = e
            print(
                f"[WARN] extract_structured_resume attempt {attempt + 1} failed: {e}")
            continue

    raise last_error
