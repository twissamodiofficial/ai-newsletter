"""
Configuration module for AI Newsletter.
Loads environment variables and sets up constants.
Supports multiple LLM providers via OpenAI-compatible API.
"""

import os
from dotenv import load_dotenv
from openai import OpenAI

# Load environment variables
load_dotenv()

# LLM Provider Configuration
LLM_PROVIDER = os.getenv("LLM_PROVIDER", "groq")  # Options: openai, groq, deepseek, etc.
LLM_API_KEY = os.getenv("LLM_API_KEY", "")
LLM_MODEL = os.getenv("LLM_MODEL", "llama-3.3-70b-versatile")
LLM_TEMPERATURE = float(os.getenv("LLM_TEMPERATURE", "0.7"))

# Provider endpoints (OpenAI-compatible)
LLM_BASE_URLS = {
    "openai": "https://api.openai.com/v1",
    "groq": "https://api.groq.com/openai/v1",
    "deepseek": "https://api.deepseek.com/v1",
    "together": "https://api.together.xyz/v1",
}

# YouTube API
YOUTUBE_API_KEY = os.getenv("YOUTUBE_API_KEY")

# Email (Resend)
RESEND_API_KEY = os.getenv("RESEND_API_KEY")
NEWSLETTER_FROM_EMAIL = os.getenv("NEWSLETTER_FROM_EMAIL", "newsletter@yourdomain.com")
NEWSLETTER_FROM_NAME = os.getenv("NEWSLETTER_FROM_NAME", "AI Weekly")
SUBSCRIBER_EMAILS = os.getenv("SUBSCRIBER_EMAILS", "").split(",") if os.getenv("SUBSCRIBER_EMAILS") else []

# Newsletter settings
NEWS_CURATOR_DAYS_BACK = 7  # Look back 7 days for news
NEWS_CURATOR_MAX_RESULTS = 20  # Return max 20 headlines
NEWS_CHOOSER_COUNT = 5  # Pick top 5 headlines
BLOG_FETCHER_MAX_RESULTS = 3  # Top 3 blogs per headline
YOUTUBE_FETCHER_MAX_RESULTS = 3  # Top 3 videos per headline
VERIFIER_MAX_RETRIES = 2  # Max retries for verification

# RSS Feeds for news curation
RSS_FEEDS = [
    "https://huggingface.co/blog/feed.xml",
    "https://blog.google/technology/ai/rss/",
    "https://openai.com/blog/rss.xml",
    "https://www.anthropic.com/news/rss",
    # Add more as needed
]

# Initialize LLM client (OpenAI-compatible)
def get_llm_client() -> OpenAI:
    """
    Returns an initialized OpenAI client configured for the selected provider.
    Supports OpenAI, Groq, DeepSeek, and other OpenAI-compatible APIs.
    """
    if not LLM_API_KEY:
        raise ValueError("LLM_API_KEY environment variable is not set")

    base_url = LLM_BASE_URLS.get(LLM_PROVIDER)
    if not base_url:
        raise ValueError(f"Unknown LLM provider: {LLM_PROVIDER}")

    client = OpenAI(
        api_key=LLM_API_KEY,
        base_url=base_url,
    )
    return client

# Validate required environment variables
def validate_config() -> list[str]:
    """Returns list of missing required environment variables."""
    missing = []
    required_vars = {
        "LLM_API_KEY": LLM_API_KEY,
        "YOUTUBE_API_KEY": YOUTUBE_API_KEY,
        "RESEND_API_KEY": RESEND_API_KEY,
    }
    for var_name, var_value in required_vars.items():
        if not var_value:
            missing.append(var_name)
    return missing
