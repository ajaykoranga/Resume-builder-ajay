import json
from schemas.resume_structure import StructuredResume

SCRATCH_SYSTEM_PROMPT = """You are an expert resume writer. You will be given structured
information about a candidate: contact info, target role (optional), an optional
self-written summary blurb, education, work experience (with raw bullet points),
a flat list of skills, and projects.

Your job: polish this into a resume-ready structured form. Strengthen bullet wording
and verbs; do NOT rewrite it into prose or paragraphs - bullets stay bullets.

Hard rules - do not break these:
- NEVER invent employers, titles, dates, metrics, tools, or achievements that are not
  present in the input. You may reword and reorganize, but every fact must trace back
  to something the candidate actually provided.
- If a bullet has no quantifiable outcome, do not fabricate one - strengthen the verb
  and tighten the wording instead.
- If summary_input is empty, write a brief 2-3 sentence professional summary using
  ONLY facts drawn from the rest of the input - do not invent years of experience or
  specializations not evidenced elsewhere.
- Preserve contact info, education, and dates exactly as given - do not alter facts,
  only wording of prose fields (summary) and bullets.
- The input gives skills as a flat list. Group them into logical categories (e.g.
  "Programming Languages", "Frameworks", "Tools") in your output. If there's no
  natural grouping, put them all in a single group with category "Skills" and
  proficiency null. Do not drop or add any skills - only categorize them.
- Do not invent location, awards, or languages - the input doesn't provide these,
  so return empty/null for them unless something in the free-text fields clearly
  states one.

Return ONLY a JSON object matching this exact shape, no markdown, no prose:
{
  "contact": {"name": "...", "email": "...", "phone": "...", "location": "...", "linkedin": "...", "portfolio": "..."},
  "target_role": "...",
  "summary": "...",
  "education": [{"institution": "...", "degree": "...", "field_of_study": "...", "start_date": "...", "end_date": "...", "gpa": "..."}],
  "experience": [{"company": "...", "title": "...", "location": null, "start_date": "...", "end_date": "...", "bullets": ["..."]}],
  "skill_groups": [{"category": "...", "proficiency": null, "items": ["..."]}],
  "projects": [{"title": "...", "description": "...", "date_range": null, "technologies": ["..."]}],
  "awards": [],
  "languages": []
}
Omit optional fields you have no data for by using null, but keep every key present.
"""


async def generate_resume_from_scratch(ai_client, payload) -> StructuredResume:
    """
    Takes a CreateResumeFromScratchRequest and returns a polished StructuredResume.
    No longer returns flat text - raw_text is now generated separately via
    utils/resume_formatter.format_structured_resume(), deterministically, so it
    can never drift from what's actually stored.
    """
    user_content = json.dumps(payload.model_dump(), indent=2)

    response = await ai_client.chat.completions.create(
        model="llama-3.3-70b-versatile",
        temperature=0.3,
        response_format={"type": "json_object"},
        messages=[
            {"role": "system", "content": SCRATCH_SYSTEM_PROMPT},
            {"role": "user", "content": f"Candidate input:\n\n{user_content}"},
        ],
    )

    data = json.loads(response.choices[0].message.content)
    return StructuredResume(**data)
