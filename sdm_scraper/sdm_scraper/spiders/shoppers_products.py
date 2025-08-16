import scrapy
from scrapy_playwright.page import PageMethod
import asyncio
from urllib.parse import urljoin


class ShoppersProductsSpider(scrapy.Spider):
    name = "shoppers_products"
    allowed_domains = ["shoppersdrugmart.ca"]
    
    # Custom settings for this spider
    custom_settings = {
        'CONCURRENT_REQUESTS': 1,  # Be respectful
        'DOWNLOAD_DELAY': 2,  # Wait 2 seconds between requests
    }
    
    def __init__(self, search_term="vitamins", *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.search_term = search_term
    
    def start_requests(self):
        # Start with the homepage to perform search
        yield scrapy.Request(
            "https://www.shoppersdrugmart.ca/",
            meta={
                "playwright": True,
                "playwright_include_page": True,
                "playwright_page_methods": [
                    PageMethod("wait_for_load_state", "networkidle"),
                ],
                "playwright_page_init_callback": self.init_page,
            },
            callback=self.search_products,
            errback=self.errback,
        )
    
    async def init_page(self, page, request):
        """Initialize page with stealth settings"""
        # Apply stealth mode
        try:
            from playwright_stealth import stealth_async
            await stealth_async(page)
            self.logger.info("Stealth mode applied successfully")
        except Exception as e:
            self.logger.warning(f"Could not apply stealth mode: {e}")
        
        # Set cookies from the working curl request
        cookies = [
            {"name": "Origin_NextJS_Cookie", "value": "N7", "domain": ".shoppersdrugmart.ca", "path": "/"},
            {"name": "Origin_Session_Next_Cookie", "value": "M4", "domain": ".shoppersdrugmart.ca", "path": "/"},
            {"name": "active_security_headers", "value": "true", "domain": ".shoppersdrugmart.ca", "path": "/"},
            {"name": "user_preferred_locale", "value": "en", "domain": ".shoppersdrugmart.ca", "path": "/"},
            {"name": "Shoppers%20Drug%20Mart_Language", "value": "en-CA", "domain": ".shoppersdrugmart.ca", "path": "/"},
            {"name": "ContentfulSDMLanguageCode", "value": "en-CA", "domain": ".shoppersdrugmart.ca", "path": "/"},
            {"name": "user-selected-province-id", "value": "NS", "domain": ".shoppersdrugmart.ca", "path": "/"},
        ]
        
        # Add cookies to the page context
        await page.context.add_cookies(cookies)
        
        # Additional anti-detection measures
        await page.add_init_script("""
            // Override navigator.webdriver
            Object.defineProperty(navigator, 'webdriver', {
                get: () => undefined
            });
            
            // Override navigator.plugins with realistic plugins
            Object.defineProperty(navigator, 'plugins', {
                get: () => [
                    {name: 'Chrome PDF Plugin', filename: 'internal-pdf-viewer'},
                    {name: 'Chrome PDF Viewer', filename: 'mhjfbmdgcfjbbpaeojofohoefgiehjai'},
                    {name: 'Native Client', filename: 'internal-nacl-plugin'}
                ]
            });
            
            // Override navigator.languages
            Object.defineProperty(navigator, 'languages', {
                get: () => ['en-US', 'en']
            });
            
            // Override chrome runtime
            window.chrome = {
                runtime: {},
                loadTimes: function() {},
                csi: function() {},
                app: {}
            };
            
            // Override Permissions
            const originalQuery = window.navigator.permissions.query;
            window.navigator.permissions.query = (parameters) => (
                parameters.name === 'notifications' ?
                    Promise.resolve({ state: Notification.permission }) :
                    originalQuery(parameters)
            );
            
            // Override WebGL Vendor and Renderer
            const getParameter = WebGLRenderingContext.prototype.getParameter;
            WebGLRenderingContext.prototype.getParameter = function(parameter) {
                if (parameter === 37445) {
                    return 'Intel Inc.';
                }
                if (parameter === 37446) {
                    return 'Intel Iris OpenGL Engine';
                }
                return getParameter(parameter);
            };
            
            // Fix for navigator.hardwareConcurrency
            Object.defineProperty(navigator, 'hardwareConcurrency', {
                get: () => 8
            });
            
            // Fix for navigator.deviceMemory  
            Object.defineProperty(navigator, 'deviceMemory', {
                get: () => 8
            });
        """)
        
        # Set viewport
        await page.set_viewport_size({"width": 1920, "height": 1080})
        
        # Set headers to match the working curl request exactly
        await page.set_extra_http_headers({
            "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,image/avif,image/webp,image/apng,*/*;q=0.8,application/signed-exchange;v=b3;q=0.7",
            "Accept-Language": "en-US,en;q=0.9,ru;q=0.8",
            "Cache-Control": "no-cache",
            "DNT": "1",
            "Pragma": "no-cache",
            "Referer": "https://www.shoppersdrugmart.ca/",
            "Sec-Fetch-Dest": "document",
            "Sec-Fetch-Mode": "navigate",
            "Sec-Fetch-Site": "same-origin",
            "Sec-Fetch-User": "?1",
            "Upgrade-Insecure-Requests": "1",
            "sec-ch-ua": '"Not)A;Brand";v="8", "Chromium";v="138", "Google Chrome";v="138"',
            "sec-ch-ua-mobile": "?0",
            "sec-ch-ua-platform": '"Windows"',
        })
        
        return page
    
    async def search_products(self, response):
        """Perform search on the homepage"""
        page = response.meta["playwright_page"]
        
        self.logger.info(f"Searching for: {self.search_term}")
        
        try:
            # Wait for page to load
            await page.wait_for_timeout(5000)
            
            # Check if we hit an access denied page
            page_content = await page.content()
            if "access denied" in page_content.lower() or "blocked" in page_content.lower():
                self.logger.warning("Access denied detected. Waiting and retrying...")
                await page.wait_for_timeout(10000)  # Wait 10 seconds
                
                # Try to refresh the page
                await page.reload()
                await page.wait_for_timeout(5000)
            
            # Look for search input - trying multiple selectors
            search_selectors = [
                'input[type="search"]',
                'input[placeholder*="Search"]',
                'input[name="search"]',
                'input[aria-label*="Search"]',
                '#search-input',
                '.search-input',
            ]
            
            search_input = None
            for selector in search_selectors:
                try:
                    search_input = await page.wait_for_selector(selector, timeout=5000)
                    if search_input:
                        self.logger.info(f"Found search input with selector: {selector}")
                        break
                except:
                    continue
            
            if search_input:
                # Click on search input to focus
                await search_input.click()
                await page.wait_for_timeout(500)
                
                # Clear any existing text
                await search_input.fill("")
                
                # Type search term
                await search_input.type(self.search_term, delay=100)
                await page.wait_for_timeout(1000)
                
                # Press Enter to search
                await page.keyboard.press("Enter")
                
                # Wait for search results
                await page.wait_for_load_state("networkidle")
                await page.wait_for_timeout(3000)
                
                # Parse search results
                async for item in self.parse_search_results(response, page):
                    yield item
            else:
                self.logger.error("Could not find search input on page")
                
                # Try alternative: navigate directly to the offers page with search query
                # Using the exact URL pattern from the working curl command
                search_url = f"https://www.shoppersdrugmart.ca/shop/categories/offers/c/FS-Offers?nav=%2Fshop%2Fcategories%2Foffers&q={self.search_term}&showInStock=true&page=1&sort=top-rated"
                self.logger.info(f"Navigating directly to: {search_url}")
                await page.goto(search_url, wait_until="networkidle")
                await page.wait_for_timeout(5000)
                async for item in self.parse_search_results(response, page):
                    yield item
                
        except Exception as e:
            self.logger.error(f"Error during search: {e}")
            # Take screenshot for debugging
            await page.screenshot(path="search_error.png")
        
        finally:
            # Keep browser open for debugging
            self.logger.info("Keeping browser open for debugging...")
            await asyncio.sleep(60)  # Keep open for 60 seconds
            # await page.close()  # Commented out to keep browser open
    
    async def parse_search_results(self, response, page):
        """Parse product search results"""
        self.logger.info("Parsing search results...")
        
        # Take screenshot for debugging
        await page.screenshot(path="search_results.png")
        
        # Try multiple selectors for product cards
        product_selectors = [
            '[data-testid="product-card"]',
            '.product-card',
            '.product-item',
            '.product-listing-item',
            '[class*="product"]',
            'article[class*="product"]',
        ]
        
        products = []
        for selector in product_selectors:
            try:
                products = await page.query_selector_all(selector)
                if products:
                    self.logger.info(f"Found {len(products)} products with selector: {selector}")
                    break
            except:
                continue
        
        if not products:
            self.logger.warning("No products found on page")
            # Log page content for debugging
            content = await page.content()
            with open("page_content.html", "w", encoding="utf-8") as f:
                f.write(content)
            self.logger.info("Page content saved to page_content.html for debugging")
            return
        
        # Extract product information
        for i, product in enumerate(products[:10]):  # Limit to first 10 products
            try:
                # Extract product data using JavaScript
                product_data = await product.evaluate("""
                    (element) => {
                        const getText = (selector) => {
                            const el = element.querySelector(selector);
                            return el ? el.innerText.trim() : '';
                        };
                        
                        const getAttr = (selector, attr) => {
                            const el = element.querySelector(selector);
                            return el ? el.getAttribute(attr) : '';
                        };
                        
                        // Try multiple selectors for each field
                        const nameSelectors = ['.product-name', '.product-title', 'h2', 'h3', '[class*="name"]', '[class*="title"]'];
                        const priceSelectors = ['.product-price', '.price', '[class*="price"]', 'span[class*="price"]'];
                        const linkSelectors = ['a', 'a.product-link'];
                        
                        let name = '';
                        for (const selector of nameSelectors) {
                            name = getText(selector);
                            if (name) break;
                        }
                        
                        let price = '';
                        for (const selector of priceSelectors) {
                            price = getText(selector);
                            if (price) break;
                        }
                        
                        let link = '';
                        for (const selector of linkSelectors) {
                            link = getAttr(selector, 'href');
                            if (link) break;
                        }
                        
                        // Get image
                        const img = element.querySelector('img');
                        const image = img ? img.src : '';
                        
                        return {
                            name: name || element.innerText.substring(0, 100),
                            price: price,
                            link: link,
                            image: image
                        };
                    }
                """)
                
                # Clean up the data
                if product_data['name']:
                    product_data['search_term'] = self.search_term
                    product_data['position'] = i + 1
                    
                    # Make link absolute
                    if product_data['link'] and not product_data['link'].startswith('http'):
                        product_data['link'] = urljoin(response.url, product_data['link'])
                    
                    yield product_data
                    
            except Exception as e:
                self.logger.error(f"Error extracting product {i}: {e}")
        
        # Check for pagination
        try:
            next_button = await page.query_selector('[aria-label="Next page"], .pagination-next, a[rel="next"]')
            if next_button:
                is_disabled = await next_button.get_attribute('disabled')
                if not is_disabled:
                    self.logger.info("Found next page, continuing...")
                    await next_button.click()
                    await page.wait_for_load_state("networkidle")
                    await page.wait_for_timeout(2000)
                    async for item in self.parse_search_results(response, page):
                        yield item
        except:
            self.logger.info("No more pages to scrape")
    
    def errback(self, failure):
        """Handle errors"""
        self.logger.error(f"Request failed: {failure.request.url}")
        self.logger.error(f"Error: {failure.value}")