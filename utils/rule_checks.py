import re

# --- Reference data the rules check against ---

CORE_SECTIONS = ["experience", "education", "skills"]
OPTIONAL_SECTIONS = ["summary", "projects", "certifications"]

WEAK_PHRASES = [
    "responsible for", "duties included", "worked on", "helped with", "in charge of",
]

CLICHES = [
    "references available upon request", "team player", "hard worker", "detail-oriented",
]

EMAIL_RE = re.compile(r"[a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\.[a-zA-Z]{2,}")
PHONE_RE = re.compile(
    r"(\+?\d{1,3}[\s.-]?)?\(?\d{3}\)?[\s.-]?\d{3}[\s.-]?\d{4}")
YEAR_RE = re.compile(r"\b(19|20)\d{2}\b")


def _extract_snippet(raw_text: str, phrase: str) -> str | None:
    """
    Finds the line/sentence containing `phrase` (case-insensitive) and returns
    it from the ORIGINAL (correctly-cased) text, so downstream enhancement has
    a real, self-contained line to rewrite - not a window that crosses
    unrelated line breaks.
    """
    for line in raw_text.split("\n"):
        if phrase in line.lower():
            return line.strip()
    return None


def run_rule_checks(raw_text: str) -> dict:
    """
    Runs deterministic, zero-cost checks over the full raw resume text.
    Returns issues + scores for two categories: 'ats_fit' and 'formatting'.

    Deliberately conservative: only flags things that are objectively checkable
    (presence/absence of patterns), never judges writing quality — that's the
    LLM's job in llm_checks.py.
    """
    text_lower = raw_text.lower()
    word_count = len(raw_text.split())
    issues = []

    # --- Contact info (ATS-fit) ---
    has_email = bool(EMAIL_RE.search(raw_text))
    has_phone = bool(PHONE_RE.search(raw_text))

    if not has_email:
        issues.append({
            "category": "ats_fit", "severity": "high",
            "description": "No email address detected.",
            "suggestion": "Add a professional email address near the top of the resume.",
        })
    if not has_phone:
        issues.append({
            "category": "ats_fit", "severity": "medium",
            "description": "No phone number detected.",
            "suggestion": "Add a phone number so recruiters can reach you directly.",
        })

    # --- Section headers (formatting) ---
    missing_core = [s for s in CORE_SECTIONS if s not in text_lower]
    for section in missing_core:
        issues.append({
            "category": "formatting", "severity": "high",
            "description": f"No '{section.title()}' section header found.",
            "suggestion": f"Add a clearly labeled '{section.title()}' section so ATS parsers can categorize your content.",
        })

    # --- Dates (ATS-fit) ---
    has_dates = bool(YEAR_RE.search(raw_text))
    if not has_dates:
        issues.append({
            "category": "ats_fit", "severity": "medium",
            "description": "No years/dates detected for work history.",
            "suggestion": "Include start/end dates (e.g. 'Jan 2022 - Present') for each role.",
        })

    # --- Length (formatting) ---
    if word_count < 150:
        issues.append({
            "category": "formatting", "severity": "high",
            "description": f"Resume is very short ({word_count} words).",
            "suggestion": "Expand on your experience - aim for at least 300-600 words for a 1-page resume.",
        })
    elif word_count > 1200:
        issues.append({
            "category": "formatting", "severity": "medium",
            "description": f"Resume is quite long ({word_count} words).",
            "suggestion": "Consider trimming to fit 1-2 pages - recruiters spend seconds per resume.",
        })

    # --- Weak phrasing (formatting) ---
    found_weak_phrases = [p for p in WEAK_PHRASES if p in text_lower]
    for phrase in found_weak_phrases:
        issues.append({
            "category": "formatting", "severity": "low",
            "description": f"Found weak/passive phrase: '{phrase}'.",
            "suggestion": "Replace with a strong action verb (e.g. 'Led', 'Built', 'Reduced').",
            "original_text": phrase,
        })

    # --- Clichés (formatting) ---
    found_cliches = [c for c in CLICHES if c in text_lower]
    for cliche in found_cliches:
        issues.append({
            "category": "formatting", "severity": "low",
            "description": f"Found outdated/generic phrase: '{cliche}'.",
            "suggestion": "Remove it - it adds no information and wastes space.",
            "original_text": cliche,
        })

    # --- Category scores, derived from the same checks above ---
    ats_fit_score = 100
    if not has_email:
        ats_fit_score -= 30
    if not has_phone:
        ats_fit_score -= 15
    if not has_dates:
        ats_fit_score -= 20
    ats_fit_score = max(ats_fit_score, 0)

    formatting_score = 100
    formatting_score -= len(missing_core) * 20
    if word_count < 150 or word_count > 1200:
        formatting_score -= 15
    formatting_score -= min(len(found_weak_phrases) * 5, 20)
    formatting_score -= min(len(found_cliches) * 5, 10)
    formatting_score = max(formatting_score, 0)

    return {
        "issues": issues,
        "scores": {"ats_fit": ats_fit_score, "formatting": formatting_score},
        "word_count": word_count,
    }
