"""
Article Scraper Module - IMPROVED VERSION
Extracts article content and comments from news websites
Enhanced with better comment detection and detailed logging
"""

import requests
from bs4 import BeautifulSoup
from newspaper import Article
from typing import Dict, List, Optional
import re
from datetime import datetime
from urllib.parse import urlparse


class ArticleScraper:
    """Scrapes news articles and comments from various news websites"""
    
    SUPPORTED_DOMAINS = {
        'ndtv.com': 'NDTV',
        'thehindu.com': 'The Hindu',
        'timesofindia.indiatimes.com': 'Times of India',
        'cnn.com': 'CNN',
        'bbc.com': 'BBC',
        'theguardian.com': 'The Guardian'
    }
    
    def __init__(self):
        self.headers = {
            'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/91.0.4472.124 Safari/537.36'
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
            article = Article(url)
            
            print("Downloading article...")
            article.download()
            
            print("Parsing article...")
            article.parse()
            
            title = self.clean_text(article.title) if article.title else "Untitled Article"
            text = self.clean_text(article.text) if article.text else ""
            
            print(f"✓ Extracted title: {title[:50]}...")
            print(f"✓ Extracted text length: {len(text)} characters")
            
            return {
                'title': title,
                'text': text,
                'authors': article.authors if article.authors else [],
                'publish_date': article.publish_date,
                'top_image': article.top_image if hasattr(article, 'top_image') else None,
                'url': url
            }
        except Exception as e:
            print(f"Error extracting article: {str(e)}")
            # Return minimal data instead of failing completely
            return {
                'title': 'Article from ' + self.get_site_name(url),
                'text': '',
                'authors': [],
                'publish_date': None,
                'top_image': None,
                'url': url
            }

    
    def extract_comments_generic(self, soup: BeautifulSoup) -> List[Dict]:
        """
        IMPROVED: Generic comment extraction - looks for common comment patterns
        """
        comments = []
        
        print("  🔍 Searching for comments with enhanced selectors...")
        
        # Expanded list of common comment selectors
        comment_selectors = [
            # Standard comment classes
            ('div', {'class': 'comment'}),
            ('div', {'class': 'comment-body'}),
            ('div', {'class': 'comment-content'}),
            ('div', {'class': 'comment-text'}),
            ('div', {'class': 'user-comment'}),
            ('div', {'class': 'reader-comment'}),
            
            # Alternative patterns
            ('div', {'class': 'post-comment'}),
            ('div', {'class': 'article-comment'}),
            ('article', {'class': re.compile(r'comment', re.I)}),
            ('li', {'class': re.compile(r'comment', re.I)}),
            ('section', {'class': re.compile(r'comment', re.I)}),
            
            # ID patterns
            ('div', {'id': re.compile(r'comment-\d+')}),
            ('div', {'id': re.compile(r'comment_\d+')}),
        ]
        
        for i, (tag, selector) in enumerate(comment_selectors):
            print(f"    [{i+1}/{len(comment_selectors)}] Trying {tag} with {selector}")
            comment_elements = soup.find_all(tag, selector)
            
            print(f"      → Found {len(comment_elements)} potential elements")
            
            if comment_elements:
                extracted_count = 0
                for elem in comment_elements[:50]:  # Limit to 50 comments
                    text = elem.get_text(strip=True)
                    
                    # Filter out very short text (likely not a comment)
                    if text and len(text) > 15:  # Minimum 15 chars
                        # Try to find author
                        author_elem = elem.find(['span', 'div', 'p', 'strong', 'b', 'a'], 
                                               class_=re.compile(r'author|user|name|by', re.I))
                        author = author_elem.get_text(strip=True) if author_elem else "Anonymous"
                        
                        # Clean and validate
                        cleaned_content = self.clean_text(text)
                        if len(cleaned_content) > 15:  # Re-check after cleaning
                            comments.append({
                                'content': cleaned_content,
                                'author': self.clean_text(author),
                                'timestamp': datetime.now()
                            })
                            extracted_count += 1
                
                if extracted_count > 0:
                    print(f"      ✓ Successfully extracted {extracted_count} comments!")
                    break  # Found comments, stop searching
        
        if not comments:
            print("      ✗ No comments found with any selector")
            print("      ℹ This usually means:")
            print("         - The site has disabled public comments")
            print("         - Comments are loaded via JavaScript (can't be scraped)")
            print("         - Comments use a third-party system (Disqus, Facebook)")
        
        return comments
    
    def extract_comments_ndtv(self, soup: BeautifulSoup) -> List[Dict]:
        """Extract comments from NDTV articles"""
        comments = []
        print("  🔍 Using NDTV-specific selectors...")
        
        # NDTV-specific selectors
        comment_elements = soup.find_all('div', class_='comment-text')
        
        for elem in comment_elements[:50]:
            text = elem.get_text(strip=True)
            if text and len(text) > 15:
                comments.append({
                    'content': self.clean_text(text),
                    'author': 'NDTV Reader',
                    'timestamp': datetime.now()
                })
        
        print(f"      → Found {len(comments)} NDTV comments")
        return comments
    
    def extract_comments_thehindu(self, soup: BeautifulSoup) -> List[Dict]:
        """Extract comments from The Hindu articles"""
        comments = []
        print("  🔍 Using The Hindu-specific selectors...")
        
        # The Hindu-specific selectors
        comment_elements = soup.find_all('div', class_='comment')
        
        for elem in comment_elements[:50]:
            text = elem.get_text(strip=True)
            if text and len(text) > 15:
                comments.append({
                    'content': self.clean_text(text),
                    'author': 'Hindu Reader',
                    'timestamp': datetime.now()
                })
        
        print(f"      → Found {len(comments)} The Hindu comments")
        return comments
    
    def extract_comments(self, url: str, html_content: str) -> List[Dict]:
        """
        Extract comments based on the news site
        """
        soup = BeautifulSoup(html_content, 'lxml')
        domain = urlparse(url).netloc.lower().replace('www.', '')
        
        # Site-specific extraction
        if 'ndtv.com' in domain:
            comments = self.extract_comments_ndtv(soup)
        elif 'thehindu.com' in domain:
            comments = self.extract_comments_thehindu(soup)
        else:
            comments = self.extract_comments_generic(soup)
        
        return comments
    
    def scrape_article(self, url: str) -> Dict:
        """
        Main method to scrape article and comments
        Returns: Dict with article data and comments
        """
        print(f"\n{'='*60}")
        print(f"🌐 STARTING ARTICLE SCRAPE")
        print(f"{'='*60}")
        print(f"URL: {url}")
        
        # Validate URL
        if not self.is_supported_url(url):
            error_msg = f"URL not from a supported news site. Supported: {', '.join(self.SUPPORTED_DOMAINS.values())}"
            print(f"❌ ERROR: {error_msg}")
            raise ValueError(error_msg)
        
        print(f"✓ URL validated - Site: {self.get_site_name(url)}")
        
        try:
            # Extract article content
            print(f"\n📰 STEP 1: Extracting article content...")
            article_data = self.extract_article_content(url)
            print(f"✓ Article extracted: {article_data['title'][:50]}...")
            
            # Fetch HTML for comment extraction
            print(f"\n💬 STEP 2: Fetching HTML for comments...")
            response = requests.get(url, headers=self.headers, timeout=10)
            response.raise_for_status()
            print(f"✓ HTML fetched ({len(response.text)} bytes)")
            
            # Extract comments
            print(f"\n🔍 STEP 3: Extracting comments...")
            comments = self.extract_comments(url, response.text)
            print(f"\n📊 RESULT: Found {len(comments)} comments")
            
            # Don't generate demo comments - be honest about no comments
            if not comments:
                print("\n⚠️  WARNING: No comments found on this article")
                print("   Possible reasons:")
                print("   • Most modern news sites have disabled public comments")
                print("   • Comments may use third-party systems (Disqus, Facebook)")
                print("   • Comments may be loaded dynamically via JavaScript")
                print("\n   💡 TIP: Use the CSV upload feature for comment analysis")
            
            result = {
                'article': {
                    'title': article_data['title'],
                    'url': url,
                    'category': self.get_site_name(url),
                    'publish_time': article_data['publish_date'] or datetime.now(),
                    'text': article_data['text'][:500] if article_data['text'] else ""  # First 500 chars
                },
                'comments': comments,
                'total_comments': len(comments),
                'has_real_comments': len(comments) > 0
            }
            
            print(f"\n{'='*60}")
            print(f"✅ SCRAPING COMPLETE")
            print(f"{'='*60}")
            print(f"Title: {result['article']['title']}")
            print(f"Comments: {result['total_comments']}")
            print(f"{'='*60}\n")
            
            return result
            
        except requests.RequestException as e:
            error_msg = f"Failed to fetch article: {str(e)}"
            print(f"\n❌ ERROR: {error_msg}")
            raise Exception(error_msg)
        except Exception as e:
            error_msg = f"Scraping error: {str(e)}"
            print(f"\n❌ ERROR: {error_msg}")
            raise Exception(error_msg)
