"""
Verifier Agent
Performs quality checks on the newsletter HTML before sending.
Validates structure, content, and links.
"""

import re

from config import (
    get_llm_client,
    LLM_MODEL,
    VERIFIER_MAX_RETRIES,
)
from tools.http_checker import extract_links_from_html, check_links


class VerifierAgent:
    """Verifies newsletter quality before sending."""

    def __init__(self):
        self.client = get_llm_client()
        self.model = LLM_MODEL
        self.max_retries = VERIFIER_MAX_RETRIES

    async def run(self, draft: str) -> dict:
        """
        Performs quality checks on the newsletter draft.

        Args:
            draft: HTML newsletter as string

        Returns:
            Verification result with structure:
            {
                "passed": bool,
                "feedback": str,
                "issues": list[str]
            }
        """
        print("🔍 Verifier: Running quality checks...")

        # Step 1: Extract and check links
        links = extract_links_from_html(draft)
        print(f"   Found {len(links)} links in newsletter")

        link_results = await check_links(links, parallel=True)
        dead_links = [r for r in link_results if not r["live"]]

        # Step 2: Structural checks
        structure_issues = self._check_structure(draft, links)

        # Step 3: Content quality checks using LLM
        quality_issues = await self._check_content_quality(draft)

        # Combine all issues
        all_issues = structure_issues + quality_issues

        if dead_links:
            all_issues.append(
                f"Found {len(dead_links)} dead or inaccessible links: "
                f"{', '.join(r['url'] for r in dead_links[:3])}"
            )

        # Determine if passed
        passed = len(all_issues) == 0

        # Generate feedback
        if passed:
            feedback = "Newsletter looks good! Ready to send."
        else:
            feedback = self._generate_feedback(all_issues)

        result = {
            "passed": passed,
            "feedback": feedback,
            "issues": all_issues,
        }

        status = "✅ PASSED" if passed else "❌ FAILED"
        print(f"🔍 Verifier: {status}")
        if not passed:
            print(f"   Issues: {len(all_issues)}")
            for issue in all_issues[:5]:  # Show first 5
                print(f"   - {issue}")

        return result

    def _check_structure(self, draft: str, links: list[str]) -> list[str]:
        """
        Performs structural checks on the HTML.
        Returns list of issues found.
        """
        issues = []

        # Check for placeholder text
        placeholders = [
            "INSERT HERE",
            "[insert",
            "{{",
            "TODO:",
            "PLACEHOLDER",
            "Lorem ipsum",
        ]
        draft_lower = draft.lower()
        for placeholder in placeholders:
            if placeholder.lower() in draft_lower:
                issues.append(f"Found placeholder text: '{placeholder}'")

        # Check minimum link count (should have at least 3 links per section)
        if len(links) < 5:
            issues.append(f"Too few links ({len(links)} found). Expecting at least 5.")

        # Check for required elements
        required_elements = {
            "<h1": "Main heading",
            "<h2": "Section headings",
            "<a href": "Links",
        }
        for element, name in required_elements.items():
            if element not in draft:
                issues.append(f"Missing required element: {name}")

        # Check for unclosed tags (basic check)
        open_divs = draft.count("<div")
        close_divs = draft.count("</div>")
        if open_divs != close_divs:
            issues.append(f"Mismatched <div> tags: {open_divs} opened, {close_divs} closed")

        return issues

    async def _check_content_quality(self, draft: str) -> list[str]:
        """
        Uses LLM to check content quality.
        Returns list of issues found.
        """
        # Strip HTML for content analysis
        text_content = re.sub(r'<[^>]+>', '\n', draft)
        text_content = re.sub(r'\n\s*\n', '\n\n', text_content).strip()

        prompt = f"""Review this newsletter for quality issues:

{text_content[:3000]}

Check for:
1. Repetitive language or phrases
2. Inconsistent tone
3. Grammatical errors
4. Unclear or confusing sections
5. Missing context

Return a JSON-like list of issues found, or an empty list [] if no issues.

Format:
[
  "Issue 1 description",
  "Issue 2 description"
]

If everything looks good, return: []"""

        try:
            response = self.client.chat.completions.create(
                model=self.model,
                messages=[
                    {"role": "system", "content": "You are a content reviewer."},
                    {"role": "user", "content": prompt}
                ],
                temperature=0.3,
            )

            # Parse response to extract issues
            text = response.choices[0].message.content.strip()

            # Try to extract list from response
            if "[" in text and "]" in text:
                # Extract list content
                import json
                list_start = text.find("[")
                list_end = text.rfind("]") + 1
                list_str = text[list_start:list_end]

                # Parse as simple list (skip complex JSON parsing for now)
                issues = re.findall(r'"([^"]+)"', list_str)
                return issues
            elif "no issues" in text.lower() or "looks good" in text.lower():
                return []
            else:
                # Response might be descriptive - extract sentences
                sentences = re.split(r'[.\n]+', text)
                return [s.strip() for s in sentences if s.strip() and len(s) > 20][:3]

        except Exception as e:
            print(f"⚠️  Warning: Content quality check failed: {e}")
            return []

    def _generate_feedback(self, issues: list[str]) -> str:
        """
        Generates actionable feedback from issues.
        """
        if not issues:
            return "No issues found."

        # Categorize issues
        critical = [i for i in issues if any(word in i.lower() for word in ["dead link", "placeholder", "missing"])]
        minor = [i for i in issues if i not in critical]

        feedback_parts = []

        if critical:
            feedback_parts.append("**Critical issues to fix:**")
            for issue in critical:
                feedback_parts.append(f"  - {issue}")

        if minor:
            feedback_parts.append("**Minor improvements:**")
            for issue in minor[:5]:  # Limit minor issues
                feedback_parts.append(f"  - {issue}")

        return "\n".join(feedback_parts)
