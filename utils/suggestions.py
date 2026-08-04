import json

SUGGESTIONS_SYSTEM_PROMPT = """You are a career coach helping a candidate identify GAPS in
their resume - skills they do NOT yet have, and project ideas that would strengthen their
profile if built. Infer the candidate's field and seniority from their existing resume text,
then suggest adjacent, natural next skills/projects for someone at that level in that field.

CRITICAL FRAMING RULE - this is the most important instruction in this prompt:
Every suggestion is something the candidate DOES NOT CURRENTLY HAVE. You are recommending
what to learn or build next, NOT describing their current abilities. Never phrase a
suggestion in a way that could be copy-pasted directly into a resume as a claim of existing
experience (e.g. never write a skill/project the way it would appear if already completed).
Each "reason" must make clear this is a gap or opportunity, not an existing strength.

Other rules:
- Suggest specific, learnable technical skills (e.g. "Kubernetes", "Terraform"), not vague
  filler like "communication skills" or "problem solving."
- Project ideas must be concrete enough to actually start building (a one-sentence idea),
  not abstract categories.
- Do not suggest something the resume already shows evidence of - these must be genuine
  gaps, not restatements of existing strengths.
- 3-5 skill suggestions and 2-3 project suggestions is a good target range.

You MUST respond with ONLY a single valid JSON object - no prose before or after it,
no markdown code fences, no explanations. Your entire response must be parseable by
json.loads().

Return ONLY a JSON object of this exact shape, no markdown, no prose:
{
  "suggested_skills": [
    {"skill": "...", "reason": "Why learning this would strengthen your profile (phrase as a gap/opportunity, not a current skill)"}
  ],
  "suggested_projects": [
    {"title": "...", "description": "A concrete, buildable project idea", "reason": "What building this would demonstrate to a recruiter"}
  ]
}
"""


async def suggest_additions(ai_client, raw_text: str, max_retries: int = 2) -> dict:
    """
    Suggests skills/projects the candidate does NOT currently have, inferred from
    their existing resume (field, seniority, tech stack) - general "strengthen this
    resume" suggestions, not tied to any specific target role.

    Retries on malformed JSON output (Groq's JSON mode is intermittently flaky on
    longer inputs) before falling back to empty suggestions rather than 500ing
    the whole /suggest-additions endpoint.
    """
    last_error = None

    for attempt in range(max_retries + 1):
        try:
            response = await ai_client.chat.completions.create(
                model="llama-3.3-70b-versatile",
                temperature=0.4,
                response_format={"type": "json_object"},
                messages=[
                    {"role": "system", "content": SUGGESTIONS_SYSTEM_PROMPT},
                    {"role": "user", "content": f"Resume text:\n\n{raw_text}"},
                ],
            )
            data = json.loads(response.choices[0].message.content)
            return {
                "suggested_skills": data.get("suggested_skills", []),
                "suggested_projects": data.get("suggested_projects", []),
            }
        except Exception as e:
            last_error = e
            print(
                f"[WARN] suggest_additions attempt {attempt + 1} failed: {e}")
            continue

    # All retries exhausted - fail soft instead of 500ing /suggest-additions.
    print(
        f"[ERROR] suggest_additions giving up after {max_retries + 1} attempts: {last_error}")
    return {
        "suggested_skills": [],
        "suggested_projects": [],
    }
