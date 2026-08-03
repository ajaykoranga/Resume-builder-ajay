from schemas.resume_structure import StructuredResume


def format_structured_resume(data: StructuredResume) -> str:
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
            if exp.location:
                header += f" ({exp.location})"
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

    if data.skill_groups:
        lines.append("SKILLS")
        for group in data.skill_groups:
            prefix = f"{group.category}"
            if group.proficiency:
                prefix += f" ({group.proficiency})"
            lines.append(f"{prefix}: " + ", ".join(group.items))
        lines.append("")

    if data.projects:
        lines.append("PROJECTS")
        for proj in data.projects:
            lines.append(proj.title)
            lines.append(proj.description)
            if proj.technologies:
                lines.append("Technologies: " + ", ".join(proj.technologies))
            lines.append("")

    if data.awards:
        lines.append("AWARDS")
        for award in data.awards:
            line = award.title
            if award.issuer:
                line += f", {award.issuer}"
            if award.date:
                line += f" ({award.date})"
            lines.append(line)
        lines.append("")

    if data.languages:
        lines.append("LANGUAGES")
        lines.append(", ".join(
            f"{l.language} ({l.proficiency})" if l.proficiency else l.language
            for l in data.languages
        ))
        lines.append("")

    return "\n".join(lines).strip()
