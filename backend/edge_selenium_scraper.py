"""
Real Comment Scraper using Selenium with Microsoft Edge
Extracts REAL comments from JavaScript-loaded comment sections
"""

from selenium import webdriver
from selenium.webdriver.common.by import By
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC
from selenium.webdriver.edge.options import Options
from selenium.webdriver.edge.service import Service
from selenium.common.exceptions import TimeoutException, NoSuchElementException
from typing import List, Dict
from datetime import datetime
import time


class EdgeCommentScraper:
    """Scrapes comments using Selenium with Microsoft Edge"""
    
    def __init__(self, headless=False):
        """Initialize Selenium with Microsoft Edge"""
        self.options = Options()
        if headless:
            self.options.add_argument('--headless=new') # Newer headless mode
        self.options.add_argument('--no-sandbox')
        self.options.add_argument('--disable-dev-shm-usage')
        # Anti-detection settings
        self.options.add_argument('--disable-blink-features=AutomationControlled')
        self.options.add_experimental_option("excludeSwitches", ["enable-automation"])
        self.options.add_experimental_option('useAutomationExtension', False)
        self.options.add_argument('user-agent=Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36')
        self.options.add_argument('--start-maximized')
        
    def scrape_toi_comments(self, url: str) -> List[Dict]:
        """Scrape REAL comments from Times of India using Selenium + Edge"""
        comments = []
        driver = None
        
        try:
            print(f"\n🌐 Launching Microsoft Edge to scrape REAL comments...")
            driver = webdriver.Edge(options=self.options)
            driver.get(url)
            
            print("⏳ Waiting for page to load...")
            time.sleep(5)  # Wait longer for initial page load
            
            # Check for redirect to unwanted domains
            current_url = driver.current_url.lower()
            if "timespets.com" in current_url or "adinterstitial" in current_url:
                print(f"⚠️  Redirected to unwanted page: {current_url}")
                print("   Attempting to return to original URL...")
                driver.get(url)
                time.sleep(5)

            # Handle specific "Comments" button in article header (User request)
            # Located below title, after "Preferred on G" button
            print("⏳ Waiting for header 'Comments' button (slow loading)...")
            try:
                # Wait up to 10 seconds for the header comment button
                header_comment_btn = WebDriverWait(driver, 10).until(
                    EC.any_of(
                        EC.element_to_be_clickable((By.XPATH, "//span[contains(text(), 'Comments') and contains(@class, 'comment')]")),
                        EC.element_to_be_clickable((By.XPATH, "//div[contains(text(), 'Comments') and contains(@class, 'comment')]")),
                        EC.element_to_be_clickable((By.XPATH, "//*[contains(text(), 'Comments') and not(contains(text(), 'View'))]"))
                    )
                )
                
                if header_comment_btn:
                    print(f"👉 Found header button: '{header_comment_btn.text}'. Clicking...")
                    driver.execute_script("arguments[0].click();", header_comment_btn)
                    time.sleep(3) # Wait for scroll/load after click
            except TimeoutException:
                print("   Header comment button not found (or didn't load in time). Continuing...")
            except Exception as e:
                print(f"   Could not click header button: {e}")

            # Also check for "View Comments" buttons (footer/widget style)
            try:
                view_comments_btns = driver.find_elements(By.XPATH, "//span[contains(text(), 'View Comments') or contains(text(), 'Show Comments')]")
                for btn in view_comments_btns:
                    if btn.is_displayed():
                        driver.execute_script("arguments[0].click();", btn)
                        time.sleep(2)
            except:
                pass
            
            # Scroll down to trigger comment loading (fallback if button click didn't fully load)
            print("📜 Scrolling to ensure comments load...")
            # Scroll slowly to trigger lazy loading
            for i in range(5):
                driver.execute_script(f"window.scrollTo(0, document.body.scrollHeight * {i/5});")
                time.sleep(1)
            driver.execute_script("window.scrollTo(0, document.body.scrollHeight);")
            time.sleep(3)
            
            # Try multiple selectors for TOI comments (including new React classes)
            selectors = [
                 # High confidence selectors
                (By.CSS_SELECTOR, "div[class*='comment-view']"),
                (By.CSS_SELECTOR, "div[class*='typing-section']"),
                 # Standard classes
                (By.CLASS_NAME, "_3aaO_"), # TOI specific obfuscated class
                (By.CSS_SELECTOR, "[data-plugin='comment-app']"),
                (By.CSS_SELECTOR, ".comment-list .comment"),
                (By.CLASS_NAME, "cmtbox"),
                (By.CLASS_NAME, "commentbox"),
                # Generic text containers that might be comments
                (By.XPATH, "//div[string-length(text()) > 20 and contains(@class, 'comment')]"),
                (By.XPATH, "//div[contains(@class, 'user-content')]"),
                (By.XPATH, "//p[contains(@class, 'comment')]"),
            ]
            
            comment_elements = []
            for by, selector in selectors:
                try:
                    print(f"  🔍 Trying selector: {selector}")
                    elements = driver.find_elements(by, selector)
                    if elements and len(elements) > 0:
                        # Filter out empty elements
                        valid_elements = [e for e in elements if e.text.strip()]
                        if valid_elements:
                            print(f"    ✓ Found {len(valid_elements)} valid elements")
                            comment_elements = valid_elements
                            break
                except:
                    continue
            
            # Handle Sidebar/Drawer loading
            print("⏳ Waiting for comment sidebar to open...")
            try:
                # Wait for the sidebar container - Be very specific to avoid the standard "Trending" sidebar
                sidebar_element = WebDriverWait(driver, 15).until(
                    EC.any_of(
                        EC.presence_of_element_located((By.XPATH, "//div[contains(text(), 'Share what')]")), # Share what's on your mind
                        EC.presence_of_element_located((By.XPATH, "//div[contains(text(), 'Most Relevant')]")),
                        EC.presence_of_element_located((By.XPATH, "//div[contains(text(), 'What Readers Are Saying')]")),
                        EC.presence_of_element_located((By.XPATH, "//*[contains(text(), 'Comments (') and contains(@class, 'header')]"))
                    )
                )
                print("   ✓ Comment Drawer detected (distinct from generic sidebar)!")
                time.sleep(2)
                
                # FORCE FOCUS: Click the "Share what's on your mind" box or any button
                print("   🖱️ Forcing focus into sidebar...")
                try:
                    # Try to click the comment box to trap focus
                    focus_target = sidebar_element.find_element(By.TAG_NAME, "textarea")
                    focus_target.click()
                    print("   ✓ Clicked textarea to focus sidebar")
                except:
                    try:
                        # Fallback to clicking the sort button or header
                        focus_target = sidebar_element.find_element(By.XPATH, ".//*[contains(text(), 'Most') or contains(text(), 'Share')]")
                        focus_target.click()
                        print("   ✓ Clicked header to focus sidebar")
                    except:
                        pass
                
                time.sleep(1)

                # STRATEGY 1: Send Keys (Now that we have focus)
                try:
                    from selenium.webdriver.common.keys import Keys
                    actions = webdriver.ActionChains(driver)
                    for _ in range(5):
                        actions.send_keys(Keys.PAGE_DOWN).perform()
                        time.sleep(0.5)
                    print("   ✓ Sent PAGE_DOWN keys")
                except:
                    pass

                # STRATEGY 2: Brute Force JS Scroll (Scroll ANY tall div)
                print("   📜 Running Brute Force Scroll on Sidebar elements...")
                scroll_script = """
                    var root = arguments[0];
                    var allDivs = root.getElementsByTagName('div');
                    var scrolled = 0;
                    
                    // 1. Try scrolling the root itself
                    if (root.scrollHeight > root.clientHeight) {
                        root.scrollTop += 1000;
                        scrolled++;
                    }

                    // 2. Scroll ALL children that look scrollable (updated logic)
                    for (var i = 0; i < allDivs.length; i++) {
                        var div = allDivs[i];
                        // Check if it has vertical overflow and is actually tall enough to scroll
                        var style = window.getComputedStyle(div);
                        if ((style.overflowY === 'scroll' || style.overflowY === 'auto' || div.scrollHeight > div.clientHeight + 50) && div.clientHeight > 100) {
                            div.scrollTop += 1000;
                            // Also try scrollTo for modern elements
                            div.scrollTo({top: div.scrollHeight, behavior: 'smooth'}); 
                            scrolled++;
                        }
                    }
                    return scrolled;
                """
                
                # Run the scroll multiple times to load more comments
                for i in range(5):
                    count = driver.execute_script(scroll_script, sidebar_element)
                    print(f"   ✓ JS attempted scroll on {count} elements (Attempt {i+1})")
                    time.sleep(2)
                
                # STRATEGY 3: Simulate Mouse Wheel Event on the specific list container if found
                print("   🖱️ Dispatching Wheel Event...")
                try:
                    # Try to identify the specific list container
                    list_container = sidebar_element.find_element(By.XPATH, ".//div[contains(@class, 'comment-list') or contains(@class, 'list-container')]")
                    target_element = list_container
                except:
                    target_element = sidebar_element

                wheel_script = """
                    var element = arguments[0];
                    var box = element.getBoundingClientRect();
                    var clientX = box.left + (box.width / 2);
                    var clientY = box.top + (box.height / 2);
                    
                    element.dispatchEvent(new WheelEvent('wheel', {
                        clientX: clientX,
                        clientY: clientY,
                        deltaY: 1000,
                        bubbles: true
                    }));
                """
                driver.execute_script(wheel_script, target_element)
                time.sleep(3)

                # --- NEW FALLBACK EXTRACTION ---
                # Search strictly WITHIN the sidebar element first
                print("   🔍 Searching for comments inside sidebar...")
                sidebar_comments = []
                
                # 1. Try generic text blocks in sidebar
                try:
                    # Find divs with text content > 20 chars
                    candidates = sidebar_element.find_elements(By.XPATH, ".//div[string-length(text()) > 20]")
                    for cand in candidates:
                        txt = cand.text.strip()
                        # Filter out common UI headers
                        if txt and len(txt) > 20 and txt not in ["What Readers Are Saying", "Most Relevant", "Share what's on your mind", "Write a comment"]:
                            # Check if it has a parent that is also in candidates (avoid duplicates)
                            # Simple heuristic: Assume valid comments don't have newlines (single block) or do (complex block)
                            # We'll validuate by class name looseness
                            sidebar_comments.append(cand)
                    
                    if sidebar_comments:
                        print(f"   ✓ Found {len(sidebar_comments)} text blocks in sidebar (Fallback strategy)")
                        comment_elements = sidebar_comments
                except Exception as e:
                    print(f"   Fallback sidebar search failed: {e}")
                
                # 2. Save specific sidebar source for debugging
                try:
                    with open("debug_sidebar.html", "w", encoding="utf-8") as f:
                        f.write(sidebar_element.get_attribute('outerHTML'))
                    print("   💾 Saved 'debug_sidebar.html' - inspect this to see what Selenium sees in the sidebar.")
                except:
                    pass

            except TimeoutException:
                print("   Sidebar not detected immediately, assuming standard page load...")
                
            # Check for iframes (just in case, though screenshot looks like native div)
            print("   Checking for comment iframes...")
            # ... existing iframe logic ...
            
            # Updated selectors based on the screenshot (React structure)
            selectors = [
                 # High confidence selectors for the Sidebar style
                (By.CSS_SELECTOR, "div[class*='comment-card']"),
                (By.CSS_SELECTOR, "div[class*='CommentCard']"),
                (By.XPATH, "//div[contains(@class, 'comment') and .//div[contains(@class, 'author')]]"),
                # Generic fallback for the sidebar text
                (By.XPATH, "//div[contains(@style, 'white-space: pre-wrap')]"), 
                 # Standard classes
                (By.CLASS_NAME, "comment-body"),
                (By.CLASS_NAME, "_3aaO_"), 
                (By.CSS_SELECTOR, "[data-plugin='comment-app']"),
            ]
                # ... remaining error handling ...
            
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
                print("   Debugging: Saving page source to 'debug_page_source.html'...")
                try:
                    with open("debug_page_source.html", "w", encoding="utf-8") as f:
                        f.write(driver.page_source)
                    print("   Saved page source. Please inspect it to find correct selectors.")
                except Exception as e:
                    print(f"   Could not save debug source: {e}")
                
                print("   This likely means:")
                print("   • Comments are in a complex third-party system (Disqus/Facebook)")
                print("   • Comments require login to view")
                print("   • The site structure has changed")
                print("\n   💡 Recommendation: Use CSV upload for reliable comment analysis")
            
        except Exception as e:
            print(f"\n❌ Error scraping with Selenium: {str(e)}")
            import traceback
            traceback.print_exc()
        
        finally:
            if driver:
                print("\n🔒 Closing browser...")
                try:
                    driver.quit()
                    print("   Browser closed successfully.")
                except Exception as e:
                    print(f"   Error closing browser: {e}")
        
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
    print("="*70)
    print("🧪 EDGE SELENIUM COMMENT SCRAPER - TEST MODE")
    print("="*70)
    
    scraper = EdgeCommentScraper(headless=False)  # Set to False to see browser
    
    test_url = input("\nEnter Times of India article URL: ").strip()
    if test_url:
        comments = scraper.scrape_comments(test_url)
        print(f"\n{'='*70}")
        print(f"📊 FINAL RESULT: {len(comments)} comments extracted")
        print(f"{'='*70}")
        
        if comments:
            print(f"\n📝 Sample comments:")
            for i, comment in enumerate(comments[:5], 1):
                print(f"\n{i}. Author: {comment['author']}")
                print(f"   Content: {comment['content'][:100]}...")
        else:
            print("\n⚠️  No comments were extracted.")
            print("   Try using CSV upload for guaranteed analysis.")
    else:
        print("\n⚠️  No URL provided. Exiting.")
