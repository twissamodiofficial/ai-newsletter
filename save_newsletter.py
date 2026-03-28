"""
Save newsletter to HTML file instead of sending via email.
"""
import os
from datetime import datetime
from dotenv import load_dotenv

load_dotenv()

from config import NEWSLETTER_FROM_NAME


def save_newsletter(html_content: str) -> dict:
    """Save newsletter HTML to a file."""
    os.makedirs("output", exist_ok=True)
    
    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    filename = f"output/newsletter_{timestamp}.html"
    
    with open(filename, "w") as f:
        f.write(html_content)
    
    print(f"✅ Newsletter saved to: {filename}")
    print(f"   Size: {len(html_content)} characters")
    
    return {
        "success": True,
        "message": f"Newsletter saved to {filename}",
        "filename": filename
    }


if __name__ == "__main__":
    # Load the last generated newsletter
    import sys
    
    # If HTML is passed as argument
    if len(sys.argv) > 1:
        html_content = sys.argv[1]
    else:
        print("Usage: python save_newsletter.py '<html_content>'")
        sys.exit(1)
    
    result = save_newsletter(html_content)
    print(f"Result: {result['message']}")
