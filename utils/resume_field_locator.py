import re
from schemas.resume_structure import StructuredResume


def locate_field_path(structured: StructuredResume, snippet: str) -> str | None:
    """
    Given a verbatim text snippet (from an Issue's original_text), finds
    where it lives in structured_data by substring search. Returns a path
    string like 'experience[1].bullets[2]' or 'summary', or None if no
    match is found (e.g. the issue came from a whole-document rule check
    like "missing email" that isn't tied to one field).
    """
    snippet = snippet.strip()
    if not snippet:
        return None

    if structured.summary and snippet in structured.summary:
        return "summary"

    for i, exp in enumerate(structured.experience):
        for j, bullet in enumerate(exp.bullets):
            if snippet in bullet:
                return f"experience[{i}].bullets[{j}]"

    for i, proj in enumerate(structured.projects):
        if snippet in proj.description:
            return f"projects[{i}].description"

    return None


def apply_field_update(structured: StructuredResume, field_path: str, new_text: str) -> StructuredResume:
    """
    Writes new_text into structured at the given field_path (inverse of
    locate_field_path). Mutates and returns the same object.
    """
    if field_path == "summary":
        structured.summary = new_text
        return structured

    match = re.match(
        r"^(experience|projects)\[(\d+)\]\.(\w+)(?:\[(\d+)\])?$", field_path)
    if not match:
        raise ValueError(f"Unsupported field_path: {field_path}")

    section, idx, attr, sub_idx = match.groups()
    idx = int(idx)

    if section == "experience" and attr == "bullets" and sub_idx is not None:
        structured.experience[idx].bullets[int(sub_idx)] = new_text
    elif section == "projects" and attr == "description":
        structured.projects[idx].description = new_text
    else:
        raise ValueError(f"Unsupported field_path: {field_path}")

    return structured
