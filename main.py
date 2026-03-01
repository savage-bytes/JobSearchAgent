import json

from langgraph.graph import END, START, StateGraph

from nodes import (
    eligibility_node,
    extraction_node,
    file_writer_node,
    filtered_node,
    page_reader_node,
    query_builder,
    search_nodes,
)
from state import State


def load_profile(profile_path: str) -> str:
    try:
        with open(profile_path, "r", encoding="utf-8") as file:
            data = json.load(file)
            return json.dumps(data)
    except FileNotFoundError:
        print(f"Error: The file '{profile_path}' was not found.")
    except json.JSONDecodeError:
        print(f"Error: Failed to decode JSON from '{profile_path}'.")
    except OSError as error:
        print(f"Error reading '{profile_path}': {error}")
    return ""


def main():
    my_data = load_profile("resume.json")
    if not my_data:
        return

    builder = StateGraph(State)
    builder.add_node("query_builder", query_builder)
    builder.add_node("search_nodes", search_nodes)
    builder.add_node("filtered_node", filtered_node)
    builder.add_node("page_reader_node", page_reader_node)
    builder.add_node("extraction_node", extraction_node)
    builder.add_node("eligibility_node", eligibility_node)
    builder.add_node("file_writer_node", file_writer_node)

    builder.add_edge(START, "query_builder")
    builder.add_edge("query_builder", "search_nodes")
    builder.add_edge("search_nodes", "filtered_node")
    builder.add_edge("filtered_node", "page_reader_node")
    builder.add_edge("page_reader_node", "extraction_node")
    builder.add_edge("extraction_node", "eligibility_node")
    builder.add_edge("eligibility_node", "file_writer_node")
    builder.add_edge("file_writer_node", END)

    app = builder.compile()
    final_state = app.invoke(
        {
            "profile": my_data,
            "search_query": "",
            "raw_results": [],
            "selected_urls": [],
            "page_content": {},
            "extracted_jobs": [],
            "final_jobs": [],
        }
    )

    print("Graph run complete.")
    print(f"Search queries generated: {len(final_state.get('search_query', '').splitlines())}")
    print(f"Raw results collected: {len(final_state.get('raw_results', []))}")
    print(f"URLs selected: {len(final_state.get('selected_urls', []))}")
    print(f"Pages fetched: {len(final_state.get('page_content', {}))}")
    print(f"Extracted job blocks: {len(final_state.get('extracted_jobs', []))}")
    print(f"Eligibility ratings: {len(final_state.get('final_jobs', []))}")


if __name__ == "__main__":
    main()
