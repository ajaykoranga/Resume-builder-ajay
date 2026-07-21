import json

ENHANCEMENT_SYSTEM_PROMPT = """You are an expert resume writer. You will be given a numbered
list of resume lines that were flagged as weak, each with the specific problem and a
suggested fix direction.

For each item, rewrite ONLY that line to address the stated problem. Hard rules:
- Do NOT invent metrics, numbers, tools, titles, or achievements that are not already
  present or clearly implied in the original text.
- Preserve every fact already present (job title, company, technology, timeframe, scope).
- Prefer strong, specific action verbs over generic ones.
- If the original text already contains a number or outcome, keep it front and center
  in the rewrite rather than burying it.
- If the original text has NO quantifiable outcome, do not fabricate one - only
  strengthen the verb, remove passive/weak phrasing, and tighten the wording.
- Keep each rewrite to roughly the same length as the original (one line/bullet, not a paragraph).

Return ONLY a JSON object of this exact shape, no markdown, no prose:
{
  "enhanced": [
    {"index": <int, matches the input item number>, "enhanced_text": "..."}
  ]
}
"""


async def run_enhancement(ai_client, issues: list) -> list[str]:
    """
    Takes a list of EnhanceIssueInput (each with description, suggestion,
    original_text) and returns a list of rewritten strings, in the same
    order as the input. Batched into a single Groq call for cost/consistency
    rather than one call per issue.
    """
    if not issues:
        return []

    items_block = "\n\n".join(
        f'{i}. Original: "{issue.original_text}"\n'
        f'   Problem: {issue.description}\n'
        f'   Suggested direction: {issue.suggestion}'
        for i, issue in enumerate(issues)
    )

    response = await ai_client.chat.completions.create(
        model="llama-3.3-70b-versatile",
        temperature=0.3,
        response_format={"type": "json_object"},
        messages=[
            {"role": "system", "content": ENHANCEMENT_SYSTEM_PROMPT},
            {"role": "user", "content": items_block},
        ],
    )

    data = json.loads(response.choices[0].message.content)
    enhanced_map = {
        item["index"]: item["enhanced_text"]
        for item in data.get("enhanced", [])
        if "index" in item and "enhanced_text" in item
    }

    # Preserve original input order; if the model skipped an index for any
    # reason, fall back to the original text rather than dropping the item.
    return [
        enhanced_map.get(i, issues[i].original_text)
        for i in range(len(issues))
    ]
