PROJECT STRUCTURE:
- main.py — entry point, loads profile, builds and runs the graph
- state.py — LangGraph State definition
- nodes.py — all node functions
- resume.json — user profile (already exists)
- tools.py — optional, helper functions

TECH STACK:
- Ollama local LLM using model "gemma3:4b" for all LLM calls via ollama.generate()
- LangGraph with StateGraph for agent orchestration
- ddgs (not duckduckgo_search) for web search
- requests + BeautifulSoup4 for page fetching
- json for profile loading
- csv for output

STATE DEFINITION (state.py):
TypedDict with these exact fields:
- profile: str
- search_query: str
- raw_results: list[dict[str, str]]
- selected_urls: list[str]
- page_content: dict[str, str]
- extracted_jobs: list[str]
- final_jobs: list[str]
