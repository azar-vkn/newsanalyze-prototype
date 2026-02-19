from scraper_v2 import ArticleScraperV2
import json
import os

# Optional: Load env if available
try:
    from dotenv import load_dotenv
    load_dotenv()
except:
    pass

def test_scraper():
    print("🧪 Testing Robust Scraper V2")
    print("--------------------------------------------------")
    print(f"🔑 Guardian Key: {'Set' if os.environ.get('GUARDIAN_API_KEY') else 'Not Set (Using Default)'}")
    print("--------------------------------------------------")
    
    scraper = ArticleScraperV2()
    
    while True:
        url = input("\nEnter article URL (or 'q' to quit): ").strip()
        if url.lower() == 'q':
            break
        if not url:
            continue

        try:
            print("\n" + "="*50)
            result = scraper.scrape_article(url)
            print("="*50)
            
            print("\n📊 FINAL RESULTS:")
            print(f"Title:   {result.get('title')}")
            print(f"Count:   {result.get('comment_count')}")
            print(f"Message: {result.get('message')}")
            
            comments = result.get('comments', [])
            if comments:
                print(f"\n📝 Top 3 Comments:")
                for i, c in enumerate(comments[:3], 1):
                    content = c.get('content', '')[:100].replace('\n', ' ')
                    print(f" {i}. [{c.get('author')}] {content}...")
            else:
                 print("\n(No comments to display)")

        except Exception as e:
            print(f"\n❌ Error during test: {e}")

if __name__ == "__main__":
    test_scraper()
