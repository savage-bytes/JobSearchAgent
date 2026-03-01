import re


def parse_job_fields(job_text: str) -> dict[str, str]:
    result = {
        "Title": "N/A",
        "Company": "N/A",
        "Requirements": "N/A",
        "Apply Link": "N/A",
    }

    lines = [line.strip(" -*\t") for line in job_text.splitlines() if line.strip()]
    requirements_parts: list[str] = []
    reading_requirements = False

    for line in lines:
        lower_line = line.lower()

        if ":" in line:
            key, value = line.split(":", 1)
            key = key.strip().lower()
            value = value.strip()

            if key in {"job title", "title"}:
                result["Title"] = value or result["Title"]
                reading_requirements = False
                continue
            if key == "company":
                result["Company"] = value or result["Company"]
                reading_requirements = False
                continue
            if key == "requirements":
                reading_requirements = True
                if value:
                    requirements_parts.append(value)
                continue
            if key in {"apply link", "apply url"}:
                result["Apply Link"] = value or result["Apply Link"]
                reading_requirements = False
                continue

        if reading_requirements and not lower_line.startswith(("apply link", "apply url")):
            requirements_parts.append(line)

    if requirements_parts:
        result["Requirements"] = " ".join(requirements_parts).strip()

    if result["Apply Link"] == "N/A":
        url_match = re.search(r"https?://\S+", job_text)
        if url_match:
            result["Apply Link"] = url_match.group(0).rstrip(".,)")

    return result


def parse_match_level_reason(match_text: str) -> dict[str, str]:
    default_reason = "No reason provided."
    text = (match_text or "").strip()

    if not text:
        return {"Match Level": "STRETCH", "Reason": default_reason}

    if "|" in text:
        level, reason = text.split("|", 1)
        return {
            "Match Level": level.strip() or "STRETCH",
            "Reason": reason.strip() or default_reason,
        }

    upper_text = text.upper()
    if "STRONG MATCH" in upper_text:
        return {"Match Level": "STRONG MATCH", "Reason": text}
    if "PARTIAL MATCH" in upper_text:
        return {"Match Level": "PARTIAL MATCH", "Reason": text}

    return {"Match Level": "STRETCH", "Reason": text}
