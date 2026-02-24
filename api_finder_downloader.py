import requests
from bs4 import BeautifulSoup
import re
import urllib.parse
import os

def fetch_content(url):
    """Fetches the text content of a given URL (HTML or JS)."""
    try:
        headers = {'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64)'}
        response = requests.get(url, headers=headers, timeout=10)
        response.raise_for_status()
        return response.text
    except requests.exceptions.RequestException as e:
        print(f"[-] Error fetching {url}: {e}")
        return None

def extract_html_endpoints(html_content, base_url):
    """Parses HTML and extracts potential endpoints from tags."""
    soup = BeautifulSoup(html_content, 'html.parser')
    endpoints = set()

    for tag in soup.find_all(['a', 'link', 'img']):
        link = tag.get('href') or tag.get('src')
        if link:
            endpoints.add(urllib.parse.urljoin(base_url, link))

    return endpoints

def extract_js_links(html_content, base_url):
    """Finds all external JavaScript files linked in the HTML."""
    soup = BeautifulSoup(html_content, 'html.parser')
    js_links = set()
    
    for script in soup.find_all('script', src=True):
        src = script.get('src')
        if src:
            js_links.add(urllib.parse.urljoin(base_url, src))
            
    return js_links

def download_js_files(js_links, output_dir="js_outputs"):
    """Downloads JS files to a specified local directory."""
    if not js_links:
        return

    os.makedirs(output_dir, exist_ok=True)
    print(f"\n[*] Downloading {len(js_links)} JS files to '{output_dir}/'...")
    
    for url in js_links:
        try:
            # Extract filename from URL
            parsed_url = urllib.parse.urlparse(url)
            filename = os.path.basename(parsed_url.path)
            
            # Fallback if no clear filename exists in the URL path
            if not filename or not filename.endswith('.js'):
                # Create a unique-ish name based on the URL hash
                filename = f"script_{abs(hash(url)) % 100000}.js"
                
            filepath = os.path.join(output_dir, filename)
            
            # Fetch and save
            content = fetch_content(url)
            if content:
                with open(filepath, 'w', encoding='utf-8') as f:
                    f.write(content)
                print(f" -> Saved: {filename}")
        except Exception as e:
            print(f"[-] Failed to process/save {url}: {e}")

def parse_js_for_endpoints(js_content, base_url):
    """Uses regex to find path-like strings inside JavaScript code."""
    endpoints = set()
    
    path_pattern = re.compile(r'(["\'])((?:/|https?://)[a-zA-Z0-9_\-\./]+)\1')
    matches = path_pattern.findall(js_content)
    
    ignore_exts = ('.js', '.css', '.png', '.jpg', '.jpeg', '.gif', '.svg', '.woff', '.woff2', '.ico')
    
    for _, path in matches:
        if not path.lower().endswith(ignore_exts):
            endpoints.add(urllib.parse.urljoin(base_url, path))
            
    return endpoints

def filter_api_endpoints(endpoints):
    """Filters the extracted links to highlight likely API endpoints."""
    api_keywords = ['api', 'graphql', 'json', 'xml', 'rest', 'v1', 'v2', 'v3', 'query', 'mutate']
    likely_apis = set()

    for endpoint in endpoints:
        if any(keyword in endpoint.lower() for keyword in api_keywords):
            likely_apis.add(endpoint)

    return likely_apis

def main():
    print("=== API Finder & JS Downloader ===")
    print("Note: Only use this on websites you have permission to analyze.\n")
    
    target_url = input("Enter the target URL (e.g., https://example.com): ").strip()
    
    if not target_url.startswith('http'):
        target_url = 'http://' + target_url

    print(f"\n[*] Fetching HTML content from {target_url}...")
    html_content = fetch_content(target_url)

    if not html_content:
        return

    all_endpoints = set()
    
    print("[*] Parsing HTML for standard links...")
    all_endpoints.update(extract_html_endpoints(html_content, target_url))
    
    js_links = extract_js_links(html_content, target_url)
    print(f"[*] Found {len(js_links)} external JavaScript files.")
    
    # Optional Download Step
    if js_links:
        download_choice = input(f"Do you want to download these JS files locally? (y/n): ").strip().lower()
        if download_choice == 'y':
            download_js_files(js_links)
    
    print(f"\n[*] Analyzing JS files in memory for hidden API routes...")
    for js_url in js_links:
        js_content = fetch_content(js_url)
        if js_content:
            js_endpoints = parse_js_for_endpoints(js_content, target_url)
            all_endpoints.update(js_endpoints)

    print("\n[*] Filtering results for likely APIs...")
    api_endpoints = filter_api_endpoints(all_endpoints)

    print("\n--- Likely API Endpoints Found ---")
    if api_endpoints:
        for api in sorted(api_endpoints):
            print(f" -> {api}")
    else:
        print("No obvious API endpoints found.")

    print(f"\n[*] Total unique links/paths extracted overall: {len(all_endpoints)}")
    print(f"[*] Total likely API endpoints isolated: {len(api_endpoints)}")

if __name__ == "__main__":
    main()