import json
import asyncio
from schemas.resume_structure import StructuredResume
from utils.resume_formatter import format_structured_resume

TARGETING_SYSTEM_PROMPT_TEXT = """You are an expert resume writer specializing in tailoring resumes for
specific target roles. You will be given a candidate's full resume text and a target role.

Your job:
1. Produce a REWRITTEN version of the resume that emphasizes the experience, skills, and
   achievements most relevant to the target role. You may reorder bullets/sections, reword
   for emphasis, and trim clearly irrelevant content.
2. Produce a short list explaining what you emphasized, de-emphasized, or reordered and why,
   so the candidate understands the changes you made and can sanity-check them.

Hard rules - do not break these:
- NEVER invent new employers, job titles, dates, tools, technologies, metrics, or
  achievements that are not already present or clearly implied in the original resume.
- Every fact in the tailored resume must be traceable back to something already in the
  original text. Emphasis and wording can change; the underlying facts cannot.
- If the resume genuinely has little or nothing relevant to the target role, say so
  honestly in the emphasis_summary rather than fabricating relevant-sounding content.

Return ONLY a JSON object of this exact shape, no markdown, no prose:
{
  "tailored_resume": "<the full rewritten resume text>",
  "emphasis_summary": [
    {
      "item": "<short reference to what changed, e.g. 'Beta Inc bullet on dashboard work'>",
      "action": "emphasized" | "de-emphasized" | "reordered" | "reworded",
      "reason": "..."
    }
  ]
}
"""

TARGETING_SYSTEM_PROMPT_STRUCTURED = """You are an expert resume writer specializing in tailoring resumes for
specific target roles. You will be given a candidate's resume as STRUCTURED JSON data
and a target role.

Your job:
1. Return a REWRITTEN version of the SAME structured shape, reordered/reworded/
   emphasized toward the target role. You may reorder experience/project entries and
   bullets, reword for emphasis, reorder skill_groups to put role-relevant categories
   first, and trim clearly irrelevant bullets - but the JSON shape must stay identical.
2. Return a short list explaining what changed and why.

Hard rules - do not break these:
- NEVER invent new employers, titles, dates, tools, metrics, achievements, awards,
  or languages not already present or clearly implied in the input JSON.
- Do NOT add or remove education, awards, or language entries - these are fixed
  facts about the candidate, not things to tailor. You MAY reorder skill_groups
  (put more relevant categories first) but do not invent new skills, drop existing
  skills, or remove entire categories.
- Every skill_group in your output MUST have all three keys: "category" (string),
  "proficiency" (string or null), and "items" (array of strings) - copy these
  directly from the input's skill_groups, just reordered/regrouped, never blank.
- Every fact in the output must be traceable back to the input. Emphasis and
  wording can change; the underlying facts cannot.
- If the resume genuinely has little relevant to the target role, say so honestly
  in emphasis_summary rather than fabricating relevant-sounding content.

Return ONLY a JSON object matching this EXACT shape - every field name below must
match exactly, do not rename or omit any of them:
{
  "structured_data": {
    "contact": {"name": "...", "email": "...", "phone": "...", "location": "...", "linkedin": "...", "portfolio": "..."},
    "target_role": "...",
    "summary": "...",
    "education": [{"institution": "...", "degree": "...", "field_of_study": "...", "start_date": "...", "end_date": "...", "gpa": "..."}],
    "experience": [{"company": "...", "title": "...", "location": "...", "start_date": "...", "end_date": "...", "bullets": ["..."]}],
    "skill_groups": [{"category": "...", "proficiency": "...", "items": ["...", "..."]}],
    "projects": [{"title": "...", "description": "...", "date_range": "...", "technologies": ["..."]}],
    "awards": [{"title": "...", "issuer": "...", "date": "..."}],
    "languages": [{"language": "...", "proficiency": "..."}]
  },
  "emphasis_summary": [
    {"item": "...", "action": "emphasized" | "de-emphasized" | "reordered" | "reworded", "reason": "..."}
  ]
}
"""


async def generate_targeted_resume_structured(ai_client, structured: StructuredResume, target_role: str) -> dict:
    """
    Structured-input/output version: takes the candidate's StructuredResume,
    returns a NEW StructuredResume re-emphasized for target_role, plus a
    change summary. Preferred path whenever the source resume has structured
    data - keeps the tailored version's data queryable/editable/previewable
    exactly like the original, instead of degrading to a flat text blob.
    """
    user_content = json.dumps(structured.model_dump(), indent=2)

    response = await ai_client.chat.completions.create(
        model="llama-3.3-70b-versatile",
        temperature=0.3,
        response_format={"type": "json_object"},
        messages=[
            {"role": "system", "content": TARGETING_SYSTEM_PROMPT_STRUCTURED},
            {"role": "user", "content": f"Target role: {target_role}\n\nResume data:\n\n{user_content}"},
        ],
    )

    data = json.loads(response.choices[0].message.content)
    new_structured = StructuredResume(**data["structured_data"])

    return {
        "target_role": target_role,
        "structured_data": new_structured,
        # deterministic, not LLM-written
        "tailored_resume": format_structured_resume(new_structured),
        "emphasis_summary": data.get("emphasis_summary", []),
    }


async def generate_targeted_resume_from_text(ai_client, raw_text: str, target_role: str) -> dict:
    """
    LEGACY fallback: used for resumes with no structured_data (e.g. extraction
    failed on upload, or a pre-Phase-2 document). Produces structured_data: None
    in its result, so the frontend knows to fall back to a text-only display.
    """
    response = await ai_client.chat.completions.create(
        model="llama-3.3-70b-versatile",
        temperature=0.3,
        response_format={"type": "json_object"},
        messages=[
            {"role": "system", "content": TARGETING_SYSTEM_PROMPT_TEXT},
            {"role": "user", "content": f"Target role: {target_role}\n\nResume text:\n\n{raw_text}"},
        ],
    )

    data = json.loads(response.choices[0].message.content)
    return {
        "target_role": target_role,
        "structured_data": None,
        "tailored_resume": data.get("tailored_resume", raw_text),
        "emphasis_summary": data.get("emphasis_summary", []),
    }


async def generate_multi_role_resumes(ai_client, resume_doc: dict, target_roles: list[str]) -> list[dict]:
    """
    Runs one generation per role CONCURRENTLY (asyncio.gather) - N roles takes
    roughly the same wall-clock time as 1, since the calls are fully
    independent. Picks the structured or legacy path ONCE based on whether
    resume_doc has structured_data, then applies that same path to every role.
    """
    structured_raw = resume_doc.get("structured_data")

    if structured_raw:
        structured = StructuredResume(**structured_raw)
        tasks = [
            generate_targeted_resume_structured(ai_client, structured, role)
            for role in target_roles
        ]
    else:
        tasks = [
            generate_targeted_resume_from_text(
                ai_client, resume_doc["raw_text"], role)
            for role in target_roles
        ]

    return await asyncio.gather(*tasks)
