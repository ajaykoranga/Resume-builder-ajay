from schemas.resume_structure import StructuredResume


def format_structured_resume(data: StructuredResume) -> str:
    """
    Deterministically renders StructuredResume into a flat text block, used
    for chunking/embedding (RAG search only - /search, /ask-resume). This is
    intentionally NOT an LLM call: raw_text must be a pure function of
    structured_data so the two can never disagree about what the resume says.
    """
    lines: list[str] = []

    lines.append(data.contact.name)
    contact_line = " | ".join(
        p for p in [data.contact.email, data.contact.phone, data.contact.location] if p
    )
    if contact_line:
        lines.append(contact_line)
    links = " | ".join(
        p for p in [data.contact.linkedin, data.contact.portfolio] if p)
    if links:
        lines.append(links)
    lines.append("")

    if data.summary:
        lines.append("SUMMARY")
        lines.append(data.summary)
        lines.append("")

    if data.experience:
        lines.append("EXPERIENCE")
        for exp in data.experience:
            header = f"{exp.title}, {exp.company}"
            dates = " - ".join(d for d in [exp.start_date, exp.end_date] if d)
            if dates:
                header += f" ({dates})"
            lines.append(header)
            for bullet in exp.bullets:
                lines.append(f"- {bullet}")
            lines.append("")

    if data.education:
        lines.append("EDUCATION")
        for edu in data.education:
            header = edu.degree
            if edu.field_of_study:
                header += f" in {edu.field_of_study}"
            header += f", {edu.institution}"
            dates = " - ".join(d for d in [edu.start_date, edu.end_date] if d)
            if dates:
                header += f" ({dates})"
            lines.append(header)
            if edu.gpa:
                lines.append(f"GPA: {edu.gpa}")
            lines.append("")

    if data.skills:
        lines.append("SKILLS")
        lines.append(", ".join(data.skills))
        lines.append("")

    if data.projects:
        lines.append("PROJECTS")
        for proj in data.projects:
            lines.append(proj.title)
            lines.append(proj.description)
            if proj.technologies:
                lines.append("Technologies: " + ", ".join(proj.technologies))
            lines.append("")

    return "\n".join(lines).strip()
