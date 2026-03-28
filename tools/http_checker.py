"""
HTTP Checker Tool
Checks if URLs are accessible (return 200 status code).
Used by the verifier agent to validate links.
"""

import aiohttp
import re

from urllib.parse import urlparse


async def check_link(url: str, timeout: int = 10) -> dict:
    """
    Checks if a single URL is accessible.

    Args:
        url: URL to check
        timeout: Request timeout in seconds

    Returns:
        Dictionary with structure:
        {
            "url": str,
            "status": int or None,
            "live": bool,
            "error": str or None
        }
    """
    try:
        async with aiohttp.ClientSession() as session:
            async with session.get(
                url,
                timeout=aiohttp.ClientTimeout(total=timeout),
                allow_redirects=True,
                headers={"User-Agent": "Mozilla/5.0 (compatible; AI-Newsletter-Bot/1.0)"}
            ) as response:
                return {
                    "url": url,
                    "status": response.status,
                    "live": response.status == 200,
                    "error": None
                }
    except aiohttp.ClientError as e:
        return {
            "url": url,
            "status": None,
            "live": False,
            "error": f"Client error: {str(e)}"
        }
    except Exception as e:
        return {
            "url": url,
            "status": None,
            "live": False,
            "error": str(e)
        }


async def check_links(urls: list[str], parallel: bool = True) -> list[dict]:
    """
    Checks multiple URLs for availability.

    Args:
        urls: List of URLs to check
        parallel: If True, check all URLs concurrently; if False, check sequentially

    Returns:
        List of check result dictionaries (same structure as check_link)
    """
    if parallel:
        # Check all URLs concurrently
        import asyncio
        results = await asyncio.gather(*[check_link(url) for url in urls])
        return results
    else:
        # Check URLs sequentially
        results = []
        for url in urls:
            result = await check_link(url)
            results.append(result)
        return results


def extract_links_from_html(html: str) -> list[str]:
    """
    Extract all URLs from an HTML string.

    Args:
        html: HTML content as string

    Returns:
        List of unique URLs found in the HTML
    """
    # Regex to find href attributes
    pattern = r'href=[\'"]?([^\'" >]+)'
    matches = re.findall(pattern, html)

    # Filter for valid URLs only
    urls = []
    for match in matches:
        # Skip anchors, mailto, tel, etc.
        if match.startswith(('#', 'mailto:', 'tel:', 'javascript:')):
            continue

        # Ensure it's a valid URL
        try:
            parsed = urlparse(match)
            if parsed.scheme in ('http', 'https'):
                urls.append(match)
        except Exception:
            continue

    # Remove duplicates while preserving order
    seen = set()
    unique_urls = []
    for url in urls:
        if url not in seen:
            seen.add(url)
            unique_urls.append(url)

    return unique_urls


# For testing
if __name__ == "__main__":
    import asyncio

    async def test():
        # Test single link
        print("Testing single link...")
        result = await check_link("https://www.google.com")
        print(f"Google: {result}")

        # Test multiple links
        print("\nTesting multiple links...")
        urls = [
            "https://www.google.com",
            "https://www.github.com",
            "https://this-domain-definitely-does-not-exist-12345.com",
        ]
        results = await check_links(urls)
        for r in results:
            print(f"{r['url']}: {'✓' if r['live'] else '✗'} (status: {r['status']})")

        # Test HTML extraction
        print("\nTesting HTML link extraction...")
        html = '<a href="https://example.com">Link 1</a><a href="#anchor">Anchor</a>'
        extracted = extract_links_from_html(html)
        print(f"Extracted URLs: {extracted}")

    asyncio.run(test())
