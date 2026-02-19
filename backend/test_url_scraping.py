"""
Test Script for URL Scraping
This script helps debug comment extraction issues
"""

from scraper_improved import ArticleScraper

def test_scrape(url):
    """Test scraping a specific URL"""
    print("\n" + "="*70)
    print("🧪 TESTING URL SCRAPER")
    print("="*70)
    
    scraper = ArticleScraper()
    
    try:
        result = scraper.scrape_article(url)
        
        print("\n" + "="*70)
        print("📋 SCRAPING RESULTS")
        print("="*70)
        print(f"\n📰 Article Information:")
        print(f"   Title: {result['article']['title']}")
        print(f"   Category: {result['article']['category']}")
        print(f"   URL: {result['article']['url']}")
        
        print(f"\n💬 Comments Found: {result['total_comments']}")
        
        if result['comments']:
            print(f"\n📝 Sample Comments (first 3):")
            for i, comment in enumerate(result['comments'][:3], 1):
                print(f"\n   Comment {i}:")
                print(f"   Author: {comment['author']}")
                print(f"   Content: {comment['content'][:100]}...")
        else:
            print("\n⚠️  No comments were extracted from this URL")
            print("\n💡 Troubleshooting Tips:")
            print("   1. Check if the article page actually has visible comments")
            print("   2. Try a different news article URL")
            print("   3. Use the CSV upload feature for guaranteed analysis")
        
        print("\n" + "="*70)
        
        return result
        
    except Exception as e:
        print(f"\n❌ ERROR: {str(e)}")
        print("\n" + "="*70)
        return None


if __name__ == "__main__":
    # Test with a sample URL
    # Replace this with the actual URL you're trying to scrape
    
    print("\n🔧 URL Scraper Debugging Tool")
    print("="*70)
    
    # Get URL from user
    test_url = input("\nEnter the news article URL to test: ").strip()
    
    if test_url:
        test_scrape(test_url)
    else:
        print("\n⚠️  No URL provided. Exiting.")
        print("\nExample URLs to try:")
        print("  • https://www.ndtv.com/india-news/...")
        print("  • https://www.thehindu.com/news/...")
        print("  • https://www.bbc.com/news/...")
