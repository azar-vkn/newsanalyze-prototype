"""
Real Comment Scraper using Selenium
Extracts REAL comments from JavaScript-loaded comment sections
"""

from selenium import webdriver
from selenium.webdriver.common.by import By
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC
from selenium.webdriver.chrome.options import Options
from selenium.common.exceptions import TimeoutException, NoSuchElementException
from typing import List, Dict
from datetime import datetime
import time


class SeleniumCommentScraper:
    """Scrapes comments using Selenium for JavaScript-loaded content"""
    
    def __init__(self, headless=True):
        """Initialize Selenium with Chrome"""
        self.options = Options()
        if headless:
            self.options.add_argument('--headless')
        self.options.add_argument('--no-sandbox')
        self.options.add_argument('--disable-dev-shm-usage')
        self.options.add_argument('--disable-blink-features=AutomationControlled')
        self.options.add_argument('user-agent=Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36')
        
    def scrape_toi_comments(self, url: str) -> List[Dict]:
        """Scrape REAL comments from Times of India using Selenium"""
        comments = []
        driver = None
        
        try:
            print(f"\n🌐 Launching browser to scrape REAL comments...")
            driver = webdriver.Chrome(options=self.options)
            driver.get(url)
            
            print("⏳ Waiting for page to load...")
            time.sleep(3)  # Wait for initial page load
            
            # Scroll down to trigger comment loading
            print("📜 Scrolling to load comments...")
            driver.execute_script("window.scrollTo(0, document.body.scrollHeight);")
            time.sleep(2)
            
            # Try multiple selectors for TOI comments
            selectors = [
                (By.CLASS_NAME, "comment"),
                (By.CLASS_NAME, "cmtbox"),
                (By.CLASS_NAME, "commentbox"),
                (By.CLASS_NAME, "comment-text"),
                (By.CLASS_NAME, "user-comment"),
                (By.XPATH, "//div[contains(@class, 'comment')]"),
                (By.XPATH, "//li[contains(@class, 'comment')]"),
            ]
            
            comment_elements = []
            for by, selector in selectors:
                try:
                    print(f"  🔍 Trying selector: {selector}")
                    elements = driver.find_elements(by, selector)
                    if elements:
                        print(f"    ✓ Found {len(elements)} elements")
                        comment_elements = elements
                        break
                except:
                    continue
            
            if not comment_elements:
                print("  ⚠️  No comment elements found with standard selectors")
                print("  🔍 Trying to find comment section...")
                
                # Try to find comment section/iframe
                try:
                    # Check for iframes (common for third-party comment systems)
                    iframes = driver.find_elements(By.TAG_NAME, "iframe")
                    print(f"  Found {len(iframes)} iframes")
                    
                    for i, iframe in enumerate(iframes):
                        iframe_src = iframe.get_attribute('src') or ''
                        print(f"    Iframe {i+1}: {iframe_src[:100]}")
                        
                        # Check if it's a comment iframe
                        if any(x in iframe_src.lower() for x in ['comment', 'disqus', 'facebook']):
                            print(f"    ✓ Found comment iframe!")
                            driver.switch_to.frame(iframe)
                            time.sleep(2)
                            
                            # Try to find comments inside iframe
                            iframe_selectors = [
                                (By.CLASS_NAME, "comment"),
                                (By.XPATH, "//div[contains(@class, 'comment')]"),
                                (By.XPATH, "//article"),
                            ]
                            
                            for by, sel in iframe_selectors:
                                try:
                                    elements = driver.find_elements(by, sel)
                                    if elements:
                                        comment_elements = elements
                                        print(f"    ✓ Found {len(elements)} comments in iframe!")
                                        break
                                except:
                                    continue
                            
                            if comment_elements:
                                break
                            
                            driver.switch_to.default_content()
                except Exception as e:
                    print(f"  Error checking iframes: {e}")
            
            # Extract comment text
            if comment_elements:
                print(f"\n📝 Extracting {len(comment_elements)} comments...")
                for i, elem in enumerate(comment_elements[:100], 1):  # Limit to 100
                    try:
                        text = elem.text.strip()
                        if text and len(text) > 15:
                            # Try to find author
                            author = "Anonymous"
                            try:
                                author_elem = elem.find_element(By.XPATH, ".//*[contains(@class, 'author') or contains(@class, 'user') or contains(@class, 'name')]")
                                author = author_elem.text.strip() or "Anonymous"
                            except:
                                pass
                            
                            comments.append({
                                'content': text,
                                'author': author,
                                'timestamp': datetime.now()
                            })
                            
                            if i <= 3:  # Show first 3
                                print(f"  Comment {i}: {text[:60]}...")
                    except Exception as e:
                        continue
                
                print(f"\n✅ Successfully extracted {len(comments)} REAL comments!")
            else:
                print("\n❌ Could not find any comment elements")
                print("   This likely means:")
                print("   • Comments are in a complex third-party system")
                print("   • Comments require login to view")
                print("   • The site structure has changed")
            
        except Exception as e:
            print(f"\n❌ Error scraping with Selenium: {str(e)}")
        
        finally:
            if driver:
                driver.quit()
                print("🔒 Browser closed")
        
        return comments
    
    def scrape_comments(self, url: str) -> List[Dict]:
        """Main method to scrape comments based on site"""
        domain = url.lower()
        
        if 'timesofindia.indiatimes.com' in domain:
            return self.scrape_toi_comments(url)
        else:
            print("⚠️  Selenium scraping not configured for this site yet")
            return []


if __name__ == "__main__":
    # Test the scraper
    scraper = SeleniumCommentScraper(headless=False)  # Set to False to see browser
    
    test_url = input("Enter Times of India article URL: ").strip()
    if test_url:
        comments = scraper.scrape_comments(test_url)
        print(f"\n{'='*60}")
        print(f"FINAL RESULT: {len(comments)} comments extracted")
        print(f"{'='*60}")
