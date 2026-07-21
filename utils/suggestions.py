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


async def suggest_additions(ai_client, raw_text: str) -> dict:
    """
    Suggests skills/projects the candidate does NOT currently have, inferred from
    their existing resume (field, seniority, tech stack) - general "strengthen this
    resume" suggestions, not tied to any specific target role.

    This is fundamentally different from enhancement.py and targeted_generation.py:
    those two only ever rephrase/reorder things already true about the candidate.
    This is the first endpoint asking the LLM to propose things that AREN'T true yet -
    which is exactly why the prompt spends most of its length on framing rules rather
    than task instructions. A badly-worded suggestion here could read as (or get
    copy-pasted as) a false claim of experience, which is a real risk this prompt is
    written specifically to avoid.
    """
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
