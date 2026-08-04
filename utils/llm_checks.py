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

You MUST respond with ONLY a single valid JSON object - no prose before or after it,
no markdown code fences, no explanations. Your entire response must be parseable by
json.loads(). If you are unsure, still return valid JSON with your best-effort scores.

Return ONLY a JSON object with this exact shape:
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


async def run_llm_checks(ai_client, raw_text: str, max_retries: int = 2) -> dict:
    """
    Sends the full raw resume text to Groq once and asks it to judge clarity
    and impact only. Retries on malformed JSON output (a known intermittent
    failure mode of Groq's JSON mode on longer inputs) before falling back
    to safe defaults rather than 500ing the whole /analyze-resume endpoint.
    """
    last_error = None

    for attempt in range(max_retries + 1):
        try:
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
            return {
                "clarity_score": int(data.get("clarity_score", 50)),
                "impact_score": int(data.get("impact_score", 50)),
                "issues": data.get("issues", []),
            }
        except Exception as e:
            last_error = e
            print(f"[WARN] run_llm_checks attempt {attempt + 1} failed: {e}")
            continue

    # All retries exhausted - fail soft instead of 500ing /analyze-resume.
    # Rule-based checks still ran fine, so the user still gets a partial result.
    print(
        f"[ERROR] run_llm_checks giving up after {max_retries + 1} attempts: {last_error}")
    return {
        "clarity_score": 50,
        "impact_score": 50,
        "issues": [],
    }
