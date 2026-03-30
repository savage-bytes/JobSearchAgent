# Job Research Agent — Full Documentation

**Stack:** Ollama · LangGraph · Python · DuckDuckGo · Remotive API · Arbeitnow API  
**Model:** gemma3:4b (local, via Ollama)  
**Output:** jobs_output.csv (overwritten daily)

---

## What This Agent Does

A fully local, fully free AI agent that automatically searches the web and job APIs for remote programming jobs and internships, filters them against your profile, rates your eligibility, and saves everything to a CSV file — with zero human input after setup.

---

## Project Structure

```
Research Agent/
    main.py          → entry point, builds and runs the graph
    state.py         → LangGraph State definition
    nodes.py         → all 7 node functions
    resume.json      → your profile (skills, experience, roles)
    jobs_output.csv  → generated output, overwritten each run
```

---

## How To Run

```bash
# Activate virtual environment
.venv\Scripts\activate

# Run the agent
python main.py
```

---

## Architecture Overview

The agent is built as a LangGraph directed graph. Data flows through nodes in a fixed sequence. Each node reads from a shared State object, does its job, and writes results back into State.

```
START
  ↓
[query_builder]     → reads profile, generates search queries via LLM
  ↓
[search_nodes]      → runs each query through DuckDuckGo, collects URLs
  ↓
[filtered_node]     → LLM picks 10-15 best job board URLs from results
  ↓
[page_reader_node]  → fetches and reads content from selected URLs
  ↓
[extraction_node]   → LLM extracts job details from page content
  ↓
[api_fetcher_node]  → pulls clean jobs from Remotive + Arbeitnow APIs
  ↓
[eligibility_node]  → LLM rates each job: STRONG / PARTIAL / STRETCH
  ↓
[file_writer_node]  → saves everything to jobs_output.csv
  ↓
END
```

---

## State Definition (state.py)

The State is a TypedDict that travels through every node. Think of it as a shared notebook — each node reads what it needs and writes its output back in.

| Field | Type | Filled By | Used By |
|---|---|---|---|
| profile | str | main.py (on invoke) | query_builder, filtered_node, eligibility_node |
| search_query | str | query_builder | search_nodes |
| raw_results | list[dict] | search_nodes | filtered_node |
| selected_urls | list[str] | filtered_node | page_reader_node |
| page_content | dict[str, str] | page_reader_node | extraction_node |
| extracted_jobs | list[str] | extraction_node | eligibility_node |
| api_jobs | list[dict] | api_fetcher_node | eligibility_node |
| final_jobs | list[str] | eligibility_node | file_writer_node |

---

## Node Reference (nodes.py)

### 1. query_builder
**Reads:** profile  
**Writes:** search_query  
**What it does:** Sends your profile to the LLM and asks it to generate 10-15 short, focused job search queries. Includes both general queries and site-specific ones targeting scraping-friendly job boards.

**Example output:**
```
1. python developer remote site:wellfound.com
2. AI developer internship site:internshala.com
3. backend developer remote site:weworkremotely.com
4. game developer unity remote site:remoteok.com
```

---

### 2. search_nodes
**Reads:** search_query  
**Writes:** raw_results  
**What it does:** Splits the LLM's query list by newline, strips the numbering, and runs each query through DuckDuckGo (max 10 results per query). Filters to only keep valid http URLs. Returns a list of title + href dictionaries.

---

### 3. filtered_node
**Reads:** raw_results, profile  
**Writes:** selected_urls  
**What it does:** Formats all raw results into readable text and asks the LLM to pick the 10-15 most relevant job board URLs for your profile.

**Allowed domains (LLM instructed to prefer):**
wellfound.com, remoteok.com, weworkremotely.com, internshala.com, turing.com, cutshort.io, himalayas.app, workatastartup.com, jobgether.com, dailyremote.com, careers.* pages

**Blocked domains (LLM instructed to skip):**
linkedin.com, indeed.com, glassdoor.com, medium.com, coursera.org, udemy.com, w3schools.com, roadmap.sh, wikipedia.org, youtube.com, any tutorial or blog site

---

### 4. page_reader_node
**Reads:** selected_urls  
**Writes:** page_content  
**What it does:** Visits each selected URL, fetches the HTML with a fake browser User-Agent header, parses with BeautifulSoup to extract clean text, truncates to 3000 characters, and stores it in a dictionary (URL → text).

**Hard blocked domains (code-level, never fetched):**
linkedin.com, indeed.com, glassdoor.com, google.com, facebook.com, twitter.com, reddit.com, wikipedia.org, youtube.com, medium.com, coursera.org, udemy.com

Every URL fetch is wrapped in try/except with a 10 second timeout. Failed URLs are silently skipped.

---

### 5. extraction_node
**Reads:** page_content  
**Writes:** extracted_jobs  
**What it does:** For each page, sends the text to the LLM and asks it to extract job details. Returns NONE if the page has no clear job listings or no direct apply link.

**Extracted fields:** Job Title, Company, Requirements, Apply Link

**Strict rules enforced in prompt:**
- Never fabricate or guess URLs
- If no direct apply link is visible, write NOT FOUND
- If the page is a search listing rather than an individual job, return NONE

---

### 6. api_fetcher_node
**Reads:** search_query (for context)  
**Writes:** api_jobs  
**What it does:** Calls two free, no-auth APIs and combines their results into a clean structured list. This runs alongside the web scraping pipeline and provides reliable, clean job data that doesn't depend on scraping.

**Remotive API:**
- Endpoint: https://remotive.com/api/remote-jobs
- 4 calls with: python developer, AI developer, backend developer, game developer
- 20 results per call

**Arbeitnow API:**
- Endpoint: https://www.arbeitnow.com/api/job-board-api
- Single call, filters for remote=true

Both APIs are completely free and require no signup or API key.

---

### 7. eligibility_node
**Reads:** extracted_jobs, api_jobs, profile  
**Writes:** final_jobs  
**What it does:** For every job (both scraped and API), sends the job details and your profile to the LLM and asks it to rate the match.

**Match levels:**
- STRONG MATCH — your skills directly match the requirements
- PARTIAL MATCH — you match some requirements, missing others
- STRETCH — you don't quite meet requirements but could apply anyway

Output format from LLM: `MATCH_LEVEL | one sentence reason`

---

### 8. file_writer_node
**Reads:** final_jobs  
**Writes:** jobs_output.csv  
**What it does:** Parses all final jobs and writes them to CSV. Also prints a summary to the terminal.

**CSV columns:** Title, Company, Requirements, Apply Link, Match Level, Reason, Source

**Source column values:** API (clean data from Remotive/Arbeitnow) or WEB (scraped)

**Terminal summary example:**
```
=== JOB RESEARCH COMPLETE ===
API jobs found: 43
Web scraped jobs found: 12
Total: 55
Strong matches: 8 | Partial: 31 | Stretch: 16
Results saved to jobs_output.csv
```

---

## Your Profile (resume.json)

Edit this file to update what the agent knows about you. The agent reads this once at startup and carries it through the entire pipeline.

```json
{
    "Skills": ["Python", "JavaScript", "TypeScript", "React", "Node.js", 
               "Django", "Unity", "Unreal Engine", "C#", "C++", 
               "Machine Learning", "HTML/CSS", "SQL", "Git", "Blender"],
    "experience": [
        {
            "company": "Codinwalk",
            "position": "Software Engineer and AI Agent Developer",
            "duration": "September 2025 - Present",
            "responsibilities": [
                "Developed and maintained AI applications using Python and TypeScript",
                "Collaborated with cross-functional teams",
                "Optimized application performance and fixed bugs"
            ]
        }
    ],
    "roles_I_want": [
        "Software Engineer",
        "AI Developer",
        "Full Stack Developer",
        "Game Developer"
    ]
}
```

---

## Changing Search Focus

To search for different roles or topics, update the query_builder prompt in nodes.py. Find this section and edit the role list:

```python
# In query_builder prompt, update this part:
"Target roles: Python developer, AI agent developer, backend developer, 
game developer Unity/Unreal, full stack developer, internships, entry level, remote"
```

No other changes needed — the rest of the agent adapts automatically.

---

## Scheduling (Windows Task Scheduler)

To run the agent automatically every day:

### Step 1 — Create run_agent.bat in your project folder
The bat file should navigate to your project folder, activate the virtual environment, and run main.py.

```bat
@echo off
cd C:\Stuff\Python\Research Agent
call .venv\Scripts\activate
python main.py
```

### Step 2 — Open Task Scheduler
Search "Task Scheduler" in Windows start menu.

### Step 3 — Create Basic Task
- Name: Job Research Agent
- Trigger: Daily, set your preferred time (morning recommended)
- Action: Start a program → point to your .bat file

### Step 4 — Test It
Right click the task → Run — confirm it fires without waiting for the scheduled time.

---

## Dependencies

Install all with pip inside your virtual environment:

```bash
pip install langgraph langchain-core ollama ddgs requests beautifulsoup4
```

Ollama must be running separately. Start it with:
```bash
ollama serve
```

Pull the model once:
```bash
ollama pull gemma3:4b
```

---

## Known Limitations

**LinkedIn and Indeed** block all scraping. The agent skips these domains entirely at the code level. API results from Remotive and Arbeitnow compensate for this.

**Apply links from scraped pages** are sometimes missing or incorrect if the page structure is complex. API jobs always have reliable apply links.

**Small model context window** — gemma3:4b can only read ~3000 characters of page content at a time. Full job descriptions may be truncated. This is handled by the truncation step in page_reader_node.

**Job board freshness** — DuckDuckGo results and API data may include listings that are a few days old. The agent has no way to filter by exact post date.

---

## Troubleshooting

**Agent crashes on search** — check that ddgs is installed (not duckduckgo_search which is deprecated). Run `pip install ddgs`.

**LLM not responding** — confirm Ollama is running with `ollama list`. Make sure gemma3:4b appears in the list.

**Empty CSV** — usually means all scraped pages were blocked and API calls failed. Check your internet connection and try running again.

**Wrong model name error** — run `ollama list` and copy the exact model name string into your nodes.py ollama.generate calls.

---

## Built With

- [LangGraph](https://langchain-ai.github.io/langgraph/) — agent orchestration
- [Ollama](https://ollama.com) — local LLM runtime
- [ddgs](https://pypi.org/project/ddgs/) — DuckDuckGo search
- [Remotive API](https://remotive.com/api/remote-jobs) — free remote jobs API
- [Arbeitnow API](https://www.arbeitnow.com/api/job-board-api) — free job board API
- [BeautifulSoup4](https://pypi.org/project/beautifulsoup4/) — HTML parsing
- [requests](https://pypi.org/project/requests/) — HTTP fetching
