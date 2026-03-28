"""
Orchestrator
Main async flow that runs the newsletter generation pipeline.
"""

import asyncio
from datetime import datetime

from agents.curator import NewsCuratorAgent
from agents.chooser import NewsChooserAgent
from agents.synthesiser import SynthesiserAgent
from agents.filler import TemplateFillerAgent
from agents.verifier import VerifierAgent
from tools.blog_fetcher import blog_fetcher
from tools.youtube_fetcher import youtube_fetcher
from tools.sender import send_newsletter, send_test_email
from config import validate_config, VERIFIER_MAX_RETRIES


async def fetch_single(headline: dict, synthesiser: SynthesiserAgent) -> dict:
    """
    Fetches blogs and videos for a single headline, then synthesizes a section.

    Args:
        headline: News item from chooser
        synthesiser: SynthesiserAgent instance

    Returns:
        Synthesised section dict
    """
    print(f"\n🔄 Processing: {headline['headline'][:50]}...")

    # Fetch blogs and videos in parallel
    blogs, videos = await asyncio.gather(
        blog_fetcher(headline['headline']),
        youtube_fetcher(headline['headline'])
    )

    # Synthesize section
    section = synthesiser.run(
        headline=headline,
        blogs=blogs,
        videos=videos
    )

    return section


async def run_newsletter_pipeline(test_mode: bool = False, test_email: str = None) -> dict:
    """
    Runs the complete newsletter generation pipeline.

    Args:
        test_mode: If True, sends test email instead of full newsletter
        test_email: Email address for test mode (required if test_mode=True)

    Returns:
        Result dictionary with structure:
        {
            "success": bool,
            "message": str,
            "steps_completed": list[str],
            "final_output": str | None
        }
    """
    print("\n" + "="*60)
    print("🚀 AI NEWSLETTER PIPELINE STARTING")
    print(f"⏰ Started at: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
    print("="*60 + "\n")

    steps_completed = []
    result = {
        "success": False,
        "message": "",
        "steps_completed": steps_completed,
        "final_output": None
    }

    # Validate configuration
    print("🔧 Step 0: Validating configuration...")
    missing_keys = validate_config()
    if missing_keys:
        error_msg = f"Missing required API keys: {', '.join(missing_keys)}"
        print(f"❌ {error_msg}")
        result["message"] = error_msg
        return result
    print("✅ Configuration valid\n")
    steps_completed.append("configuration_validated")

    try:
        # Step 1: Curate news
        print("\n" + "-"*60)
        print("📰 STEP 1: CURATING NEWS")
        print("-"*60)
        curator = NewsCuratorAgent()
        all_news = curator.run()
        if not all_news:
            raise Exception("No news items found by curator")
        steps_completed.append("news_curated")

        # Step 2: Choose top stories
        print("\n" + "-"*60)
        print("🎯 STEP 2: SELECTING TOP STORIES")
        print("-"*60)
        chooser = NewsChooserAgent()
        selected_news = chooser.run(all_news)
        if not selected_news:
            raise Exception("No news items selected by chooser")
        steps_completed.append("stories_selected")

        # Step 3: Fetch and synthesize (parallel across headlines)
        print("\n" + "-"*60)
        print("✍️  STEP 3: FETCHING & SYNTHESIZING SECTIONS")
        print("-"*60)
        synthesiser = SynthesiserAgent()

        # Process all headlines in parallel
        sections = await asyncio.gather(*[
            fetch_single(headline, synthesiser)
            for headline in selected_news
        ])
        steps_completed.append("sections_synthesized")

        # Step 4: Fill template
        print("\n" + "-"*60)
        print("📝 STEP 4: GENERATING NEWSLETTER HTML")
        print("-"*60)
        filler = TemplateFillerAgent()
        feedback = ""
        draft = None

        # Verification loop (max 2 retries)
        for attempt in range(VERIFIER_MAX_RETRIES + 1):
            draft = filler.run(sections, feedback=feedback)

            # Step 5: Verify
            print("\n" + "-"*60)
            print(f"🔍 STEP 5: VERIFYING (Attempt {attempt + 1}/{VERIFIER_MAX_RETRIES + 1})")
            print("-"*60)
            verifier = VerifierAgent()
            verification = await verifier.run(draft)

            if verification["passed"]:
                print("✅ Verification passed!")
                steps_completed.append("verification_passed")
                break
            else:
                print(f"⚠️  Verification failed. Feedback: {verification['feedback']}")
                feedback = verification['feedback']

                if attempt < VERIFIER_MAX_RETRIES:
                    print("🔄 Retrying with feedback...")
                else:
                    print("⚠️  Max retries reached. Sending anyway...")

        steps_completed.append("newsletter_generated")

        # Step 6: Send email
        print("\n" + "-"*60)
        print("📧 STEP 6: SENDING EMAIL")
        print("-"*60)

        if test_mode:
            if not test_email:
                raise Exception("test_email is required when test_mode=True")
            send_result = await send_test_email(draft, test_email)
        else:
            send_result = await send_newsletter(draft)

        if send_result["success"]:
            steps_completed.append("email_sent")
            result["success"] = True
            result["message"] = "Newsletter pipeline completed successfully!"
            result["final_output"] = draft
        else:
            result["message"] = f"Pipeline completed but email failed: {send_result['message']}"
            result["final_output"] = draft

    except Exception as e:
        print(f"\n❌ PIPELINE ERROR: {e}")
        import traceback
        traceback.print_exc()
        result["message"] = f"Pipeline failed: {str(e)}"

    # Summary
    print("\n" + "="*60)
    print("📊 PIPELINE SUMMARY")
    print("="*60)
    print(f"Status: {'✅ SUCCESS' if result['success'] else '❌ FAILED'}")
    print(f"Steps completed: {', '.join(steps_completed)}")
    print(f"Finished at: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
    print("="*60 + "\n")

    return result


# Main entry point
if __name__ == "__main__":
    import sys

    # Check for test mode
    test_mode = "--test" in sys.argv
    test_email = None

    if test_mode:
        # Get test email from command line
        for i, arg in enumerate(sys.argv):
            if arg == "--test" and i + 1 < len(sys.argv):
                test_email = sys.argv[i + 1]
                break

        if not test_email:
            print("Error: --test requires an email address")
            print("Usage: python orchestrator.py --test your@email.com")
            sys.exit(1)

    # Run pipeline
    asyncio.run(run_newsletter_pipeline(test_mode=test_mode, test_email=test_email))
