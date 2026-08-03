import json
from schemas.resume_structure import StructuredResume

EXTRACTION_SYSTEM_PROMPT = """You are a resume parser. You will be given messy, raw
extracted text from an uploaded PDF or DOCX resume - it may have odd spacing, broken
line wraps, or merged sections from the extraction process.

Your job: extract the candidate's information into a clean structured form. Do NOT
polish, improve, or rewrite the wording - preserve the candidate's original phrasing
exactly as written, just reorganize it into structured fields. This is extraction,
not enhancement.

Hard rules:
- NEVER invent contact info, employers, titles, dates, metrics, or achievements not
  present in the source text. If a field isn't in the text, use null - do not guess.
- If skills are grouped under headings (e.g. "Languages & Frameworks", "Databases &
  Cloud") with a proficiency label (e.g. "Advanced", "Intermediate"), preserve that
  grouping in skill_groups. If skills are just a flat list with no grouping, put them
  all in ONE skill_group with category "Skills" and proficiency null.
- Extract Awards/Achievements and Languages sections if present - do not fold them
  into summary or skip them.
- If NO email is found, use null for contact.email rather than omitting the key.

Return ONLY a JSON object matching this exact shape, no markdown, no prose:
{
  "contact": {"name": "...", "email": "...", "phone": "...", "location": "...", "linkedin": "...", "portfolio": "..."},
  "target_role": null,
  "summary": "...",
  "education": [{"institution": "...", "degree": "...", "field_of_study": "...", "start_date": "...", "end_date": "...", "gpa": "..."}],
  "experience": [{"company": "...", "title": "...", "location": "...", "start_date": "...", "end_date": "...", "bullets": ["..."]}],
  "skill_groups": [{"category": "...", "proficiency": "...", "items": ["..."]}],
  "projects": [{"title": "...", "description": "...", "date_range": "...", "technologies": ["..."]}],
  "awards": [{"title": "...", "issuer": "...", "date": "..."}],
  "languages": [{"language": "...", "proficiency": "..."}]
}
Keep every key present even if empty (use [] for lists, null for missing strings).
"""


async def extract_structured_resume(ai_client, raw_text: str) -> StructuredResume:
    """
    Parses messy raw extracted text (from pypdf/python-docx) into a clean
    StructuredResume. Distinct from scratch_generation.py's prompt: this one
    is explicitly told NOT to polish wording, only reorganize - extraction
    should be a faithful transcription, not an improvement pass. Enhancement
    of wording is what /enhance-resume is for, later, once the user opts in.
    """
    response = await ai_client.chat.completions.create(
        model="llama-3.3-70b-versatile",
        temperature=0.1,   # low temp - this is transcription, not creative writing
        response_format={"type": "json_object"},
        messages=[
            {"role": "system", "content": EXTRACTION_SYSTEM_PROMPT},
            {"role": "user", "content": f"Raw resume text:\n\n{raw_text}"},
        ],
    )

    data = json.loads(response.choices[0].message.content)
    return StructuredResume(**data)
