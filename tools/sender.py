"""
Sender Function
Sends the newsletter via Resend API.
"""

import os
from datetime import datetime

import resend
from dotenv import load_dotenv

from config import (
    RESEND_API_KEY,
    NEWSLETTER_FROM_EMAIL,
    NEWSLETTER_FROM_NAME,
    SUBSCRIBER_EMAILS,
)

# Initialize Resend
load_dotenv()
resend.api_key = RESEND_API_KEY


async def send_newsletter(html_content: str, subject: str = None) -> dict:
    """
    Sends the newsletter to all subscribers.

    Args:
        html_content: HTML email content
        subject: Email subject (default: auto-generated)

    Returns:
        Result dictionary with structure:
        {
            "success": bool,
            "message": str,
            "details": dict
        }
    """
    print(f"📧 Sender: Preparing to send to {len(SUBSCRIBER_EMAILS)} subscribers...")

    if not SUBSCRIBER_EMAILS:
        return {
            "success": False,
            "message": "No subscribers found. Check SUBSCRIBER_EMAILS in .env",
            "details": {}
        }

    # Generate subject if not provided
    if subject is None:
        date_str = datetime.now().strftime("%B %d, %Y")
        subject = f"AI Weekly - Week of {date_str}"

    # Prepare email parameters
    params = {
        "from": f"{NEWSLETTER_FROM_NAME} <{NEWSLETTER_FROM_EMAIL}>",
        "to": SUBSCRIBER_EMAILS,
        "subject": subject,
        "html": html_content,
    }

    try:
        # Send email
        response = resend.Emails.send(params)

        print(f"✅ Sender: Email sent successfully!")
        print(f"   Response: {response}")

        return {
            "success": True,
            "message": f"Newsletter sent to {len(SUBSCRIBER_EMAILS)} subscribers",
            "details": response
        }

    except Exception as e:
        print(f"❌ Sender: Failed to send email: {e}")

        return {
            "success": False,
            "message": f"Failed to send: {str(e)}",
            "details": {}
        }


async def send_test_email(html_content: str, test_email: str) -> dict:
    """
    Sends a test email to a single recipient.

    Args:
        html_content: HTML email content
        test_email: Recipient email address

    Returns:
        Result dictionary (same structure as send_newsletter)
    """
    print(f"📧 Sender: Sending test email to {test_email}...")

    subject = f"[TEST] AI Weekly - {datetime.now().strftime('%B %d, %Y')}"

    params = {
        "from": f"{NEWSLETTER_FROM_NAME} <{NEWSLETTER_FROM_EMAIL}>",
        "to": [test_email],
        "subject": subject,
        "html": html_content,
    }

    try:
        response = resend.Emails.send(params)

        print(f"✅ Sender: Test email sent successfully!")

        return {
            "success": True,
            "message": f"Test email sent to {test_email}",
            "details": response
        }

    except Exception as e:
        print(f"❌ Sender: Failed to send test email: {e}")

        return {
            "success": False,
            "message": f"Failed to send: {str(e)}",
            "details": {}
        }


# For testing
if __name__ == "__main__":
    import asyncio

    async def test():
        # Test with simple HTML
        test_html = """
        <html>
        <body>
            <h1>Test Email</h1>
            <p>This is a test email from AI Weekly.</p>
        </body>
        </html>
        """

        # Send test email
        result = await send_test_email(test_html, "test@example.com")
        print(f"Result: {result}")

    asyncio.run(test())
