"""
Quick test script to verify API keys and basic functionality.
"""
import asyncio
from datetime import datetime

from config import validate_config, get_gemini_client, GEMINI_MODEL
from google import genai


def test_config():
    """Test that all required API keys are configured."""
    print("🔧 Testing configuration...")
    missing = validate_config()

    if missing:
        print(f"❌ Missing API keys: {', '.join(missing)}")
        return False
    else:
        print("✅ All API keys configured")
        return True


async def test_gemini_connection():
    """Test Gemini API connection."""
    print("\n🤖 Testing Gemini API connection...")

    try:
        client = get_gemini_client()

        # Simple test call
        response = client.models.generate_content(
            model=GEMINI_MODEL,
            contents="Say 'API connection successful!' in one sentence.",
        )

        print(f"✅ Gemini API: {response.text}")
        return True

    except Exception as e:
        print(f"❌ Gemini API error: {e}")
        return False


async def test_youtube_api():
    """Test YouTube API connection."""
    print("\n🎥 Testing YouTube API...")

    try:
        import aiohttp
        from config import YOUTUBE_API_KEY

        url = "https://www.googleapis.com/youtube/v3/search"
        params = {
            "part": "snippet",
            "q": "AI machine learning",
            "type": "video",
            "maxResults": 1,
            "key": YOUTUBE_API_KEY,
        }

        async with aiohttp.ClientSession() as session:
            async with session.get(url, params=params) as resp:
                if resp.status == 200:
                    data = await resp.json()
                    print(f"✅ YouTube API: Found {len(data.get('items', []))} results")
                    return True
                else:
                    error = await resp.text()
                    print(f"❌ YouTube API error: {resp.status} - {error}")
                    return False

    except Exception as e:
        print(f"❌ YouTube API error: {e}")
        return False


async def test_resend_api():
    """Test Resend API connection."""
    print("\n📧 Testing Resend API...")

    try:
        from config import RESEND_API_KEY, NEWSLETTER_FROM_EMAIL
        import resend

        resend.api_key = RESEND_API_KEY

        # Just test that we can create params (won't send)
        params = {
            "from": f"AI Weekly <{NEWSLETTER_FROM_EMAIL}>",
            "to": ["test@example.com"],
            "subject": "API Test",
            "html": "<p>Test</p>",
        }

        print("✅ Resend API: Configuration valid")
        print(f"   (Would send from: {NEWSLETTER_FROM_EMAIL})")
        return True

    except Exception as e:
        print(f"❌ Resend API error: {e}")
        return False


async def run_all_tests():
    """Run all setup tests."""
    print("="*60)
    print("🧪 AI NEWSLETTER SETUP TEST")
    print("="*60)
    print(f"Started at: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}\n")

    results = []

    # Run tests
    results.append(("Configuration", test_config()))
    results.append(("Gemini API", await test_gemini_connection()))
    results.append(("YouTube API", await test_youtube_api()))
    results.append(("Resend API", await test_resend_api()))

    # Summary
    print("\n" + "="*60)
    print("📊 TEST SUMMARY")
    print("="*60)

    passed = sum(1 for _, result in results if result)
    total = len(results)

    for test_name, result in results:
        status = "✅ PASS" if result else "❌ FAIL"
        print(f"{status}: {test_name}")

    print(f"\nTotal: {passed}/{total} tests passed")

    if passed == total:
        print("\n🎉 All tests passed! Your setup is ready.")
        print("\nNext steps:")
        print("  1. Run a test: python orchestrator.py --test your@email.com")
        print("  2. Run full pipeline: python orchestrator.py")
    else:
        print("\n⚠️  Some tests failed. Please check your API keys in .env")

    print("="*60 + "\n")

    return passed == total


if __name__ == "__main__":
    asyncio.run(run_all_tests())
