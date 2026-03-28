"""
News Curator Agent
Finds relevant AI news from the past 7 days using RSS feeds.
"""

import feedparser
from datetime import datetime, timedelta

from config import (
    get_llm_client,
    NEWS_CURATOR_DAYS_BACK,
    NEWS_CURATOR_MAX_RESULTS,
    RSS_FEEDS,
    LLM_MODEL,
    LLM_TEMPERATURE,
)


class NewsCuratorAgent:
    """Finds and curates AI news from the past week."""

    def __init__(self):
        self.client = get_llm_client()
        self.model = LLM_MODEL
        self.temperature = LLM_TEMPERATURE
        self.days_back = NEWS_CURATOR_DAYS_BACK
        self.max_results = NEWS_CURATOR_MAX_RESULTS

    def _calculate_date_range(self) -> tuple[str, str]:
        """Calculate the date range for search (YYYY-MM-DD format)."""
        end_date = datetime.now()
        start_date = end_date - timedelta(days=self.days_back)
        return start_date.strftime("%Y-%m-%d"), end_date.strftime("%Y-%m-%d")

    def _fetch_rss_feeds(self) -> list[dict]:
        """
        Fetch news from configured RSS feeds.
        Returns list of news items from the past week.
        """
        items = []
        cutoff_date = datetime.now() - timedelta(days=self.days_back)

        for feed_url in RSS_FEEDS:
            try:
                feed = feedparser.parse(feed_url)
                for entry in feed.entries[:20]:  # Limit per feed
                    # Parse date if available
                    published = entry.get('published_parsed')
                    if published:
                        entry_date = datetime(*published[:6])
                        if entry_date < cutoff_date:
                            continue

                    # Get summary
                    summary = entry.get('summary', entry.get('description', ''))
                    # Clean HTML tags
                    if '<' in summary:
                        import re
                        summary = re.sub(r'<[^>]+>', ' ', summary)
                        summary = ' '.join(summary.split())[:300]

                    items.append({
                        "headline": entry.get('title', ''),
                        "source": feed.feed.get('title', 'Unknown'),
                        "date": entry.get('published', datetime.now().strftime("%Y-%m-%d")),
                        "summary": summary,
                    })
            except Exception as e:
                print(f"Error fetching RSS feed {feed_url}: {e}")

        return items

    def _summarize_and_filter(self, raw_news: list[dict]) -> list[dict]:
        """
        Use LLM to summarize, filter, and select the best news items.
        """
        if not raw_news:
            return []

        # Format for prompt
        news_text = "\n\n".join([
            f"{i+1}. {item['headline']}\n   Source: {item['source']}\n   Date: {item['date']}\n   Summary: {item['summary'][:200]}..."
            for i, item in enumerate(raw_news[:30])  # Limit to 30 for prompt
        ])

        prompt = f"""You are curating a weekly AI newsletter. Here are recent AI/ML news items from RSS feeds:

{news_text}

Your task:
1. Select the {self.max_results} most important and relevant stories
2. Remove duplicates (same story from different sources)
3. Focus on: model releases, research breakthroughs, product launches, technical developments
4. Skip: minor updates, opinion pieces, funding rounds

For each selected story, provide:
- Headline: (exact from source)
- Source: (publication name)
- Date: (exact from source)
- Summary: 2-3 sentence summary

Return exactly {self.max_results} stories in this format:

## Story 1
Headline: ...
Source: ...
Date: ...
Summary: ...

[continue for all {self.max_results} stories]"""

        try:
            response = self.client.chat.completions.create(
                model=self.model,
                messages=[
                    {"role": "system", "content": "You are an expert AI news curator."},
                    {"role": "user", "content": prompt}
                ],
                temperature=0.3,
            )

            return self._parse_news_items(response.choices[0].message.content)

        except Exception as e:
            print(f"Error in LLM filtering: {e}")
            # Fallback: return raw items
            return raw_news[:self.max_results]

    def _parse_news_items(self, text: str) -> list[dict]:
        """
        Parse LLM response into structured news items.
        """
        items = []
        current_item = {}

        lines = text.strip().split('\n')
        for line in lines:
            line = line.strip()
            if not line:
                if current_item and current_item.get('headline'):
                    items.append(current_item)
                    current_item = {}
                continue

            # Detect new story
            if line.startswith("## Story") or line.startswith("# Story"):
                if current_item and current_item.get('headline'):
                    items.append(current_item)
                    current_item = {}
                continue

            # Parse key-value pairs
            if ':' in line:
                key, value = line.split(':', 1)
                key = key.strip().lower()
                value = value.strip()

                if 'headline' in key:
                    current_item['headline'] = value
                elif 'source' in key:
                    current_item['source'] = value
                elif 'date' in key:
                    current_item['date'] = value
                elif 'summary' in key:
                    current_item['summary'] = value

        # Don't forget the last item
        if current_item and current_item.get('headline'):
            items.append(current_item)

        return items[:self.max_results]

    def run(self) -> list[dict]:
        """
        Main execution: Fetch RSS feeds, filter with LLM, return curated list.
        Returns list of news items with structure:
        {
            "headline": str,
            "source": str,
            "date": str,
            "summary": str
        }
        """
        print("🔍 News Curator: Starting news search...")

        # Get news from RSS feeds
        raw_news = self._fetch_rss_feeds()

        if not raw_news:
            print("⚠️  No news items found from RSS feeds")
            return []

        # Filter and select with LLM
        result = self._summarize_and_filter(raw_news)

        print(f"✅ News Curator: Found {len(result)} news items")
        return result
