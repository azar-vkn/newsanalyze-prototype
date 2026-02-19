import sys
import os
import json
from datetime import datetime

# Add the current directory to path so we can import local modules
sys.path.append(os.getcwd())

print("🔍 STARTING API-ONLY DEBUG SESSION...", flush=True)

try:
    from scraper import ArticleScraper
except ImportError as e:
    print(f"❌ Failed to import ArticleScraper: {e}")
    sys.exit(1)

def debug_scrape(url):
    print(f"\n🚀 TARGET URL: {url}")
    print("----------------------------------------------------------------")
    
    scraper = ArticleScraper()
    
    try:
        # 1. Scrape
        result = scraper.scrape_article(url)
        
        # 2. Summary
        print("\n📊 SCRAPING RESULT SUMMARY")
        print("----------------------------------------------------------------")
        print(f"Article Title:   {result['article']['title']}")
        print(f"Total Comments:  {result['total_comments']}")
        print(f"Message:         {result['message']}")
        
        comments = result.get('comments', [])
        
        if comments:
            print(f"\n✅ SUCCESS! Found {len(comments)} comments.")
            print("\n--- SAMPLE COMMENTS (First 3) ---")
            for i, c in enumerate(comments[:3]):
                print(f"\n[{i+1}] {c.get('author', 'Anon')} ({c.get('timestamp')})")
                print(f"    {c.get('content', '')[:150]}...")
                if c.get('likes'):
                    print(f"    ❤️ Likes: {c.get('likes')}")
        else:
            print("\n❌ NO COMMENTS FOUND.")
            print("Please check the 'DEBUG' logs above for:")
            print("  - Detected System (Disqus, Spot.IM, etc.)")
            print("  - Extracted IDs (shortname, post_id, etc.)")
            print("  - API Response Codes")

    except Exception as e:
        print(f"\n❌ RUNTIME ERROR: {e}")
        import traceback
        traceback.print_exc()

if __name__ == "__main__":
    if len(sys.argv) > 1:
        url = sys.argv[1]
    else:
        print("\nPaste a News Article URL to test (Right-click to paste):")
        url = input("> ").strip()
    
    if url:
        debug_scrape(url)
    else:
        print("No URL provided.")
