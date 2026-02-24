import requests
from bs4 import BeautifulSoup
import re
import urllib.parse

def fetch_page_content(url):
    """Fetches the HTML content of the given URL."""
    try:
        # Using a generic User-Agent to prevent basic blocks
        headers = {'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64)'}
        response = requests.get(url, headers=headers, timeout=10)
        response.raise_for_status()
        return response.text
    except requests.exceptions.RequestException as e:
        print(f"\n[-] Error fetching the URL: {e}")
        return None

def extract_endpoints(html_content, base_url):
    """Parses the HTML and extracts potential API endpoints."""
    soup = BeautifulSoup(html_content, 'html.parser')
    endpoints = set()

    # 1. Extract links from common attributes (a, script, img, link)
    for tag in soup.find_all(['a', 'script', 'link', 'img']):
        link = tag.get('href') or tag.get('src')
        if link:
            # Resolve relative URLs to absolute URLs
            absolute_link = urllib.parse.urljoin(base_url, link)
            endpoints.add(absolute_link)

    # 2. Use Regular Expressions to find hidden endpoints in JavaScript/Text
    # This regex looks for path-like strings commonly associated with APIs
    api_pattern = re.compile(r'(/api/v\d+/[^\s"\'<>]+|/v\d+/[^\s"\'<>]+|[^\s"\'<>]+\.json)', re.IGNORECASE)
    
    matches = api_pattern.findall(html_content)
    for match in matches:
        absolute_link = urllib.parse.urljoin(base_url, match)
        endpoints.add(absolute_link)

    return endpoints

def filter_api_endpoints(endpoints):
    """Filters the extracted links to highlight likely API endpoints."""
    api_keywords = ['api', 'graphql', 'json', 'xml', 'rest', 'v1', 'v2', 'v3']
    likely_apis = set()

    for endpoint in endpoints:
        if any(keyword in endpoint.lower() for keyword in api_keywords):
            likely_apis.add(endpoint)

    return likely_apis

def main():
    print("=== Interactive API Endpoint Finder ===")
    print("Note: Only use this on websites you have permission to analyze.\n")
    
    target_url = input("Enter the target URL (e.g., https://example.com): ").strip()
    
    if not target_url.startswith('http'):
        target_url = 'http://' + target_url

    print(f"\n[*] Fetching content from {target_url}...")
    html_content = fetch_page_content(target_url)

    if html_content:
        print("[*] Parsing content for endpoints...")
        all_endpoints = extract_endpoints(html_content, target_url)
        api_endpoints = filter_api_endpoints(all_endpoints)

        print("\n--- Likely API Endpoints Found ---")
        if api_endpoints:
            for api in sorted(api_endpoints):
                print(f" -> {api}")
        else:
            print("No obvious API endpoints found.")

        print(f"\n[*] Total links/resources extracted: {len(all_endpoints)}")
        print("[*] Total likely API endpoints: ", len(api_endpoints))

if __name__ == "__main__":
    main()