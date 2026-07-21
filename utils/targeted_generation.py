import json
import asyncio

TARGETING_SYSTEM_PROMPT = """You are an expert resume writer specializing in tailoring resumes for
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


async def generate_targeted_resume(ai_client, raw_text: str, target_role: str) -> dict:
    """
    Rewrites the full resume text with emphasis shifted toward a SINGLE target role,
    and returns a human-readable summary of what changed and why. Operates on
    raw full text (not $vectorSearch chunks) for the same reason /analyze-resume
    does: there's no natural query vector for "everything relevant to this role" -
    the LLM needs to see the whole document to judge overall fit and reordering.

    This function is intentionally unaware of multi-role generation - it does one
    role, one Groq call, full stop. generate_multi_role_resumes() below is what
    calls this multiple times. Keeping this function single-purpose means it stays
    simple to test and reason about on its own, and multi-role support is just
    orchestration on top, not a rewrite of the core logic.
    """
    response = await ai_client.chat.completions.create(
        model="llama-3.3-70b-versatile",
        temperature=0.3,
        response_format={"type": "json_object"},
        messages=[
            {"role": "system", "content": TARGETING_SYSTEM_PROMPT},
            {"role": "user", "content": f"Target role: {target_role}\n\nResume text:\n\n{raw_text}"},
        ],
    )

    data = json.loads(response.choices[0].message.content)

    return {
        "target_role": target_role,
        "tailored_resume": data.get("tailored_resume", raw_text),
        "emphasis_summary": data.get("emphasis_summary", []),
    }


async def generate_multi_role_resumes(ai_client, raw_text: str, target_roles: list[str]) -> list[dict]:
    """
    Runs generate_targeted_resume() once per role, CONCURRENTLY rather than in a
    sequential loop.

    Why this matters: each Groq call for a single role takes some amount of wall-clock
    time (network + model generation, roughly 1-3 seconds depending on resume length).
    If we awaited them one at a time in a for-loop, N roles would take roughly N times
    as long - 3 roles = 3x the wait for the user.

    Because the calls are fully independent (role B's request doesn't depend on role
    A's response in any way), asyncio.gather() lets Python send all N requests out
    at (essentially) the same time and wait for whichever finishes last - so 3 roles
    takes roughly the same wall-clock time as 1 role, not 3x. This is the core benefit
    of async I/O: while we're waiting on Groq's network response for role A, the event
    loop is free to also be waiting on role B and role C at the same time, since none
    of them require Python to be doing active work while waiting.

    Contrast this with the single BATCHED call used in enhancement.py (one prompt,
    all issues at once) - that was a genuinely different design choice for a genuinely
    different reason: enhancement issues are usually short line-level edits where
    consistency of tone across many small rewrites matters more than isolation, and
    batching also meant fewer/cheaper calls. Here we deliberately chose isolation
    (separate calls) for quality, and get the speed back via concurrency instead of
    batching.
    """
    tasks = [
        generate_targeted_resume(ai_client, raw_text, role)
        for role in target_roles
    ]
    return await asyncio.gather(*tasks)
