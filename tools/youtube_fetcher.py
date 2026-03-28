"""
YouTube Fetcher Tool
Searches YouTube for videos about a given headline using YouTube Data API v3.
"""

import aiohttp
from datetime import datetime, timedelta

from config import (
    YOUTUBE_API_KEY,
    YOUTUBE_FETCHER_MAX_RESULTS,
)


async def youtube_fetcher(
    headline: str,
    max_results: int = None,
    days_back: int = 14
) -> list[dict]:
    """
    Searches YouTube for videos about the given headline.

    Args:
        headline: News headline to search for
        max_results: Maximum number of results to return (default from config)
        days_back: Only return videos from the last N days (default 14)

    Returns:
        List of videos with structure:
        [
            {
                "title": str,
                "url": str,
                "channel": str,
                "video_id": str,
                "published_at": str,
                "view_count": int
            },
            ...
        ]
    """
    if max_results is None:
        max_results = YOUTUBE_FETCHER_MAX_RESULTS

    print(f"🎥 YouTube Fetcher: Searching for videos about '{headline[:50]}...'")

    # Calculate date range
    published_after = (datetime.utcnow() - timedelta(days=days_back)).strftime("%Y-%m-%dT%H:%M:%SZ")

    # Build search query - extract key terms from headline
    search_query = _extract_search_terms(headline)

    # YouTube Data API v3 endpoint
    url = "https://www.googleapis.com/youtube/v3/search"

    params = {
        "part": "snippet",
        "q": search_query,
        "type": "video",
        "order": "relevance",
        "publishedAfter": published_after,
        "maxResults": max_results,
        "key": YOUTUBE_API_KEY,
    }

    try:
        async with aiohttp.ClientSession() as session:
            async with session.get(url, params=params, timeout=aiohttp.ClientTimeout(total=10)) as resp:
                if resp.status != 200:
                    error_text = await resp.text()
                    print(f"❌ YouTube API error: {resp.status} - {error_text}")
                    return []

                data = await resp.json()

        # Parse results
        results = []
        for item in data.get("items", []):
            video_id = item.get("id", {}).get("videoId")
            if not video_id:
                continue

            snippet = item.get("snippet", {})

            results.append({
                "title": snippet.get("title", ""),
                "url": f"https://www.youtube.com/watch?v={video_id}",
                "channel": snippet.get("channelTitle", ""),
                "video_id": video_id,
                "published_at": snippet.get("publishedAt", ""),
                "view_count": 0,  # Would need separate API call to get stats
            })

        print(f"✅ YouTube Fetcher: Found {len(results)} videos")
        return results

    except aiohttp.ClientError as e:
        print(f"❌ HTTP error in YouTube fetcher: {e}")
        return []
    except Exception as e:
        print(f"❌ Error in YouTube fetcher: {e}")
        return []


def _extract_search_terms(headline: str) -> str:
    """
    Extract key search terms from headline.
    Removes common words and focuses on technical terms.
    """
    # Simple extraction - just use the headline as-is
    # Could be improved with NLP to extract key terms
    return headline


# For testing without async
if __name__ == "__main__":
    import asyncio

    async def test():
        headline = "OpenAI releases new GPT-4 model with improved reasoning"
        results = await youtube_fetcher(headline)
        for i, result in enumerate(results, 1):
            print(f"\n{i}. {result.get('title', 'N/A')}")
            print(f"   URL: {result.get('url', 'N/A')}")
            print(f"   Channel: {result.get('channel', 'N/A')}")
            print(f"   Published: {result.get('published_at', 'N/A')}")

    asyncio.run(test())
