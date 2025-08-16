import scrapy
from scrapy_playwright.page import PageMethod
from playwright_stealth import stealth_async
import asyncio


class ShoppersSpider(scrapy.Spider):
    name = "shoppers"
    allowed_domains = ["shoppersdrugmart.ca"]
    
    def start_requests(self):
        # Example starting URL - modify based on what you want to scrape
        urls = [
            "https://www.shoppersdrugmart.ca/",
            # Add more URLs here or implement dynamic URL generation
        ]
        
        for url in urls:
            yield scrapy.Request(
                url,
                meta={
                    "playwright": True,
                    "playwright_include_page": True,
                    "playwright_page_methods": [
                        PageMethod("wait_for_load_state", "networkidle"),
                    ],
                    "playwright_page_init_callback": self.init_page,
                },
                callback=self.parse,
                errback=self.errback,
            )
    
    async def init_page(self, page, request):
        """Initialize page with stealth settings"""
        # Apply stealth mode to avoid detection
        await stealth_async(page)
        
        # Additional anti-detection measures
        await page.add_init_script("""
            // Override navigator.webdriver
            Object.defineProperty(navigator, 'webdriver', {
                get: () => undefined
            });
            
            // Override navigator.plugins to look more real
            Object.defineProperty(navigator, 'plugins', {
                get: () => [1, 2, 3, 4, 5]
            });
            
            // Override navigator.languages
            Object.defineProperty(navigator, 'languages', {
                get: () => ['en-US', 'en']
            });
            
            // Override chrome runtime
            window.chrome = {
                runtime: {}
            };
            
            // Override permissions
            const originalQuery = window.navigator.permissions.query;
            window.navigator.permissions.query = (parameters) => (
                parameters.name === 'notifications' ?
                    Promise.resolve({ state: 'denied' }) :
                    originalQuery(parameters)
            );
        """)
        
        # Set viewport to common desktop size
        await page.set_viewport_size({"width": 1920, "height": 1080})
        
        # Set extra headers
        await page.set_extra_http_headers({
            "Accept-Language": "en-US,en;q=0.9",
            "Accept-Encoding": "gzip, deflate, br",
            "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,image/webp,*/*;q=0.8",
            "Connection": "keep-alive",
            "Upgrade-Insecure-Requests": "1",
        })
        
        return page
    
    async def parse(self, response):
        """Parse the response"""
        page = response.meta["playwright_page"]
        
        # Wait a bit to ensure page is fully loaded
        await page.wait_for_timeout(2000)
        
        # Example: Extract product information
        # Modify these selectors based on what you want to scrape
        
        # Get page title
        title = await page.title()
        self.logger.info(f"Page title: {title}")
        
        # Example: Search for products
        # Uncomment and modify based on your needs
        """
        # Search for a product
        search_input = await page.query_selector('input[type="search"]')
        if search_input:
            await search_input.fill("vitamins")
            await page.keyboard.press("Enter")
            await page.wait_for_load_state("networkidle")
            await page.wait_for_timeout(2000)
        
        # Extract product listings
        products = await page.query_selector_all('.product-item')
        for product in products:
            name = await product.query_selector('.product-name')
            price = await product.query_selector('.product-price')
            
            if name and price:
                yield {
                    'name': await name.inner_text(),
                    'price': await price.inner_text(),
                    'url': response.url,
                }
        """
        
        # Extract some basic information from the homepage
        # Get all links on the page as an example
        links = await page.evaluate("""
            () => {
                return Array.from(document.querySelectorAll('a[href]')).map(a => ({
                    text: a.innerText.trim(),
                    href: a.href
                })).filter(link => link.text && link.href.includes('shoppersdrugmart.ca'));
            }
        """)
        
        self.logger.info(f"Found {len(links)} links on the page")
        
        # Yield some sample data
        yield {
            'page_title': title,
            'url': response.url,
            'links_count': len(links),
            'sample_links': links[:5] if links else []
        }
        
        # Close the page
        await page.close()
    
    def errback(self, failure):
        """Handle errors"""
        self.logger.error(f"Request failed: {failure.request.url}")
        self.logger.error(f"Error: {failure.value}")