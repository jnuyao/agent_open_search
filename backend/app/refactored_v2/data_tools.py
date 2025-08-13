from langchain_community.document_loaders import WebBaseLoader
from langchain_core.tools import tool

@tool
def web_search_tool(url: str) -> str:
    """
    A tool that takes a URL and returns the content of the web page.
    It uses WebBaseLoader to fetch and parse the content.
    """
    try:
        # Using a permissive parser to handle potential HTML errors gracefully
        loader = WebBaseLoader(
            web_path=url,
            bs_kwargs=dict(
                parse_only=None,
            ),
        )
        documents = loader.load()
        # Return the content of the first document found
        return documents[0].page_content if documents else "No content found."
    except Exception as e:
        print(f"Error during web search for {url}: {e}")
        return f"Failed to load content from {url}."

# In a more advanced implementation, we would add more tools here,
# such as a tool for searching with Tavily or Google Search to find URLs,
# or tools for reading from a database or PDF files.