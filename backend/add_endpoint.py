"""
Script to add URL scraping endpoint to main.py
"""

# Read main.py
with open('main.py', 'r', encoding='utf-8') as f:
    lines = f.readlines()

# Read the endpoint code
with open('url_endpoint.py', 'r', encoding='utf-8') as f:
    endpoint_code = f.read()

# Find the insertion point (after upload_csv function, before get_articles)
# Look for the line with @app.get("/api/v1/articles")
insertion_index = None
for i, line in enumerate(lines):
    if '@app.get("/api/v1/articles")' in line:
        insertion_index = i
        break

if insertion_index is None:
    print("ERROR: Could not find insertion point")
    exit(1)

# Insert the endpoint code
lines.insert(insertion_index, endpoint_code + '\n')

# Write back to main.py
with open('main.py', 'w', encoding='utf-8') as f:
    f.writelines(lines)

print(f"✓ Successfully added URL scraping endpoint to main.py at line {insertion_index}")
print("✓ Endpoint: POST /api/v1/articles/scrape")
