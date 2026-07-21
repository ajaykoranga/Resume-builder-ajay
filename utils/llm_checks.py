import json

ANALYSIS_SYSTEM_PROMPT = """You are an expert resume reviewer. Analyze the resume text for two things only:

1. CLARITY - Is the writing concise, easy to read, and free of vague language?
2. IMPACT - Are achievements quantified (numbers, %, $, scale)? Are bullets outcome-focused
   rather than just describing tasks performed?

Do NOT comment on contact info, section headers, dates, or resume length - those are
handled elsewhere. Do NOT invent facts, metrics, or experience that isn't in the text.

For every issue, you MUST include the exact original line/bullet from the resume
text that the issue refers to, copied verbatim, in "original_text". This is required
so the specific line can be rewritten later - do not paraphrase or summarize it.

Return ONLY a JSON object with this exact shape, no markdown, no prose:
{
  "clarity_score": <int 0-100>,
  "impact_score": <int 0-100>,
  "issues": [
    {
      "category": "clarity" | "impact",
      "severity": "high" | "medium" | "low",
      "description": "...",
      "suggestion": "...",
      "original_text": "<verbatim line from the resume this issue refers to>"
    }
  ]
}
"""


async def run_llm_checks(ai_client, raw_text: str) -> dict:
    """
    Sends the full raw resume text to Groq once and asks it to judge clarity
    and impact only - the two categories that need human-like judgment rather
    than pattern matching. Rule-based checks (rule_checks.py) cover everything
    that can be verified deterministically, so this prompt stays narrow and
    cheap rather than asking the model to "find everything wrong."
    """
    response = await ai_client.chat.completions.create(
        model="llama-3.3-70b-versatile",
        temperature=0.2,
        response_format={"type": "json_object"},
        messages=[
            {"role": "system", "content": ANALYSIS_SYSTEM_PROMPT},
            {"role": "user", "content": f"Resume text:\n\n{raw_text}"},
        ],
    )

    data = json.loads(response.choices[0].message.content)

    # Defensive defaults in case the model omits a key
    return {
        "clarity_score": int(data.get("clarity_score", 50)),
        "impact_score": int(data.get("impact_score", 50)),
        "issues": data.get("issues", []),
    }
