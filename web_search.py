from duckduckgo_search import DDGS


def search_web(query):

    try:

        with DDGS() as ddgs:

            results = list(
                ddgs.text(
                    query,
                    max_results=5
                )
            )

        if not results:
            return "No search results found."

        context = ""

        for result in results:

            context += (
                f"Title: {result['title']}\n"
                f"Body: {result['body']}\n\n"
            )

        return context

    except Exception as e:

        return f"Error performing web search: {str(e)}"
def build_web_query(prompt):

    context = search_web(prompt)

    return f"""
Web Context:

{context}

Question:

{prompt}

Answer using the web information.
"""