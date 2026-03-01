import csv
from string import digits

import ollama
import requests
from bs4 import BeautifulSoup
from ddgs import DDGS

from state import State
from tools import parse_job_fields, parse_match_level_reason


def query_builder(state: State):
    profile = state["profile"]
    response = ollama.generate(
        model="gemma3:4b",
        prompt=f"""
You are generating job search queries from a candidate profile.
Profile:
{profile}

Return ONLY a plain numbered list of 10 short job search queries.
No explanations. No markdown. No headers.
Queries must target these themes:
- remote Python jobs
- AI agent developer
- backend developer
- game developer (Unity/Unreal)
- full stack developer
- internships
- entry level roles
""".strip(),
    )
    return {"search_query": response["response"]}


def search_nodes(state: State):
    search_query = state["search_query"]
    results: list[dict[str, str]] = []

    for query in search_query.splitlines():
        clean_query = query.lstrip(digits + ". ").strip()
        if not clean_query:
            continue
        try:
            with DDGS() as ddgs:
                for item in ddgs.text(clean_query, max_results=5):
                    href = item.get("href", "")
                    if href.startswith("http"):
                        results.append(
                            {
                                "title": item.get("title", "").strip(),
                                "href": href,
                            }
                        )
        except Exception:
            continue

    return {"raw_results": results}


def filtered_node(state: State):
    raw_results = state["raw_results"]
    profile = state["profile"]
    results_text = "\n".join(
        f"{idx}. {item.get('title', '')} - {item.get('href', '')}"
        for idx, item in enumerate(raw_results, start=1)
    )

    response = ollama.generate(
        model="gemma3:4b",
        prompt=f"""
Given the candidate profile:
{profile}

From the search results below, pick 10-15 most relevant URLs.
Only select from job boards and company career pages.
Allowed domains: indeed.com, linkedin.com, glassdoor.com, wellfound.com, internshala.com, weworkremotely.com, remoteok.com, turing.com, cutshort.io, simplyhired.com, careers.* domains.
Strictly avoid: medium.com, coursera.org, udemy.com, w3schools.com, roadmap.sh, wikipedia.org, youtube.com, and any tutorial/blog/course/documentation sites.
Return ONLY a plain numbered list of URLs, nothing else.

Search results:
{results_text}
""".strip(),
    )

    urls: list[str] = []
    for line in response["response"].splitlines():
        clean_line = line.lstrip(digits + ". ").strip()
        if clean_line.startswith("http"):
            urls.append(clean_line)

    return {"selected_urls": urls}


def page_reader_node(state: State):
    selected_urls = state["selected_urls"]
    page_content: dict[str, str] = {}
    headers = {
        "User-Agent": (
            "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
            "AppleWebKit/537.36 (KHTML, like Gecko) "
            "Chrome/122.0.0.0 Safari/537.36"
        )
    }

    for url in selected_urls:
        try:
            response = requests.get(url, headers=headers, timeout=10)
            if response.status_code == 200:
                soup = BeautifulSoup(response.text, "html.parser")
                text = soup.get_text(separator=" ", strip=True)[:3000]
                if text:
                    page_content[url] = text
        except Exception:
            continue

    return {"page_content": page_content}


def extraction_node(state: State):
    page_content = state["page_content"]
    profile = state["profile"]
    extracted_jobs: list[str] = []

    for url, text in page_content.items():
        try:
            response = ollama.generate(
                model="gemma3:4b",
                prompt=f"""
Read this page content and extract all job listings you can find.
For each job return: Job Title, Company, Requirements, Apply Link.
If no job listings found, return NONE.

Candidate profile context:
{profile}

Page content:
{text}
""".strip(),
            )
            extracted = response["response"].strip()
            if extracted.upper() != "NONE":
                extracted_jobs.append(f"Source URL: {url}\n{extracted}")
        except Exception:
            continue

    return {"extracted_jobs": extracted_jobs}


def eligibility_node(state: State):
    extracted_jobs = state["extracted_jobs"]
    profile = state["profile"]
    final_jobs: list[str] = []

    for job in extracted_jobs:
        try:
            response = ollama.generate(
                model="gemma3:4b",
                prompt=f"""
Given this candidate profile: {profile}
And this job listing: {job}
Rate the match as one of: STRONG MATCH, PARTIAL MATCH, STRETCH
Give one sentence reason.
Return format: MATCH_LEVEL | reason
""".strip(),
            )
            final_jobs.append(response["response"].strip())
        except Exception:
            final_jobs.append("STRETCH | Could not evaluate this job due to LLM error.")

    return {"final_jobs": final_jobs}


def file_writer_node(state: State):
    extracted_jobs = state["extracted_jobs"]
    final_jobs = state["final_jobs"]
    rows: list[dict[str, str]] = []

    for index, job_text in enumerate(extracted_jobs):
        fields = parse_job_fields(job_text)
        match_info = parse_match_level_reason(
            final_jobs[index] if index < len(final_jobs) else ""
        )
        rows.append(
            {
                "Title": fields["Title"],
                "Company": fields["Company"],
                "Requirements": fields["Requirements"],
                "Apply Link": fields["Apply Link"],
                "Match Level": match_info["Match Level"],
                "Reason": match_info["Reason"],
            }
        )

    try:
        with open("jobs_output.csv", "w", newline="", encoding="utf-8") as csv_file:
            writer = csv.DictWriter(
                csv_file,
                fieldnames=[
                    "Title",
                    "Company",
                    "Requirements",
                    "Apply Link",
                    "Match Level",
                    "Reason",
                ],
            )
            writer.writeheader()
            writer.writerows(rows)
    except (OSError, PermissionError) as error:
        print(f"Failed to write jobs_output.csv: {error}")

    strong_count = sum(
        1 for row in rows if row["Match Level"].upper().startswith("STRONG MATCH")
    )
    partial_count = sum(
        1 for row in rows if row["Match Level"].upper().startswith("PARTIAL MATCH")
    )
    stretch_count = sum(
        1 for row in rows if row["Match Level"].upper().startswith("STRETCH")
    )

    print(
        "Total jobs found: "
        f"{len(rows)} | Strong matches: {strong_count} | "
        f"Partial: {partial_count} | Stretch: {stretch_count}"
    )
    return {}

