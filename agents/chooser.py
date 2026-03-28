"""
News Chooser Agent
Selects the top 3-5 most relevant and impactful AI news stories from curated list.
"""

from config import (
    get_llm_client,
    NEWS_CHOOSER_COUNT,
    LLM_MODEL,
    LLM_TEMPERATURE,
)


class NewsChooserAgent:
    """Picks the best news stories from a curated list."""

    def __init__(self):
        self.client = get_llm_client()
        self.model = LLM_MODEL
        self.temperature = LLM_TEMPERATURE
        self.count = NEWS_CHOOSER_COUNT

    def run(self, news_items: list[dict]) -> list[dict]:
        """
        Selects the top news stories from the provided list.

        Args:
            news_items: List of news items with structure:
                {
                    "headline": str,
                    "source": str,
                    "date": str,
                    "summary": str
                }

        Returns:
            List of selected news items with additional field:
                {
                    "headline": str,
                    "source": str,
                    "date": str,
                    "summary": str,
                    "why_chosen": str  # Reason for selection
                }
        """
        print(f"🎯 News Chooser: Selecting top {self.count} stories from {len(news_items)} items...")

        # Format news items for the prompt
        news_text = self._format_news_for_prompt(news_items)

        prompt = f"""You are selecting the most important AI/ML news stories for a weekly technical newsletter.

Here are {len(news_items)} news items from the past week:

{news_text}

Your task: Select the {self.count} MOST IMPORTANT stories for a technical but busy audience.

Selection criteria (in order of priority):
1. **Novel research breakthroughs** - New techniques, architectures, methods
2. **Major product releases** - New models, APIs, tools from key companies
3. **Industry shifts** - M&A, policy changes, significant business moves
4. **Technical impact** - Stories that affect how developers work

AVOID:
- Drama and controversy
- Funding rounds (unless $100M+ or significant)
- Opinion pieces
- Minor updates or incremental improvements

For each selected story, provide:
1. Headline (exactly as provided)
2. Source (exactly as provided)
3. Date (exactly as provided)
4. Summary (exactly as provided)
5. Why chosen: One sentence explaining why this story matters

Return exactly {self.count} selections in this format:

## Selection 1
Headline: [exact headline]
Source: [exact source]
Date: [exact date]
Summary: [exact summary]
Why chosen: [your reason]

## Selection 2
[continue for all {self.count} selections]"""

        try:
            response = self.client.chat.completions.create(
                model=self.model,
                messages=[
                    {"role": "system", "content": "You are an expert AI news curator."},
                    {"role": "user", "content": prompt}
                ],
                temperature=self.temperature,
            )

            selected_items = self._parse_selections(response.choices[0].message.content, news_items)
            print(f"✅ News Chooser: Selected {len(selected_items)} top stories")
            return selected_items

        except Exception as e:
            print(f"❌ Error in news chooser: {e}")
            # Fallback: return first N items
            return [
                {**item, "why_chosen": "Fallback selection due to error"}
                for item in news_items[:self.count]
            ]

    def _format_news_for_prompt(self, news_items: list[dict]) -> str:
        """Format news items for the LLM prompt."""
        formatted = []
        for i, item in enumerate(news_items, 1):
            formatted.append(
                f"{i}. Headline: {item.get('headline', 'N/A')}\n"
                f"   Source: {item.get('source', 'N/A')}\n"
                f"   Date: {item.get('date', 'N/A')}\n"
                f"   Summary: {item.get('summary', 'N/A')}\n"
            )
        return "\n".join(formatted)

    def _parse_selections(self, text: str, original_items: list[dict]) -> list[dict]:
        """
        Parse the LLM response into structured selections.
        Maps back to original items to preserve data integrity.
        """
        selections = []
        current_selection = {}

        lines = text.strip().split('\n')

        for line in lines:
            line = line.strip()

            # Detect new selection
            if line.startswith("## Selection") or line.startswith("# Selection"):
                if current_selection and current_selection.get('headline'):
                    selections.append(self._merge_with_original(current_selection, original_items))
                    current_selection = {}
                continue

            # Parse key-value pairs
            if ':' in line:
                key, value = line.split(':', 1)
                key = key.strip().lower()
                value = value.strip()

                if 'headline' in key:
                    current_selection['headline'] = value
                elif 'source' in key:
                    current_selection['source'] = value
                elif 'date' in key:
                    current_selection['date'] = value
                elif 'summary' in key:
                    current_selection['summary'] = value
                elif 'why chosen' in key:
                    current_selection['why_chosen'] = value

        # Don't forget the last selection
        if current_selection and current_selection.get('headline'):
            selections.append(self._merge_with_original(current_selection, original_items))

        return selections[:self.count]

    def _merge_with_original(self, selection: dict, original_items: list[dict]) -> dict:
        """
        Merge selection with original item to preserve all fields.
        Uses headline matching to find the original.
        """
        selection_headline = selection.get('headline', '').lower().strip()

        for original in original_items:
            original_headline = original.get('headline', '').lower().strip()
            if selection_headline == original_headline or selection_headline in original_headline:
                # Preserve original data, add why_chosen
                return {
                    **original,
                    "why_chosen": selection.get('why_chosen', 'Selected for relevance')
                }

        # If no match found, return as-is
        return selection
