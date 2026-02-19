"""
Script to remove demo comments fallback from scraper
"""

# Read scraper.py
with open('scraper.py', 'r', encoding='utf-8') as f:
    content = f.read()

# Find and replace the demo comments section
old_code = """            # Generate synthetic comments if none found (for demo purposes)
            if not comments:
                print("⚠ No comments found, generating demo comments...")
                comments = self._generate_demo_comments(article_data['title'])
                print(f"✓ Generated {len(comments)} demo comments")"""

new_code = """            # Don't generate demo comments - be honest about no comments
            if not comments:
                print("⚠ WARNING: No comments found on this article")
                print("   Most modern news sites have disabled public comments")
                print("   or use third-party systems (Disqus, Facebook) that can't be scraped")"""

if old_code in content:
    content = content.replace(old_code, new_code)
    print("✓ Removed demo comments fallback")
else:
    print("ERROR: Could not find the demo comments code to replace")
    print("The code might have already been changed or the format is different")
    exit(1)

# Also add has_real_comments flag to result
old_result = """            result = {
                'article': {
                    'title': article_data['title'],
                    'url': url,
                    'category': self.get_site_name(url),
                    'publish_time': article_data['publish_date'] or datetime.now(),
                    'text': article_data['text'][:500] if article_data['text'] else ""  # First 500 chars
                },
                'comments': comments,
                'total_comments': len(comments)
            }"""

new_result = """            result = {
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
            }"""

if old_result in content:
    content = content.replace(old_result, new_result)
    print("✓ Added has_real_comments flag")
else:
    print("⚠ Could not add has_real_comments flag (might already exist)")

# Write back
with open('scraper.py', 'w', encoding='utf-8') as f:
    f.write(content)

print("\n✓ Successfully updated scraper.py")
print("✓ Demo comments have been removed")
print("✓ Articles with no comments will now show 0 comments")
