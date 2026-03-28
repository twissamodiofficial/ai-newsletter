"""
Template Filler Agent
Fills the email HTML template with synthesised newsletter sections.
"""

from datetime import datetime

from config import (
    get_llm_client,
    LLM_MODEL,
    LLM_TEMPERATURE,
    NEWSLETTER_FROM_NAME,
)


class TemplateFillerAgent:
    """Fills the newsletter template with content."""

    def __init__(self):
        self.client = get_llm_client()
        self.model = LLM_MODEL
        self.temperature = LLM_TEMPERATURE

        # Load templates
        self._load_templates()

    def _load_templates(self):
        """Load HTML templates from files."""
        with open("templates/newsletter.html", "r") as f:
            self.main_template = f.read()

        with open("templates/section.html", "r") as f:
            self.section_template = f.read()

    def run(
        self,
        sections: list[dict],
        feedback: str = ""
    ) -> str:
        """
        Fills the newsletter template with the provided sections.

        Args:
            sections: List of newsletter sections with structure:
                [
                    {
                        "headline": str,
                        "body": str,
                        "blogs": list[dict],
                        "videos": list[dict]
                    },
                    ...
                ]
            feedback: Optional feedback from verifier agent

        Returns:
            Complete HTML newsletter as string
        """
        print(f"📝 Template Filler: Generating newsletter with {len(sections)} sections...")

        # Generate intro using LLM
        intro = self._generate_intro(sections, feedback)

        # Build sections HTML
        sections_html = ""
        for section in sections:
            sections_html += self._build_section_html(section)

        # Replace placeholders in main template
        html = self.main_template
        html = html.replace("{{WEEK_OF}}", datetime.now().strftime("%B %d, %Y"))
        html = html.replace("{{INTRO}}", intro)
        html = html.replace("{{SECTIONS}}", sections_html)
        html = html.replace("{{YEAR}}", str(datetime.now().year))
        html = html.replace("{{NEWSLETTER_NAME}}", NEWSLETTER_FROM_NAME)
        # TODO: Replace unsubscribe and archive URLs with actual values
        html = html.replace("{{UNSUBSCRIBE_URL}}", "#")
        html = html.replace("{{ARCHIVE_URL}}", "#")

        print(f"✅ Template Filler: Generated HTML newsletter ({len(html)} chars)")
        return html

    def _generate_intro(self, sections: list[dict], feedback: str) -> str:
        """Generate intro paragraph using LLM."""
        headlines = [s.get("headline", "") for s in sections]

        feedback_text = f"\n\nPrevious feedback to address: {feedback}" if feedback else ""

        prompt = f"""Write a 2-3 sentence intro for this week's AI newsletter.

Here are the main stories covered this week:
{chr(10).join(f'- {h}' for h in headlines)}
{feedback_text}

Requirements:
- Summarize the key themes across all stories
- Be specific about what happened this week
- Sound fresh and engaging (not template-like)
- Write for a technical audience
- Do NOT use phrases like "This week has been exciting" or "Another week of AI developments"

Output: Just the 2-3 sentences, nothing else."""

        try:
            response = self.client.chat.completions.create(
                model=self.model,
                messages=[
                    {"role": "system", "content": "You are a newsletter writer."},
                    {"role": "user", "content": prompt}
                ],
                temperature=0.7,
            )
            return response.choices[0].message.content.strip()
        except Exception as e:
            print(f"⚠️  Warning: Could not generate intro with LLM: {e}")
            # Fallback intro
            return f"This week brings {len(sections)} significant developments in AI that matter to practitioners."

    def _build_section_html(self, section: dict) -> str:
        """Build HTML for a single section."""
        html = self.section_template
        html = html.replace("{{HEADLINE}}", section.get("headline", ""))
        html = html.replace("{{BODY}}", section.get("body", ""))

        # Build blogs section
        blogs = section.get("blogs", [])
        if blogs:
            blogs_html = """<h3 style="margin: 0 0 12px 0; color: #2d3748; font-size: 15px; font-weight: 600;">📚 Blog Posts</h3>
<ul style="margin: 0; padding-left: 20px;">"""
            for blog in blogs:
                blogs_html += f"""
    <li style="margin-bottom: 8px;">
        <a href="{blog.get('url', '')}" style="color: #667eea; text-decoration: none; font-weight: 500;">{blog.get('title', '')}</a>
        <span style="color: #718096; font-size: 14px;"> - {blog.get('source', '')}</span>
    </li>"""
            blogs_html += "</ul>"
            html = html.replace("{{BLOGS}}", blogs_html)
        else:
            html = html.replace("{{BLOGS}}", "")

        # Build videos section
        videos = section.get("videos", [])
        if videos:
            videos_html = """<h3 style="margin: 15px 0 12px 0; color: #2d3748; font-size: 15px; font-weight: 600;">🎥 Videos</h3>
<ul style="margin: 0; padding-left: 20px;">"""
            for video in videos:
                videos_html += f"""
    <li style="margin-bottom: 8px;">
        <a href="{video.get('url', '')}" style="color: #667eea; text-decoration: none; font-weight: 500;">{video.get('title', '')}</a>
        <span style="color: #718096; font-size: 14px;"> - {video.get('channel', '')}</span>
    </li>"""
            videos_html += "</ul>"
            html = html.replace("{{VIDEOS}}", videos_html)
        else:
            html = html.replace("{{VIDEOS}}", "")

        return html
