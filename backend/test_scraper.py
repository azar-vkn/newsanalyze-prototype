"""
Test script to debug URL scraping
"""

from scraper import ArticleScraper

# Test URL (replace with your actual NDTV URL)
test_url = input("Paste your NDTV URL here: ")

print("\n" + "="*60)
print("TESTING URL SCRAPING")
print("="*60)

scraper = ArticleScraper()

try:
    result = scraper.scrape_article(test_url)
    
    print("\n" + "="*60)
    print("SUCCESS!")
    print("="*60)
    print(f"\nArticle Title: {result['article']['title']}")
    print(f"Category: {result['article']['category']}")
    print(f"Total Comments: {result['total_comments']}")
    print(f"\nFirst 3 comments:")
    for i, comment in enumerate(result['comments'][:3], 1):
        print(f"\n{i}. {comment['author']}: {comment['content'][:100]}...")
    
except Exception as e:
    print("\n" + "="*60)
    print("ERROR!")
    print("="*60)
    print(f"\nError message: {str(e)}")
    print("\nPlease check the detailed logs above to see where it failed.")
