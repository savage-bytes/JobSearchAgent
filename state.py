from typing_extensions import TypedDict

class State(TypedDict):
    profile: str
    search_query: str
    raw_results: list[dict[str, str]]
    selected_urls: list[str]
    page_content: dict[str, str]
    extracted_jobs: list[str]
    final_jobs: list[str]