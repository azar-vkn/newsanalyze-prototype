import requests
from bs4 import BeautifulSoup
from datetime import datetime
import re
import json
import os
import time
import random
from typing import Dict, List, Optional, Any
from urllib.parse import urlparse

class ArticleScraperV2:
    """
    Enhanced Article Scraper V2
    - Hybrid approach: API-first for Guardian, fallback to newspaper3k for others.
    - Strictly API-based comment fetching for Disqus, OpenWeb (Spot.IM), Vuukle, Coral.
    - Zero Selenium usage.
    """
    
    GUARDIAN_API_KEY = os.environ.get("GUARDIAN_API_KEY", "test") 
    
    def __init__(self):
        self.session = requests.Session()
        self.session.headers.update({
            'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36',
            'Accept': 'text/html,application/xhtml+xml,application/xml;q=0.9,image/webp,*/*;q=0.8',
            'Accept-Language': 'en-US,en;q=0.9',
            'Referer': 'https://www.google.com/'
        })

    def is_supported_url(self, url: str) -> bool:
        return True

    def _get_domain(self, url: str) -> str:
        return urlparse(url).netloc.lower().replace('www.', '')

    def _sleep_random(self):
        time.sleep(random.uniform(0.5, 1.0))

    def scrape_article(self, url: str) -> Dict[str, Any]:
        """
        Main entry point for scraping.
        Returns unified JSON with article metadata + comments.
        """
        print(f"\n🚀 Starting scrape for: {url}")
        
        domain = self._get_domain(url)
        article_data = {}
        
        # 1. Fetch Article Content
        if 'theguardian.com' in domain:
            print("  ✓ Detected Guardian URL - Using Guardian API")
            article_data = self._fetch_guardian_api(url)
        else:
            print("  ✓ Generic URL - Using Newspaper3k/BS4 fallback")
            article_data = self._fetch_generic_article(url)
            
        if not article_data:
            raise Exception("Failed to fetch article content")
            
        # 2. Extract Comments using robust detection
        html_content = article_data.get('raw_html')
        if not html_content:
            print("  ℹ Fetching raw HTML for comment system detection...")
            try:
                self._sleep_random()
                resp = self.session.get(url, timeout=10)
                if resp.status_code == 200:
                    html_content = resp.text
            except Exception as e:
                print(f"  ⚠ Failed to fetch raw HTML: {e}")
        
        comments = []
        comment_system = None
        
        if html_content:
            comment_system = self._detect_comment_system(html_content, url)
            
            if comment_system:
                sys_type = comment_system['type']
                print(f"  ✓ Detected Comment System: {sys_type}")
                print(f"    - Config: {json.dumps({k:v for k,v in comment_system.items() if k != 'type'})}")
                
                try:
                    if sys_type == 'disqus':
                        comments = self._fetch_disqus(comment_system['shortname'], url)
                    elif sys_type == 'spotim':
                        comments = self._fetch_spotim(comment_system['spot_id'], comment_system['post_id'])
                    elif sys_type == 'vuukle':
                        comments = self._fetch_vuukle(comment_system['api_key'], comment_system['article_id'], comment_system['host'])
                    elif sys_type == 'coral':
                        comments = self._fetch_coral(comment_system['root'], comment_system['story_id'], comment_system['story_url'])
                    elif sys_type == 'native':
                         print("  ℹ Native comments fallback not fully implemented via API. Checking embedded content...")
                         comments = [] 
                except Exception as e:
                    print(f"  ❌ API Extraction failed: {e}")
            else:
                 print("  × No supported comment system detected.")

        # 3. Fallback Strategies
        if not comments:
             print("  ℹ Triggering fallback strategy...")
             # Guardian Discussion
             if 'theguardian.com' in domain:
                 comments = self._fetch_guardian_discussion(url)
                 if comments: print(f"  ✓ Found {len(comments)} comments via Guardian Discussion API")

        # 4. Optional Reddit Fallback (Last Resort)
        if not comments:
             print("  ℹ Checking Reddit for discussions...")
             comments = self._fetch_reddit_discussion(url)
             if comments: print(f"  ✓ Found {len(comments)} comments via Reddit Fallback")

        # 5. Final Output Construction
        total_count = len(comments)
        print(f"\n📊 Article: {article_data.get('title', 'Unknown')}")
        print(f"📊 Comments Extracted: {total_count}")

        return {
            'article': {
                'title': article_data.get('title', 'Unknown Title'),
                'url': url,
                'category': article_data.get('section', 'General'),
                'publish_time': article_data.get('date', datetime.now()),
                'text': article_data.get('text', ''),
                'author': article_data.get('author', 'Unknown')
            },
            'comments': comments,
            'total_comments': total_count,
            'has_comments': total_count > 0,
            'message': f"Success. Found {total_count} comments.",
            # Strict requirements outputs
            'comment_count': total_count,
            'title': article_data.get('title', 'Unknown Title')
        }

    # --- Content Fetchers ---

    def _fetch_guardian_api(self, url: str) -> Dict[str, Any]:
        """Fetch article metadata using Guardian Open Platform API."""
        try:
            parsed = urlparse(url)
            path = parsed.path.lstrip('/')
            api_url = f"https://content.guardianapis.com/{path}"
            params = {'api-key': self.GUARDIAN_API_KEY, 'show-fields': 'all'}
            
            print(f"  ⚡ Calling Guardian API: {api_url}")
            self._sleep_random()
            resp = self.session.get(api_url, params=params, timeout=10)
            
            if resp.status_code != 200:
                print(f"  ❌ Guardian API Error: {resp.status_code}")
                return self._fetch_generic_article(url)
                
            data = resp.json()
            content = data.get('response', {}).get('content', {})
            fields = content.get('fields', {})
            
            body_html = fields.get('body', '')
            soup = BeautifulSoup(body_html, 'html.parser')
            
            return {
                'title': content.get('webTitle'),
                'text': soup.get_text(separator=' ', strip=True),
                'date': datetime.fromisoformat(content.get('webPublicationDate').replace('Z', '+00:00')),
                'author': fields.get('byline', 'The Guardian'),
                'section': content.get('sectionName'),
                'raw_html': body_html 
            }
        except Exception as e:
            print(f"  ⚠ Guardian API failed: {e}")
            return self._fetch_generic_article(url)

    def _fetch_generic_article(self, url: str) -> Dict[str, Any]:
        from newspaper import Article
        try:
            print("  ⚡ Parsing with Newspaper3k...")
            article = Article(url)
            article.download()
            article.parse()
            return {
                'title': article.title,
                'text': article.text,
                'date': article.publish_date or datetime.now(),
                'author': ', '.join(article.authors) if article.authors else 'Unknown',
                'section': 'General',
                'raw_html': article.html
            }
        except Exception as e:
            print(f"  ❌ Generic scrape failed: {e}")
            return {}

    # --- Comment System Detection ---

    def _detect_comment_system(self, html: str, url: str) -> Optional[Dict]:
        """Detects supported comment systems and extracts config."""
        html_lower = html.lower()
        soup = BeautifulSoup(html, 'html.parser')
        
        # 1. Disqus
        if 'disqus.com' in html_lower or 'disqus_thread' in html_lower:
            shortname = None
            # Regex patterns
            patterns = [
                r'disqus_shortname\s*=\s*[\'"]([^\'"]+)[\'"]',
                r'data-disqus-shortname=["\']?([^"\']+)["\']',
                r'//([\w-]+)\.disqus\.com/embed\.js'
            ]
            for p in patterns:
                m = re.search(p, html)
                if m: 
                    shortname = m.group(1)
                    break
            if shortname: return {'type': 'disqus', 'shortname': shortname}

        # 2. OpenWeb (Spot.IM)
        if 'spot.im' in html_lower or 'spot-im' in html_lower:
            spot_id = None
            post_id = None
            
            # IDs can be in multiple places
            m_spot = re.search(r'data-spot-id=["\']?([a-zA-Z0-9]+)', html) or re.search(r'spot\.im/spot/([a-zA-Z0-9]+)', html)
            if m_spot: spot_id = m_spot.group(1)
            
            m_post = re.search(r'data-post-id=["\']?([^"\']+)["\']', html) or \
                     re.search(r'postId["\']?\s*:\s*["\']?([^"\',\s]+)', html) or \
                     re.search(r'articleId["\']?\s*:\s*["\']?([^"\',\s]+)', html)
            if m_post: post_id = m_post.group(1)
            
            if spot_id and post_id: return {'type': 'spotim', 'spot_id': spot_id, 'post_id': post_id}

        # 3. Vuukle
        if 'vuukle.com' in html_lower:
            api_key = None
            article_id = None
            
            m_key = re.search(r'apiKey["\']?\s*:\s*["\']?([^"\',\s]+)', html) or re.search(r'data-api-key=["\']?([^"\']+)["\']', html)
            if m_key: api_key = m_key.group(1)
            
            m_id = re.search(r'articleId["\']?\s*:\s*["\']?([^"\',\s]+)', html) or re.search(r'data-article-id=["\']?([^"\']+)["\']', html)
            if m_id: article_id = m_id.group(1)
            
            if api_key and article_id:
                return {'type': 'vuukle', 'api_key': api_key, 'article_id': article_id, 'host': urlparse(url).netloc.replace('www.', '')}

        # 4. Coral Talk
        if 'coral' in html_lower and ('talk' in html_lower or 'embed' in html_lower):
            # Often <div id="coral_talk_stream"> or similar
            # Script src often https://something.com/assets/js/embed.js 
            # We need the Root URL of the Coral instance.
            root_url = None
            m_root = re.search(r'src=["\'](https?://[^"\']+)/assets/js/embed\.js', html)
            if m_root:
                root_url = m_root.group(1)
            
            if not root_url:
                # Try generic coral definition
                m_root = re.search(r'coralRoot["\']?\s*:\s*["\'](https?://[^"\']+)["\']', html)
                if m_root: root_url = m_root.group(1)

            if root_url or 'theguardian.com' not in url: # Guardian uses something else usually but could double check
                # Some sites embed it differently.
                pass
            
            # If still needed, specific Coral detection
            elem = soup.find(id=re.compile(r'coral'))
            if elem:
                 # Check specific attributes
                 pass
            
            if root_url:
                # Story ID is usually the URL or a specific ID
                return {'type': 'coral', 'root': root_url, 'story_id': None, 'story_url': url}

        # 5. Native
        if soup.find('div', class_=re.compile(r'comment|discussion')):
            return {'type': 'native'}

        return None

    # --- API Fetchers ---

    def _fetch_disqus(self, shortname: str, url: str) -> List[Dict]:
        print(f"  ⚡ Fetching Disqus comments for {shortname}...")
        comments = []
        api_key = 'E8Uh5l5fHZ6gD8U3KycjAIAk46f68Zw7C6eW8WSjZvCLXebZ7p0r1yrYDrLzm1fit'
        
        try:
            # 1. Get Thread ID
            thread_id = None
            self._sleep_random()
            resp = self.session.get("https://disqus.com/api/3.0/threads/list.json", params={
                'api_key': api_key, 'forum': shortname, 'thread:link': url, 'limit': 1
            })
            if resp.status_code == 200 and resp.json().get('response'):
                thread_id = resp.json()['response'][0]['id']
            
            if not thread_id:
                print("    ⚠ Could not resolve Disqus Thread ID from URL.")
                return []
                
            # 2. Get Posts
            self._sleep_random()
            resp = self.session.get("https://disqus.com/api/3.0/threads/listPosts.json", params={
                'api_key': api_key, 'thread': thread_id, 'limit': 100, 'order': 'popular'
            })
            
            if resp.status_code == 200:
                posts = resp.json().get('response', [])
                for p in posts:
                    comments.append({
                        'content': p.get('raw_message', ''),
                        'author': p.get('author', {}).get('name', 'Anonymous'),
                        'timestamp': p.get('createdAt', datetime.now().isoformat()),
                        'likes': p.get('likes', 0)
                    })
        except Exception as e:
            print(f"    ❌ Disqus API Error: {e}")
            
        return comments

    def _fetch_spotim(self, spot_id: str, post_id: str) -> List[Dict]:
        print(f"  ⚡ Fetching Spot.IM (Spot: {spot_id}, Post: {post_id})...")
        comments = []
        try:
            url = "https://api-2.0.spot.im/v1/conversation"
            params = {"spot_id": spot_id, "post_id": post_id, "count": 50, "sort_by": "best"}
            
            self._sleep_random()
            resp = self.session.get(url, params=params)
            
            if resp.status_code == 200:
                data = resp.json()
                raw_comments = data.get('comments', [])
                
                def extract(c_list):
                    for c in c_list:
                        text = ""
                        if isinstance(c.get('content'), list):
                            for b in c['content']:
                                if 'text' in b: text += b['text'] + " "
                        elif 'text' in c: text = c['text']
                        
                        comments.append({
                            'content': text.strip(),
                            'author': c.get('user_data', {}).get('display_name', 'Anonymous'),
                            'timestamp': datetime.fromtimestamp(c.get('date', 0)).isoformat(),
                            'likes': c.get('likes', 0)
                        })
                        if c.get('replies'): extract(c['replies'])
                extract(raw_comments)
        except Exception as e:
            print(f"    ❌ Spot.IM API Error: {e}")
        return comments

    def _fetch_vuukle(self, api_key: str, article_id: str, host: str) -> List[Dict]:
        print(f"  ⚡ Fetching Vuukle API...")
        comments = []
        try:
            url = "https://api.vuukle.com/api/v1/comments"
            params = {"apiKey": api_key, "articleId": article_id, "host": host, "start": 0, "count": 50, "sort": "popular"}
            self._sleep_random()
            resp = self.session.get(url, params=params)
            if resp.status_code == 200:
                data = resp.json()
                for c in data.get('data', []):
                    comments.append({
                        'content': c.get('comment', ''),
                        'author': c.get('name', 'Anonymous'),
                        'timestamp': datetime.fromtimestamp(c.get('ts', 0)).isoformat(),
                        'likes': c.get('sc', 0)
                    })
        except Exception as e:
            print(f"    ❌ Vuukle API Error: {e}")
        return comments

    def _fetch_coral(self, root_url: str, story_id: str, story_url: str) -> List[Dict]:
        """Fetch comments from Coral Talk instance via GraphQL"""
        print(f"  ⚡ Fetching Coral Talk API ({root_url})...")
        comments = []
        try:
            # Coral typically uses a Persisted Query or standard GraphQL
            # We try a standard query for the Story
            query = """
            query GetComments($url: String) {
              story(url: $url) {
                comments(first: 50, orderBy: CREATED_AT_DESC) {
                  edges {
                    node {
                      body
                      author { username }
                      createdAt
                      actionCounts {
                        reaction { total }
                      }
                    }
                  }
                }
              }
            }
            """
            
            api_url = f"{root_url.rstrip('/')}/api/graphql"
            payload = {
                "query": query,
                "variables": {"url": story_url}
            }
            
            self._sleep_random()
            resp = self.session.post(api_url, json=payload, headers={'Content-Type': 'application/json'}, timeout=10)
            
            print(f"    → Status: {resp.status_code}")
            if resp.status_code == 200:
                data = resp.json()
                story = data.get('data', {}).get('story', {})
                if story and story.get('comments'):
                    edges = story['comments'].get('edges', [])
                    for edge in edges:
                        node = edge.get('node', {})
                        comments.append({
                            'content': node.get('body', ''),
                            'author': node.get('author', {}).get('username', 'Anonymous'),
                            'timestamp': node.get('createdAt'),
                            'likes': node.get('actionCounts', {}).get('reaction', {}).get('total', 0)
                        })
        except Exception as e:
            print(f"    ❌ Coral API Error: {e}")
            
        return comments

    def _fetch_guardian_discussion(self, url: str) -> List[Dict]:
        """Specific fallback for Guardian discussions using their internal API"""
        print(f"  ⚡ Attempting Guardian Discussion API...")
        comments = []
        try:
            # Need Short ID usually.
            # Convert URL to API ID
            parsed = urlparse(url)
            path = parsed.path.lstrip('/')
            
            # The Guardian often uses shortUrlId for discussion
            # https://api.nextgen.guardianapps.co.uk/discussion/p/{shortId}.json
            # But finding shortId without fetching page is hard.
            # Strategy: Retrieve the 'shortUrl' from the Guardian Content API first
            
            api_url_content = f"https://content.guardianapis.com/{path}"
            params = {'api-key': self.GUARDIAN_API_KEY, 'show-fields': 'shortUrl'}
            resp = self.session.get(api_url_content, params=params)
            
            short_url_id = None
            if resp.status_code == 200:
                fields = resp.json().get('response', {}).get('content', {}).get('fields', {})
                short_url = fields.get('shortUrl', '') # e.g. https://gu.com/p/abcdef
                if short_url:
                    short_url_id = short_url.split('/')[-1]
            
            if short_url_id:
                print(f"    → Found Short ID: {short_url_id}")
                disc_url = f"https://api.nextgen.guardianapps.co.uk/discussion/p/{short_url_id}.json"
                params = {'orderBy': 'recommendations', 'pageSize': 50, 'displayThreaded': 'true'}
                
                self._sleep_random()
                d_resp = self.session.get(disc_url, params=params)
                if d_resp.status_code == 200:
                    data = d_resp.json()
                    raw_comments = data.get('discussion', {}).get('comments', [])
                    for c in raw_comments:
                        comments.append({
                            'content': BeautifulSoup(c.get('body', ''), 'html.parser').get_text(),
                            'author': c.get('userProfile', {}).get('displayName', 'Anonymous'),
                            'timestamp': c.get('isoDateTime'),
                            'likes': c.get('numRecommends', 0)
                        })
        except Exception as e:
             print(f"    ❌ Guardian Discussion Error: {e}")
             
        return comments

    def _fetch_reddit_discussion(self, url: str) -> List[Dict]:
        """Fallback: Search Reddit for this URL and get comments from top thread"""
        print(f"  ⚡ Searching Reddit for discussions...")
        comments = []
        try:
            search_url = f"https://www.reddit.com/submit.json"
            params = {'url': url, 'limit': 1}
            headers = {'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64)'} # Reddit needs unique UA usually
            
            self._sleep_random()
            resp = self.session.get(search_url, params=params, headers=headers)
            
            if resp.status_code == 200:
                data = resp.json()
                # Reddit returns detection kind="Listing"
                if isinstance(data, dict) and data.get('kind') == 'Listing':
                    children = data.get('data', {}).get('children', [])
                    if children:
                        # Found a thread
                        thread = children[0]['data']
                        permalink = thread.get('permalink')
                        print(f"    → Found Reddit Thread: {thread.get('title')}")
                        
                        # Fetch thread comments
                        thread_url = f"https://www.reddit.com{permalink}.json"
                        self._sleep_random()
                        c_resp = self.session.get(thread_url, headers=headers)
                        if c_resp.status_code == 200:
                            c_data = c_resp.json()
                            if len(c_data) > 1:
                                raw_comments = c_data[1]['data']['children'] # 0 is post, 1 is comments
                                for rc in raw_comments[:50]:
                                    c = rc.get('data', {})
                                    if 'body' in c:
                                        comments.append({
                                            'content': c.get('body'),
                                            'author': c.get('author', 'Redditor'),
                                            'timestamp': datetime.fromtimestamp(c.get('created_utc', 0)).isoformat(),
                                            'likes': c.get('ups', 0)
                                        })
        except Exception as e:
            print(f"    ❌ Reddit Error: {e}")
            
        return comments
