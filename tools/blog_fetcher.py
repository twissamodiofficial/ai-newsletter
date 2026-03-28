"""
Blog Fetcher Tool
Suggests relevant blog posts and articles for a given headline.
"""

from config import (
    get_llm_client,
    BLOG_FETCHER_MAX_RESULTS,
    LLM_MODEL,
)


async def blog_fetcher(headline: str, max_results: int = None) -> list[dict]:
    """
    Suggests blog posts and articles about the given headline.

    Uses LLM knowledge to suggest relevant technical blog posts and articles.

    Args:
        headline: News headline to search for
        max_results: Maximum number of results to return (default from config)

    Returns:
        List of blog posts with structure:
        [
            {
                "title": str,
                "url": str,
                "snippet": str,
                "source": str
            },
            ...
        ]
    """
    if max_results is None:
        max_results = BLOG_FETCHER_MAX_RESULTS

    print(f"🔍 Blog Fetcher: Searching for blogs about '{headline[:50]}...'")

    client = get_llm_client()

    prompt = f"""For this AI news headline: "{headline}"

Suggest {max_results} relevant blog posts, articles, or resources that would help readers understand this topic better.

Focus on:
- Official blog posts from companies mentioned
- Technical tutorials or explainers
- Research papers (ArXiv, etc.)
- Documentation or release notes

For each suggestion, provide:
1. Title: [title of the resource]
2. URL: [best guess URL - use common patterns like blog.company.com or arxiv.org]
3. Source: [website/publication name]
4. Snippet: [brief description of what it covers]

Return in this format:

## Resource 1
Title: ...
URL: ...
Source: ...
Snippet: ...

[Continue for all {max_results} resources]

Note: URLs should be your best guess based on the headline - they don't need to be exact."""

    try:
        response = client.chat.completions.create(
            model=LLM_MODEL,
            messages=[
                {"role": "system", "content": "You are a technical research assistant who suggests relevant resources for AI news."},
                {"role": "user", "content": prompt}
            ],
            temperature=0.3,
        )

        return _parse_suggestions(response.choices[0].message.content)

    except Exception as e:
        print(f"❌ Error in blog fetcher: {e}")
        return []


def _parse_suggestions(text: str) -> list[dict]:
    """
    Parse LLM response into structured blog suggestions.
    """
    results = []
    current_result = {}

    lines = text.strip().split('\n')

    for line in lines:
        line = line.strip()

        # Detect new resource
        if line.startswith("## Resource") or line.startswith("# Resource"):
            if current_result and current_result.get('url'):
                results.append(current_result)
                current_result = {}
            continue

        # Parse key-value pairs
        if ':' in line:
            key, value = line.split(':', 1)
            key = key.strip().lower()
            value = value.strip()

            if 'title' in key and 'url' not in key:
                current_result['title'] = value
            elif 'url' in key:
                current_result['url'] = value
            elif 'source' in key:
                current_result['source'] = value
            elif 'snippet' in key:
                current_result['snippet'] = value

    # Don't forget the last result
    if current_result and current_result.get('url'):
        results.append(current_result)

    return results[:BLOG_FETCHER_MAX_RESULTS]


# For testing without async
if __name__ == "__main__":
    import asyncio

    async def test():
        headline = "OpenAI releases new GPT-4 model with improved reasoning"
        results = await blog_fetcher(headline)
        for i, result in enumerate(results, 1):
            print(f"\n{i}. {result.get('title', 'N/A')}")
            print(f"   URL: {result.get('url', 'N/A')}")
            print(f"   Source: {result.get('source', 'N/A')}")
            print(f"   Snippet: {result.get('snippet', 'N/A')[:100]}...")

    asyncio.run(test())
