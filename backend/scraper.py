"""
Article Scraper Module
Extracts article content and comments from news websites
Enhanced with Selenium for JavaScript-loaded comments
"""

import requests
from bs4 import BeautifulSoup
from newspaper import Article, Config
from typing import Dict, List, Optional
import re
from datetime import datetime
from urllib.parse import urlparse
from fake_useragent import UserAgent
try:
    from edge_selenium_scraper import EdgeCommentScraper
except ImportError:
    EdgeCommentScraper = None



class ArticleScraper:
    """Scrapes news articles and comments from various news websites"""
    
    SUPPORTED_DOMAINS = {
        'ndtv.com': 'NDTV',
        'thehindu.com': 'The Hindu',
        'timesofindia.indiatimes.com': 'Times of India',
        'cnn.com': 'CNN',
        'bbc.com': 'BBC',
        'theguardian.com': 'The Guardian',
        'androidpolice.com': 'Android Police'
    }
    
    def __init__(self):
        try:
            self.ua = UserAgent()
            self.user_agent = self.ua.chrome
        except:
            self.user_agent = 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36'
            
        self.headers = {
            'User-Agent': self.user_agent,
            'Accept': 'text/html,application/xhtml+xml,application/xml;q=0.9,image/avif,image/webp,image/apng,*/*;q=0.8,application/signed-exchange;v=b3;q=0.7',
            'Accept-Language': 'en-US,en;q=0.9',
            'Accept-Encoding': 'gzip, deflate, br',
            'Referer': 'https://www.google.com/',
            'Upgrade-Insecure-Requests': '1',
            'Sec-Fetch-Dest': 'document',
            'Sec-Fetch-Mode': 'navigate',
            'Sec-Fetch-Site': 'cross-site',
            'Sec-Fetch-User': '?1',
            'Cache-Control': 'max-age=0',
        }

    
    def is_supported_url(self, url: str) -> bool:
        """Check if the URL is from a supported news site"""
        try:
            domain = urlparse(url).netloc.lower()
            # Remove www. prefix
            domain = domain.replace('www.', '')
            return any(supported in domain for supported in self.SUPPORTED_DOMAINS.keys())
        except:
            return False
    
    def get_site_name(self, url: str) -> str:
        """Get the name of the news site"""
        try:
            domain = urlparse(url).netloc.lower().replace('www.', '')
            for supported_domain, name in self.SUPPORTED_DOMAINS.items():
                if supported_domain in domain:
                    return name
            return "Unknown"
        except:
            return "Unknown"
    
    def clean_text(self, text: str) -> str:
        """Clean and normalize text"""
        if not text:
            return ""
        
        # Remove extra whitespace
        text = re.sub(r'\s+', ' ', text)
        # Remove special characters but keep basic punctuation
        text = re.sub(r'[^\w\s.,!?;:\'-]', '', text)
        # Strip leading/trailing whitespace
        text = text.strip()
        return text
    
    def extract_article_content(self, url: str) -> Dict:
        """
        Extract article content using newspaper3k
        Returns: Dict with title, text, authors, publish_date
        """
        try:
            print(f"Extracting article content from: {url}")
            
            # Configure newspaper with custom user agent
            config = Config()
            config.browser_user_agent = self.user_agent
            config.request_timeout = 15
            
            article = Article(url, config=config)
            
            print("Downloading article...")
            article.download()
            
            print("Parsing article...")
            article.parse()
            
            title = self.clean_text(article.title) if article.title else "Untitled Article"
            text = self.clean_text(article.text) if article.text else ""
            
            print(f"Extracted title: {title[:50]}...")
            print(f"Extracted text length: {len(text)} characters")
            
            return {
                'title': title,
                'text': text,
                'authors': article.authors if article.authors else [],
                'publish_date': article.publish_date,
                'top_image': article.top_image if hasattr(article, 'top_image') else None,
                'url': url,
                'html': article.html
            }
        except Exception as e:
            print(f"Error extracting article: {str(e)}")
            # Return minimal data and fetch HTML separately if needed (or fail)
            return {
                'title': 'Article from ' + self.get_site_name(url),
                'text': '',
                'authors': [],
                'publish_date': None,
                'top_image': None,
                'url': url,
                'html': ''
            }

    
    def extract_comments_generic(self, soup: BeautifulSoup) -> List[Dict]:
        """
        Generic comment extraction - looks for common comment patterns
        """
        comments = []
        
        # Common comment selectors
        comment_selectors = [
            {'class': 'comment'},
            {'class': 'comment-body'},
            {'class': 'comment-content'},
            {'class': 'user-comment'},
            {'class': 'reader-comment'},
            {'id': re.compile(r'comment-\d+')},
        ]
        
        for selector in comment_selectors:
            comment_elements = soup.find_all('div', selector)
            if comment_elements:
                for elem in comment_elements[:50]:  # Limit to 50 comments
                    text = elem.get_text(strip=True)
                    if text and len(text) > 10:  # Minimum comment length
                        # Try to find author
                        author_elem = elem.find(['span', 'div', 'p'], class_=re.compile(r'author|user|name'))
                        author = author_elem.get_text(strip=True) if author_elem else "Anonymous"
                        
                        comments.append({
                            'content': self.clean_text(text),
                            'author': self.clean_text(author),
                            'timestamp': datetime.now()
                        })
                
                if comments:
                    break  # Found comments, stop searching
        
        return comments
    
    def detect_comment_system(self, soup: BeautifulSoup, html_content: str) -> Optional[str]:
        """Detect if a third-party comment system is used"""
        html_lower = html_content.lower()
        
        system = None
        if 'disqus.com/embed.js' in html_lower or 'disqus_thread' in html_lower:
            system = 'disqus'
        elif 'spot.im/embed' in html_lower or 'spot-im-' in html_lower:
            system = 'spotim'
        elif 'vuukle.com' in html_lower or 'vuukle-config' in html_lower:
            system = 'vuukle'
        elif 'coral.sk' in html_lower or 'coral-talk' in html_lower:
            system = 'coral'
        elif 'facebook.com/plugins/comments' in html_lower:
            system = 'facebook'
            
        if system:
            print(f"  🔍 Detected Comment System: {system.upper()}")
        else:
            print("  🔍 No known third-party comment system detected.")
            
        return system

    def extract_comments_disqus(self, soup: BeautifulSoup, url: str) -> List[Dict]:
        """
        Attempt to extract Disqus comments via their public widget API.
        """
        print("\n  --- DISQUS EXTRACTION ---")
        comments = []
        
        try:
            # 1. Find the Disqus Shortname
            shortname = None
            
            # Pattern 1: disqus_shortname = 'example'
            match = re.search(r'disqus_shortname\s*=\s*[\'"]([^\'"]+)[\'"]', str(soup))
            if match: shortname = match.group(1)
            
            # Pattern 2: data-disqus-shortname="example" (less common but possible)
            if not shortname:
                elem = soup.find(attrs={"data-disqus-shortname": True})
                if elem: shortname = elem['data-disqus-shortname']

            # Pattern 3: embed.js src
            if not shortname:
                match = re.search(r'//([\w-]+)\.disqus\.com/embed\.js', str(soup))
                if match: shortname = match.group(1)

            if not shortname:
                print("  ❌ FATAL: Could not identify Disqus shortname.")
                return []

            print(f"  ✓ Shortname: {shortname}")

            # 2. Get Thread ID
            api_key = 'E8Uh5l5fHZ6gD8U3KycjAIAk46f68Zw7C6eW8WSjZvCLXebZ7p0r1yrYDrLzm1fit'
            thread_id = None
            
            # Strategy A: Lookup by URL
            print(f"  🔍 Looking up thread via URL: {url}")
            thread_url = "https://disqus.com/api/3.0/threads/list.json"
            params = {
                'api_key': api_key,
                'forum': shortname,
                'thread:link': url,
                'limit': 1
            }
            try:
                resp = requests.get(thread_url, params=params, headers=self.headers)
                print(f"  → URL Lookup Status: {resp.status_code}")
                if resp.status_code == 200:
                    data = resp.json()
                    if data.get('response'):
                        thread_id = data['response'][0]['id']
                        print(f"  ✓ Found Thread ID (via URL): {thread_id}")
            except Exception as e:
                print(f"  ⚠ URL lookup failed: {e}")

            # Strategy B: Lookup by Identifier (if A failed)
            if not thread_id:
                # Try to find disqus_identifier
                match = re.search(r'disqus_identifier\s*=\s*[\'"]([^\'"]+)[\'"]', str(soup))
                if match:
                    identifier = match.group(1)
                    print(f"  🔍 Found identifier: {identifier}. Retrying lookup...")
                    params = {
                        'api_key': api_key,
                        'forum': shortname,
                        'thread:ident': identifier,
                        'limit': 1
                    }
                    try:
                        resp = requests.get(thread_url, params=params, headers=self.headers)
                        print(f"  → Ident Lookup Status: {resp.status_code}")
                        if resp.status_code == 200:
                            data = resp.json()
                            if data.get('response'):
                                thread_id = data['response'][0]['id']
                                print(f"  ✓ Found Thread ID (via Ident): {thread_id}")
                    except: pass

            if not thread_id:
                print("  ❌ FATAL: Could not resolve Thread ID from URL or Identifier.")
                return []

            # 3. Fetch Posts
            posts_url = "https://disqus.com/api/3.0/threads/listPosts.json"
            posts_params = {
                'api_key': api_key,
                'thread': thread_id,
                'limit': 100,
                'order': 'popular'
            }
            
            print(f"  🚀 Fetching comments from: {posts_url}")
            posts_resp = requests.get(posts_url, params=posts_params, headers=self.headers)
            print(f"  → Posts API Status: {posts_resp.status_code}")
            
            if posts_resp.status_code != 200:
                print(f"  ❌ API Error Body: {posts_resp.text[:200]}")
                return []
                
            posts_data = posts_resp.json()
            raw_posts = posts_data.get('response', [])
            print(f"  ✓ Raw posts received: {len(raw_posts)}")
            
            for post in raw_posts:
                # Include replies (Disqus returns flat list usually, structure preserved via parent field if needed)
                # We just flatten them for analysis
                comments.append({
                    'content': self.clean_text(post.get('raw_message', '')),
                    'author': post.get('author', {}).get('name', 'Anonymous'),
                    'timestamp': post.get('createdAt', datetime.now().isoformat()),
                    'likes': post.get('likes', 0),
                    'dislikes': post.get('dislikes', 0)
                })
                
        except Exception as e:
            print(f"  ❌ Disqus Error: {str(e)}")
            
        return comments

    def extract_comments_ndtv(self, soup: BeautifulSoup) -> List[Dict]:
        """Extract comments from NDTV articles"""
        comments = []
        # NDTV-specific selectors
        comment_elements = soup.find_all('div', class_='comment-text')
        
        for elem in comment_elements[:50]:
            text = elem.get_text(strip=True)
            if text:
                comments.append({
                    'content': self.clean_text(text),
                    'author': 'NDTV Reader',
                    'timestamp': datetime.now()
                })
        
        return comments
    
    def extract_comments_thehindu(self, soup: BeautifulSoup) -> List[Dict]:
        """Extract comments from The Hindu articles"""
        comments = []
        # The Hindu-specific selectors
        comment_elements = soup.find_all('div', class_='comment')
        
        for elem in comment_elements[:50]:
            text = elem.get_text(strip=True)
            if text:
                comments.append({
                    'content': self.clean_text(text),
                    'author': 'Hindu Reader',
                    'timestamp': datetime.now()
                })
        
        return comments
    
    def extract_comments_toi(self, soup: BeautifulSoup, url: str = None) -> List[Dict]:
        """Extract comments from Times of India articles"""
        comments = []
        
        # Fallback to basic scraping
        print("  🔍 Using Times of India basic selectors...")
        
        # TOI-specific selectors (they use various comment systems)
        selectors = [
            ('div', {'class': 'comment'}),
            ('div', {'class': 'cmtbox'}),
            ('div', {'class': 'commentbox'}),
            ('li', {'class': 'comment'}),
        ]
        
        for tag, selector in selectors:
            comment_elements = soup.find_all(tag, selector)
            if comment_elements:
                for elem in comment_elements[:50]:
                    text = elem.get_text(strip=True)
                    if text and len(text) > 15:
                        comments.append({
                            'content': self.clean_text(text),
                            'author': 'TOI Reader',
                            'timestamp': datetime.now()
                        })
                if comments:
                    break
        
        print(f"      → Found {len(comments)} TOI comments")
        return comments
    
    def extract_comments_spotim(self, soup: BeautifulSoup, url: str) -> List[Dict]:
        """
        Extract comments using OpenWeb (Spot.IM) API.
        """
        print("\n  --- OPENWEB (SPOT.IM) EXTRACTION ---")
        comments = []
        
        try:
            # 1. Extract IDs
            spot_id = None
            post_id = None
            
            # Spot ID candidates
            spot_candidates = [
                r'spot\.im/spot/([a-zA-Z0-9]+)',
                r'data-spot-id=["\']?([a-zA-Z0-9]+)',
            ]
            for pattern in spot_candidates:
                match = re.search(pattern, str(soup))
                if match:
                    spot_id = match.group(1)
                    break
            
            # Post ID candidates
            post_candidates = [
                r'data-post-id=["\']?([^"\']+)["\']',
                r'postId["\']?\s*:\s*["\']?([^"\',\s]+)',
                r'articleId["\']?\s*:\s*["\']?([^"\',\s]+)', # generic
                r'"id":"([^"]+)","type":"post"' # JSON config often seen
            ]
            for pattern in post_candidates:
                match = re.search(pattern, str(soup))
                if match:
                    post_id = match.group(1)
                    break
            
            print(f"  ✓ Extracted IDs -- Spot: {spot_id}, Post: {post_id}")
            
            if not spot_id or not post_id:
                print("  ❌ FATAL: Missing Spot ID or Post ID.")
                return []

            # 2. Fetch Conversation
            # Note: Newer OpenWeb sometimes uses a POST request or different endpoint.
            # We try the standard GET first.
            api_url = "https://api-2.0.spot.im/v1/conversation"
            params = {
                "spot_id": spot_id,
                "post_id": post_id,
                "count": 50,
                "sort_by": "best"
            }
            
            print(f"  🚀 Requesting: {api_url}")
            resp = requests.get(api_url, params=params, headers=self.headers)
            print(f"  → Status: {resp.status_code}")
            
            if resp.status_code != 200:
                print(f"  ❌ Retry: Attempting POST method...")
                # Fallback: POST to different endpoint occasionally used
                post_url = f"https://api-2.0.spot.im/v1/conversation/{post_id}/load"
                # This often requires specific payloads which are hard to guess genericallly.
                # Let's try just logging the failure body first.
                print(f"  ❌ API Body: {resp.text[:200]}")
                return []
                
            data = resp.json()
            
            # 3. Parse Items
            # OpenWeb returns a tree or list. We need to handle nested 'replies'.
            raw_comments = data.get('comments', [])
            print(f"  ✓ Raw comments found in root: {len(raw_comments)}")
            
            def process_spot_comment(c_obj):
                # Helper to extract and recurse
                text = ""
                if isinstance(c_obj.get('content'), list):
                     for b in c_obj['content']:
                         if 'text' in b: text += b['text'] + " "
                elif 'text' in c_obj:
                    text = c_obj['text']
                
                auth = c_obj.get('user_data', {}).get('display_name') or c_obj.get('user', {}).get('display_name') or "Anonymous"
                
                comments.append({
                    'content': self.clean_text(text),
                    'author': self.clean_text(auth),
                    'timestamp': datetime.fromtimestamp(c_obj.get('date', datetime.now().timestamp())),
                    'likes': c_obj.get('likes', 0)
                })
                
                # Check for replies
                replies = c_obj.get('replies', [])
                if replies:
                    for r in replies:
                        process_spot_comment(r)

            for c in raw_comments:
                process_spot_comment(c)
                
        except Exception as e:
            print(f"  ❌ Spot.IM Error: {e}")
            
        return comments

    def extract_comments_vuukle(self, soup: BeautifulSoup, url: str) -> List[Dict]:
        """
        Extract comments using Vuukle API.
        """
        print("\n  --- VUUKLE EXTRACTION ---")
        comments = []
        
        try:
            api_key = None
            article_id = None
            host = urlparse(url).netloc.replace("www.", "")
            
            # Extract Keys
            candidates_key = [
                r'apiKey["\']?\s*:\s*["\']?([^"\',\s]+)',
                r'data-api-key=["\']?([^"\']+)["\']'
            ]
            for p in candidates_key:
                m = re.search(p, str(soup))
                if m: 
                    api_key = m.group(1)
                    break
                    
            candidates_id = [
                r'articleId["\']?\s*:\s*["\']?([^"\',\s]+)',
                r'data-article-id=["\']?([^"\']+)["\']'
            ]
            for p in candidates_id:
                m = re.search(p, str(soup))
                if m:
                    article_id = m.group(1)
                    break
            
            print(f"  ✓ Keys -- API: {api_key}, Article: {article_id}, Host: {host}")
            
            if not api_key or not article_id:
                return []
                
            # API Call
            api_url = "https://api.vuukle.com/api/v1/comments"
            params = {
                "apiKey": api_key,
                "articleId": article_id,
                "host": host,
                "start": 0,
                "count": 50,
                "sort": "popular"
            }
            
            print(f"  🚀 Requesting: {api_url}")
            resp = requests.get(api_url, params=params, headers={"Referer": url, "User-Agent": self.user_agent})
            print(f"  → Status: {resp.status_code}")
            
            if resp.status_code == 200:
                data = resp.json()
                for c in data.get('data', []):
                    comments.append({
                        'content': self.clean_text(c.get('comment', '')),
                        'author': self.clean_text(c.get('name', 'Anonymous')),
                        'timestamp': datetime.fromtimestamp(c.get('ts', datetime.now().timestamp())),
                        'likes': c.get('sc', 0)
                    })
                    # Replies in Vuukle are often loaded separately or nested? 
                    # Usually 'replies' count is there, but data might be flat or nested.
                    # Basic extraction covers top level for now.
            else:
                 print(f"  ❌ API Body: {resp.text[:200]}")
                 
        except Exception as e:
            print(f"  ❌ Vuukle Error: {e}")
            
        return comments

    def extract_comments(self, url: str, html_content: str) -> List[Dict]:
        """
        Main extraction method that routes to specific system handlers
        """
        soup = BeautifulSoup(html_content, 'lxml')
        
        # 1. Detect standard comment systems first
        system = self.detect_comment_system(soup, html_content)
        
        if system == 'disqus':
            return self.extract_comments_disqus(soup, url)
            
        if system == 'spotim':
            return self.extract_comments_spotim(soup, url)
            
        if system == 'vuukle':
            return self.extract_comments_vuukle(soup, url)
            
        if system == 'coral':
            print("  ⚠ Coral detected. Basic scraping might not work without instance details.")
             # Fallthrough to generic locally
        
        # 2. Site Specific / Generic Fallbacks
        print("  🔍 Falling back to Static HTML Parsing...")
        domain = urlparse(url).netloc.lower().replace('www.', '')
        
        if 'ndtv.com' in domain:
            return self.extract_comments_ndtv(soup)
        elif 'thehindu.com' in domain:
            return self.extract_comments_thehindu(soup)
        elif 'timesofindia.indiatimes.com' in domain:
            return self.extract_comments_toi(soup) # Basic scrape only
            
        # 3. Fallback to generic text extraction
        return self.extract_comments_generic(soup)

    def scrape_article(self, url: str) -> Dict:
        """
        Main method to scrape article and inputs for analysis
        """
        print(f"\n=== Starting article scrape ===")
        print(f"URL: {url}")
        
        print(f"✓ URL Processing - Site: {self.get_site_name(url)}")
        
        try:
            # Extract article content
            print("\n1. Extracting article content...")
            article_data = self.extract_article_content(url)
            print(f"✓ Article extracted: {article_data['title'][:50]}...")
            
            html_content = article_data.get('html', '')
            if not html_content:
                # If HTML missing, only then fetch
                print("\n2. Fetching HTML (Fallback)...")
                response = requests.get(url, headers=self.headers, timeout=15)
                response.raise_for_status()
                html_content = response.text
            else:
                print("\n2. Using validated HTML from content extractor")
            
            # Extract comments
            print("\n3. Extracting comments via API/Scraper...")
            comments = self.extract_comments(url, html_content)
            
            if comments:
                print(f"✓ Found {len(comments)} real comments")
            if not comments:
                print("ℹ No publicly accessible comments found via static scraping.")
                

            
            result = {
                'article': {
                    'title': article_data['title'],
                    'url': url,
                    'category': self.get_site_name(url),
                    'publish_time': article_data['publish_date'] or datetime.now(),
                    'text': article_data['text'][:500] if article_data['text'] else ""
                },
                'comments': comments,
                'total_comments': len(comments),
                'has_comments': len(comments) > 0,
                'message': "Comments loaded successfully" if comments else "Comments for this article are not publicly accessible or require authentication."
            }
            
            return result
            
        except Exception as e:
            error_msg = f"Scraping error: {str(e)}"
            print(f"\nERROR: {error_msg}")
            raise Exception(error_msg)

