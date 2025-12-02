"""
Usage: 
    # Direct function call
    scrape_website("https://example.com/search")
    
    # Command line
    python scraper.py
    # Then input: URL only when prompted
"""

import requests
from bs4 import BeautifulSoup
import csv
import time
import random
import re
from urllib.parse import urljoin, urlparse
import sys
from typing import List, Dict, Optional
import json

class UniversalScraper:
    def __init__(self):
        self.session = requests.Session()
        
        # Rotate through different user agents to avoid detection
        self.user_agents = [
            'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36',
            'Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36',
            'Mozilla/5.0 (Windows NT 10.0; Win64; x64; rv:121.0) Gecko/20100101 Firefox/121.0',
            'Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36',
            'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36 Edg/120.0.0.0'
        ]
        
        self.update_headers()
        
        # Enhanced selector patterns for different e-commerce sites
        self.selector_patterns = {
            'jumia': {
                'product_container': ['.prd', '.card', '.product-item', '.item', '[data-catalog-id]'],
                'title': ['h3', '.name', '.prd-name', '.product-name', '.title', 'h2'],
                'price': ['.prc', '.price', '.cost', '.amount', '.prd-price', '.price-now'],
                'image': ['img', '.img', '.product-img', '.prd-img'],
                'rating': ['.stars', '.rating', '.rate', '.review', '.rating-stars'],
                'link': ['a', '.prd-link', '.product-link'],
                'description': ['.desc', '.description', '.product-desc'],
                'availability': ['.availability', '.stock', '.in-stock']
            },
            'ebay': {
                'product_container': ['.s-item', '.srp-item', '.item', '.listing', '.srp-results .s-item'],
                'title': ['.s-item__title', '.it-ttl', '.x-item-title-label', 'h3', '.s-item__title--has-tags'],
                'price': ['.s-item__price', '.notranslate', '.u-flL', '.price', '.s-item__price--range'],
                'image': ['.s-item__image img', '.img', 'img', '.s-item__image'],
                'rating': ['.reviews', '.ebay-review', '.rating', '.s-item__reviews'],
                'link': ['.s-item__link', '.vip', 'a'],
                'description': ['.s-item__subtitle', '.subtitle', '.s-item__summary'],
                'availability': ['.s-item__quantity', '.qty', '.s-item__availability']
            },
            'generic': {
                'product_container': [
                    '.product', '.item', '.card', '.listing', '[data-product]', '.search-result',
                    '.product-item', '.product-card', '.item-card', '.product-box',
                    '.article', '.goods-item', '.merchandise', '.catalog-item',
                    '[class*="product"]', '[class*="item"]', '[id*="product"]'
                ],
                'title': [
                    'h1', 'h2', 'h3', 'h4', '.title', '.name', '.product-title', '.product-name',
                    '[data-title]', '.item-title', '.article-title', '.goods-title',
                    'a[title]', '[class*="title"]', '[class*="name"]'
                ],
                'price': [
                    '.price', '.cost', '.amount', '.value', '[data-price]', '.currency',
                    '.price-current', '.price-now', '.current-price', '.sale-price',
                    '[class*="price"]', '[class*="cost"]', '.montant', '.prix'
                ],
                'image': [
                    'img', '.image', '.product-image', '.photo', '[data-image]',
                    '.item-image', '.article-image', '.goods-image', '.thumbnail',
                    '[class*="image"]', '[class*="photo"]', '[class*="img"]'
                ],
                'rating': [
                    '.rating', '.stars', '.review', '.score', '[data-rating]',
                    '.rating-stars', '.star-rating', '.reviews', '.note',
                    '[class*="rating"]', '[class*="star"]', '[class*="review"]'
                ],
                'link': [
                    'a', '.link', '.product-link', '[href]', '.item-link',
                    '[class*="link"]', 'a[href*="product"]', 'a[href*="item"]'
                ],
                'description': [
                    '.description', '.desc', '.summary', '.details', '.excerpt',
                    '.product-description', '.item-description', '.short-description',
                    '[class*="desc"]', '[class*="summary"]'
                ],
                'availability': [
                    '.stock', '.availability', '.in-stock', '.available', '.quantity',
                    '.stock-status', '[class*="stock"]', '[class*="availability"]'
                ]
            }
        }
    
    def update_headers(self):
        """Update session headers with random user agent"""
        self.session.headers.update({
            'User-Agent': random.choice(self.user_agents),
            'Accept': 'text/html,application/xhtml+xml,application/xml;q=0.9,image/avif,image/webp,image/apng,*/*;q=0.8',
            'Accept-Language': 'en-US,en;q=0.9,fr;q=0.8',
            'Accept-Encoding': 'gzip, deflate, br',
            'Connection': 'keep-alive',
            'Upgrade-Insecure-Requests': '1',
            'Sec-Fetch-Dest': 'document',
            'Sec-Fetch-Mode': 'navigate',
            'Sec-Fetch-Site': 'none',
            'Sec-Fetch-User': '?1',
            'Cache-Control': 'max-age=0'
        })
    
    def detect_site_type(self, url: str) -> str:
        """Detect the type of e-commerce site based on URL"""
        domain = urlparse(url).netloc.lower()
        
        if 'jumia' in domain:
            return 'jumia'
        elif 'ebay' in domain:
            return 'ebay'
        else:
            return 'generic'
    
    def get_page_content(self, url: str, retry_count: int = 3) -> Optional[BeautifulSoup]:
        """Fetch and parse page content with retry logic and anti-detection"""
        for attempt in range(retry_count):
            try:
                # Update headers for each request
                self.update_headers()
                
                # Add random delay before request
                time.sleep(random.uniform(2, 5))
                
                # Add referer header to look more natural
                parsed_url = urlparse(url)
                referer = f"{parsed_url.scheme}://{parsed_url.netloc}"
                self.session.headers['Referer'] = referer
                
                response = self.session.get(url, timeout=15, allow_redirects=True)
                
                # Check for different types of blocking
                if response.status_code == 403:
                    print(f"Access denied (403) for {url}, trying different approach...")
                    # Try with different headers
                    self.session.headers.update({
                        'X-Requested-With': 'XMLHttpRequest',
                        'Origin': referer
                    })
                    time.sleep(random.uniform(3, 7))
                    response = self.session.get(url, timeout=15)
                
                if response.status_code == 429:
                    print(f"Rate limited (429), waiting longer...")
                    time.sleep(random.uniform(10, 20))
                    continue
                
                response.raise_for_status()
                
                # Check if we got a captcha or block page (more specific detection)
                content_lower = response.text.lower()
                blocking_keywords = ['captcha challenge', 'access denied', 'cloudflare security', 'bot detection', 'please verify you are human']
                if any(keyword in content_lower for keyword in blocking_keywords):
                    print(f"Detected blocking mechanism, attempt {attempt + 1}")
                    if attempt < retry_count - 1:
                        time.sleep(random.uniform(5, 10))
                        continue
                
                return BeautifulSoup(response.content, 'html.parser')
                
            except requests.exceptions.RequestException as e:
                print(f"Request error on attempt {attempt + 1}: {e}")
                if attempt < retry_count - 1:
                    time.sleep(random.uniform(5, 10))
                    continue
            except Exception as e:
                print(f"Unexpected error on attempt {attempt + 1}: {e}")
                if attempt < retry_count - 1:
                    time.sleep(random.uniform(3, 7))
                    continue
        
        print(f"Failed to fetch {url} after {retry_count} attempts")
        return None
    
    def find_element_by_selectors(self, soup: BeautifulSoup, selectors: List[str], parent=None) -> Optional[str]:
        """Try multiple selectors to find an element"""
        search_area = parent if parent else soup
        
        for selector in selectors:
            try:
                elements = search_area.select(selector)
                if elements:
                    for element in elements[:3]:  # Try first 3 matches
                        # For images, get src attribute
                        if element.name == 'img':
                            src = element.get('src') or element.get('data-src') or element.get('data-lazy-src')
                            if src:
                                return src
                        # For links, get href attribute
                        elif element.name == 'a':
                            href = element.get('href')
                            if href:
                                return href
                        # For other elements, get text content
                        else:
                            text = element.get_text(strip=True)
                            if text and len(text) > 2:  # Ensure meaningful text
                                return text
            except Exception as e:
                continue
        return None
    
    def clean_price(self, price_text: str) -> str:
        """Clean and normalize price text"""
        if not price_text:
            return ""
        
        # Remove extra whitespace and common non-price text
        price_text = re.sub(r'\s+', ' ', price_text.strip())
        price_text = re.sub(r'(shipping|free|to|from|approximately|livraison|gratuit)', '', price_text, flags=re.IGNORECASE)
        
        # Extract price using regex (handle different currency formats)
        price_patterns = [
            r'(\d{1,3}(?:[,\s]\d{3})*(?:[.,]\d{2})?)',  # 1,234.56 or 1 234,56
            r'(\d+[.,]\d{2})',  # 123.45 or 123,45
            r'(\d+)'  # Simple number
        ]
        
        for pattern in price_patterns:
            price_match = re.search(pattern, price_text)
            if price_match:
                return price_match.group(1)
        
        return price_text
    
    def generate_pagination_urls(self, base_url: str, num_pages: int) -> List[str]:
        """Generate URLs for multiple pages with better pattern detection"""
        urls = [base_url]
        
        # Enhanced pagination patterns
        pagination_patterns = [
            # Common patterns
            lambda url, page: f"{url}?page={page}",
            lambda url, page: f"{url}&page={page}",
            lambda url, page: f"{url}?p={page}",
            lambda url, page: f"{url}&p={page}",
            lambda url, page: f"{url}/page/{page}",
            lambda url, page: f"{url}/p/{page}",
            # French sites
            lambda url, page: f"{url}?pagina={page}",
            lambda url, page: f"{url}&pagina={page}",
            # Generic
            lambda url, page: f"{url}?offset={page}",
            lambda url, page: f"{url}&start={(page-1)*20}",
        ]
        
        base_has_params = '?' in base_url
        
        for page in range(2, num_pages + 1):
            best_url = base_url
            
            for pattern in pagination_patterns:
                try:
                    test_url = pattern(base_url, page)
                    
                    # Choose pattern based on existing URL structure
                    if not base_has_params and '?' in test_url and '&' not in test_url:
                        best_url = test_url
                        break
                    elif base_has_params and '&' in test_url:
                        best_url = test_url
                        break
                    elif '/page/' in test_url or '/p/' in test_url:
                        best_url = test_url
                        break
                except:
                    continue
            
            urls.append(best_url)
        
        return urls
    
    def scrape_products(self, url: str, data_fields: List[str]) -> List[Dict[str, str]]:
        """Scrape products from a single page"""
        soup = self.get_page_content(url)
        if not soup:
            return []
        
        site_type = self.detect_site_type(url)
        selectors = self.selector_patterns[site_type]
        
        products = []
        
        # Find product containers
        product_containers = []
        for container_selector in selectors['product_container']:
            containers = soup.select(container_selector)
            if containers and len(containers) > 1:  # Ensure we have multiple products
                product_containers = containers
                print(f"Found {len(containers)} products using selector: {container_selector}")
                break
        
        if not product_containers:
            print(f"No product containers found on {url}")
            print("Available selectors tried:", selectors['product_container'])
            # Debug: print some page structure
            print("Page title:", soup.title.string if soup.title else "No title")
            
            # Try to find any elements that might be products
            debug_selectors = ['.product', '.item', '.card', '[class*="product"]', '[class*="item"]']
            for debug_sel in debug_selectors:
                debug_elements = soup.select(debug_sel)
                if debug_elements:
                    print(f"DEBUG: Found {len(debug_elements)} elements with selector '{debug_sel}'")
                    break
            
            return []
        
        for i, container in enumerate(product_containers[:50]):  # Limit to first 50 products
            product_data = {}
            found_any_data = False
            
            for field in data_fields:
                field_lower = field.lower().strip()
                
                if field_lower in selectors:
                    value = self.find_element_by_selectors(soup, selectors[field_lower], container)
                    
                    # Special processing for certain fields
                    if field_lower == 'price' and value:
                        value = self.clean_price(value)
                    elif field_lower == 'image' and value:
                        # Convert relative URLs to absolute
                        if value.startswith('//'):
                            value = 'https:' + value
                        elif value.startswith('/'):
                            value = urljoin(url, value)
                    elif field_lower == 'link' and value:
                        # Convert relative URLs to absolute
                        if value.startswith('/'):
                            value = urljoin(url, value)
                    
                    if value:
                        found_any_data = True
                        product_data[field] = value
                    else:
                        product_data[field] = ""
                else:
                    # For unknown fields, try generic approach
                    product_data[field] = ""
            
            # Only add product if we found some meaningful data
            if found_any_data and (product_data.get('title') or product_data.get('link') or any(v for v in product_data.values() if v)):
                products.append(product_data)
        
        print(f"Successfully extracted {len(products)} products with data")
        return products
    
    def save_to_csv(self, products: List[Dict[str, str]], filename: str, data_fields: List[str]):
        """Save scraped data to CSV file"""
        if not products:
            print("No products to save")
            return
        
        with open(filename, 'w', newline='', encoding='utf-8') as csvfile:
            writer = csv.DictWriter(csvfile, fieldnames=data_fields)
            writer.writeheader()
            writer.writerows(products)
        
        print(f"✅ Saved {len(products)} products to {filename}")
    
    def scrape(self, base_url: str, num_pages: int, data_fields: List[str]):
        """Main scraping function"""
        print(f"🚀 Starting scrape of {base_url}")
        print(f"📄 Pages to scrape: {num_pages}")
        print(f"📊 Data fields: {', '.join(data_fields)}")
        print("-" * 50)
        
        # Generate URLs for all pages
        urls = self.generate_pagination_urls(base_url, num_pages)
        
        all_products = []
        
        for i, url in enumerate(urls, 1):
            print(f"\n🔍 Scraping page {i}/{len(urls)}")
            print(f"URL: {url}")
            
            products = self.scrape_products(url, data_fields)
            if products:
                print(f"✅ Found {len(products)} products")
                all_products.extend(products)
            else:
                print("❌ No products found on this page")
            
            # Add delay between requests
            if i < len(urls):
                delay = random.uniform(3, 7)
                print(f"⏳ Waiting {delay:.1f} seconds before next page...")
                time.sleep(delay)
        
        # Save to CSV
        if all_products:
            # Generate filename based on domain
            domain = urlparse(base_url).netloc.replace('www.', '').replace('.', '_')
            filename = f"{domain}_scraped_data.csv"
            self.save_to_csv(all_products, filename, data_fields)
            
            print(f"\n🎉 Scraping completed successfully!")
            print(f"📁 Total products scraped: {len(all_products)}")
            print(f"💾 Data saved to: {filename}")
        else:
            print("\n❌ No products found across all pages")
            print("This could be due to:")
            print("- Anti-bot protection")
            print("- Different page structure than expected")
            print("- Network connectivity issues")


# CONFIGURATION SECTION - MODIFY THESE VALUES
DEFAULT_NUM_PAGES = 1  # Set default number of pages to scrape
DEFAULT_FIELDS = ['title', 'link', 'rating', 'price']  # Default fields to scrape

# To add more fields, modify the list above. Available fields:
# 'title', 'price', 'image', 'link', 'rating', 'description', 'availability'
# Example: DEFAULT_FIELDS = ['title', 'price', 'rating', 'link', 'image', 'description']


def scrape_website(url: str):
    """
    Main function to scrape website - simplified to only take URL
    
    Args:
        url: The website URL to scrape
    """
    try:
        # Use predefined values
        num_pages = DEFAULT_NUM_PAGES
        fields_list = DEFAULT_FIELDS
        
        # Validate URL
        if not url.startswith(('http://', 'https://')):
            print("❌ Error: URL must start with http:// or https://")
            return
        
        print(f"🔧 Using default settings:")
        print(f"   📄 Pages to scrape: {num_pages}")
        print(f"   📊 Fields to extract: {', '.join(fields_list)}")
        print()
        
        # Create scraper and run
        scraper = UniversalScraper()
        scraper.scrape(url, num_pages, fields_list)
        
    except Exception as e:
        print(f"❌ Error: {e}")


def main():
    """Interactive mode for command line usage - simplified"""
    print("🕷️  Universal E-commerce Web Scraper")
    print("=" * 40)
    print(f"🔧 Configuration:")
    print(f"   📄 Pages to scrape: {DEFAULT_NUM_PAGES}")
    print(f"   📊 Fields to extract: {', '.join(DEFAULT_FIELDS)}")
    print("=" * 40)
    
    try:
        # Get only URL from user
        url = input("🔗 Enter the website URL: ").strip()
        
        # Run the scraper with predefined settings
        scrape_website(url)
        
    except KeyboardInterrupt:
        print("\n\n👋 Scraping cancelled by user")
    except Exception as e:
        print(f"\n❌ Error: {e}")

if __name__ == "__main__":
    main()