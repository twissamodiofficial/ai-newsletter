"""
Synthesiser Agent
Writes the newsletter section for a single news story, synthesizing
the headline with fetched blogs and videos.
"""

from config import (
    get_llm_client,
    LLM_MODEL,
    LLM_TEMPERATURE,
)


class SynthesiserAgent:
    """Writes newsletter sections for individual news stories."""

    def __init__(self):
        self.client = get_llm_client()
        self.model = LLM_MODEL
        self.temperature = LLM_TEMPERATURE

    def run(
        self,
        headline: dict,
        blogs: list[dict],
        videos: list[dict],
        context: str = ""
    ) -> dict:
        """
        Writes a newsletter section for a single headline.

        Args:
            headline: News item with structure:
                {
                    "headline": str,
                    "summary": str,
                    "source": str,
                    "date": str,
                    "why_chosen": str (optional)
                }
            blogs: List of blog posts with structure:
                [
                    {"title": str, "url": str, "snippet": str, "source": str},
                    ...
                ]
            videos: List of videos with structure:
                [
                    {"title": str, "url": str, "channel": str},
                    ...
                ]
            context: Optional context from previous weeks (for continuity)

        Returns:
            Newsletter section with structure:
                {
                    "headline": str,
                    "body": str,  # 3-4 paragraphs
                    "blogs": list[dict],  # Top 2-3 blogs
                    "videos": list[dict]  # Top 2-3 videos
                }
        """
        print(f"✍️  Synthesiser: Writing section for '{headline['headline'][:50]}...'")

        # Format inputs for the prompt
        blogs_text = self._format_blogs(blogs)
        videos_text = self._format_videos(videos)
        context_text = f"\n\nContext from previous weeks:\n{context}" if context else ""

        prompt = f"""You are writing a section for a weekly AI newsletter for a technical audience.

## The News
Headline: {headline['headline']}
Summary: {headline['summary']}
Source: {headline['source']}
{f"Why chosen: {headline['why_chosen']}" if 'why_chosen' in headline else ""}

## Relevant Resources
{blogs_text}

{videos_text}
{context_text}

Your task: Write a 3-4 paragraph newsletter section about this news.

Requirements:
1. **Lead paragraph**: Explain what happened and why it matters
2. **Context paragraph**: Connect this to broader trends in AI/ML
3. **Technical details**: Explain key technical aspects (architecture, performance, implications)
4. **Forward look**: What might this mean for the future?

Style guidelines:
- Write for technical practitioners (developers, researchers, engineers)
- Be specific and concrete - avoid fluff and marketing speak
- Use analogies sparingly and only when clarifying complex concepts
- Assume the reader is smart but busy
- Don't repeat information from the headline summary - expand on it

After the body, list the top blog posts and videos as "Further Reading".

Output format:
```
HEADLINE: [exact headline from above]

BODY:
[Your 3-4 paragraph narrative]

FURTHER READING - Blog Posts:
- [Title](URL) - [one line description]

FURTHER READING - Videos:
- [Title](URL) - [one line description]
```

Keep each blog/video description to ONE line. Be selective - only include the best 2-3 of each."""

        try:
            response = self.client.chat.completions.create(
                model=self.model,
                messages=[
                    {"role": "system", "content": "You are a technical AI newsletter writer."},
                    {"role": "user", "content": prompt}
                ],
                temperature=self.temperature,
            )

            section = self._parse_section(response.choices[0].message.content, headline, blogs, videos)
            print(f"✅ Synthesiser: Completed section for '{headline['headline'][:30]}...'")
            return section

        except Exception as e:
            print(f"❌ Error in synthesiser: {e}")
            # Fallback: simple structure
            return {
                "headline": headline.get("headline", ""),
                "body": headline.get("summary", ""),
                "blogs": blogs[:2],
                "videos": videos[:2],
            }

    def _format_blogs(self, blogs: list[dict]) -> str:
        """Format blogs for the prompt."""
        if not blogs:
            return "No relevant blog posts found."

        formatted = ["### Blog Posts & Articles"]
        for i, blog in enumerate(blogs, 1):
            formatted.append(
                f"{i}. {blog.get('title', 'N/A')}\n"
                f"   URL: {blog.get('url', 'N/A')}\n"
                f"   Source: {blog.get('source', 'N/A')}\n"
                f"   {blog.get('snippet', '')[:100]}..."
            )
        return "\n".join(formatted)

    def _format_videos(self, videos: list[dict]) -> str:
        """Format videos for the prompt."""
        if not videos:
            return "No relevant videos found."

        formatted = ["### Videos"]
        for i, video in enumerate(videos, 1):
            formatted.append(
                f"{i}. {video.get('title', 'N/A')}\n"
                f"   URL: {video.get('url', 'N/A')}\n"
                f"   Channel: {video.get('channel', 'N/A')}"
            )
        return "\n".join(formatted)

    def _parse_section(
        self,
        text: str,
        headline: dict,
        blogs: list[dict],
        videos: list[dict]
    ) -> dict:
        """
        Parse LLM response into structured section.
        Extracts body and further reading sections.
        """
        # Split into sections
        lines = text.strip().split('\n')

        current_section = None
        body_lines = []
        blog_links = []
        video_links = []

        for line in lines:
            line_stripped = line.strip()

            if "HEADLINE:" in line_stripped:
                continue  # Skip headline, use original
            elif "BODY:" in line_stripped:
                current_section = "body"
                continue
            elif "FURTHER READING" in line_stripped or "Further Reading" in line_stripped:
                if "Blog" in line_stripped or "blog" in line_stripped:
                    current_section = "blogs"
                elif "Video" in line_stripped or "video" in line_stripped:
                    current_section = "videos"
                continue

            # Accumulate content based on current section
            if current_section == "body":
                body_lines.append(line_stripped)
            elif current_section == "blogs" and line_stripped.startswith("-"):
                blog_links.append(line_stripped)
            elif current_section == "videos" and line_stripped.startswith("-"):
                video_links.append(line_stripped)

        # Join body paragraphs
        body = "\n\n".join([p for p in body_lines if p]).strip()

        # Parse links (simplified - just return original blogs/videos for now)
        # In production, you'd parse the markdown links

        return {
            "headline": headline.get("headline", ""),
            "body": body,
            "blogs": blogs[:3],  # Return top 3
            "videos": videos[:3],  # Return top 3
        }
