#!/usr/bin/env python3
"""Convert HTML articles to Markdown files."""

import glob
import os
from bs4 import BeautifulSoup
import html2text

def convert_html_to_md(html_path):
    with open(html_path, 'r', encoding='utf-8') as f:
        soup = BeautifulSoup(f, 'html.parser')

    # Extract title from h1 or <title> tag
    h1 = soup.find('h1')
    title_tag = soup.find('title')
    if h1:
        title = h1.get_text().strip()
    elif title_tag:
        title = title_tag.get_text().strip().split('\\')[0].split('|')[0].strip()
    else:
        title = os.path.basename(html_path).replace('.html', '').replace('-', ' ').title()

    # Find article content
    article = soup.find('article')
    if not article:
        # Fallback to main
        article = soup.find('main')
    if not article:
        print(f"  WARNING: No article/main tag found in {html_path}, using body")
        article = soup.find('body')

    if not article:
        print(f"  ERROR: Cannot extract content from {html_path}")
        return

    # Remove script and style tags
    for tag in article.find_all(['script', 'style', 'nav', 'footer', 'header']):
        tag.decompose()

    # Convert to markdown
    h = html2text.HTML2Text()
    h.body_width = 0
    h.ignore_links = False
    h.ignore_images = False
    h.protect_links = True
    h.unicode_snob = True

    content = h.handle(str(article))

    # Clean up excessive blank lines
    lines = content.split('\n')
    cleaned = []
    blank_count = 0
    for line in lines:
        if line.strip() == '':
            blank_count += 1
            if blank_count <= 2:
                cleaned.append(line)
        else:
            blank_count = 0
            cleaned.append(line)
    content = '\n'.join(cleaned).strip()

    # Build final markdown with title
    md = f"# {title}\n\n{content}\n"

    # Write output
    md_path = html_path.replace('.html', '.md')
    with open(md_path, 'w', encoding='utf-8') as f:
        f.write(md)
    print(f"  OK: {os.path.basename(md_path)}")

def main():
    html_files = sorted(glob.glob('/home/yaofu/dev/github/anthropic-engineering/engineering-articles-raw/*.html'))
    print(f"Found {len(html_files)} HTML files")
    for html_path in html_files:
        print(f"Converting: {os.path.basename(html_path)}")
        try:
            convert_html_to_md(html_path)
        except Exception as e:
            print(f"  ERROR: {e}")

if __name__ == '__main__':
    main()
