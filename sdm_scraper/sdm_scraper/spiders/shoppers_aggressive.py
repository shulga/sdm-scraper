import scrapy
from scrapy_playwright.page import PageMethod
import asyncio
from urllib.parse import urljoin
import json
import random


class ShoppersAggressiveSpider(scrapy.Spider):
    name = "shoppers_aggressive"
    allowed_domains = ["shoppersdrugmart.ca"]
    
    # Custom settings for this spider
    custom_settings = {
        'CONCURRENT_REQUESTS': 1,
        'DOWNLOAD_DELAY': 1,
        'RETRY_TIMES': 5,
        'RETRY_HTTP_CODES': [500, 502, 503, 504, 403, 408, 429],
    }
    
    def __init__(self, search_term="vitamins", *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.search_term = search_term
        self.retry_count = 0
        self.max_retries = 3
    
    def start_requests(self):
        # Start directly with the product listing page
        url = f"https://www.shoppersdrugmart.ca/shop/categories/offers/c/FS-Offers?q={self.search_term}&showInStock=true&page=1&sort=top-rated"
        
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
            callback=self.aggressive_parse,
            errback=self.errback,
            dont_filter=True,
        )
    
    async def init_page(self, page, request):
        """Initialize page with maximum stealth and real browser behavior"""
        
        # Apply stealth mode
        try:
            from playwright_stealth import stealth_async
            await stealth_async(page)
            self.logger.info("✓ Stealth mode applied")
        except Exception as e:
            self.logger.warning(f"Could not apply stealth mode: {e}")
        
        # Set essential cookies
        cookies = [
            {"name": "Origin_NextJS_Cookie", "value": "N7", "domain": ".shoppersdrugmart.ca", "path": "/"},
            {"name": "Origin_Session_Next_Cookie", "value": "M4", "domain": ".shoppersdrugmart.ca", "path": "/"},
            {"name": "active_security_headers", "value": "true", "domain": ".shoppersdrugmart.ca", "path": "/"},
            {"name": "user_preferred_locale", "value": "en", "domain": ".shoppersdrugmart.ca", "path": "/"},
            {"name": "Shoppers%20Drug%20Mart_Language", "value": "en-CA", "domain": ".shoppersdrugmart.ca", "path": "/"},
            {"name": "ContentfulSDMLanguageCode", "value": "en-CA", "domain": ".shoppersdrugmart.ca", "path": "/"},
            {"name": "user-selected-province-id", "value": "NS", "domain": ".shoppersdrugmart.ca", "path": "/"},
            {"name": "ROBOTSTXT_OBEY", "value": "false", "domain": ".shoppersdrugmart.ca", "path": "/"},
        ]
        
        await page.context.add_cookies(cookies)
        
        # Comprehensive anti-detection
        await page.add_init_script("""
            // Make chrome object more complete
            window.chrome = {
                runtime: {
                    connect: () => {},
                    sendMessage: () => {},
                    onMessage: { addListener: () => {} }
                },
                loadTimes: function() {
                    return {
                        commitLoadTime: Date.now() / 1000,
                        connectionInfo: "h2",
                        finishDocumentLoadTime: Date.now() / 1000,
                        finishLoadTime: Date.now() / 1000,
                        firstPaintAfterLoadTime: 0,
                        firstPaintTime: Date.now() / 1000,
                        navigationType: "Reload",
                        npnNegotiatedProtocol: "h2",
                        requestTime: Date.now() / 1000,
                        startLoadTime: Date.now() / 1000,
                        wasAlternateProtocolAvailable: false,
                        wasFetchedViaSpdy: true,
                        wasNpnNegotiated: true
                    }
                },
                csi: function() { return { onloadT: Date.now(), startE: Date.now() - 1000 } },
                app: {
                    isInstalled: false,
                    InstallState: { DISABLED: 'disabled', INSTALLED: 'installed', NOT_INSTALLED: 'not_installed' },
                    RunningState: { CANNOT_RUN: 'cannot_run', READY_TO_RUN: 'ready_to_run', RUNNING: 'running' }
                }
            };
            
            // Override webdriver completely
            delete Object.getPrototypeOf(navigator).webdriver;
            
            // Mock perfect plugins
            Object.defineProperty(navigator, 'plugins', {
                get: () => {
                    const pluginArray = [
                        { name: 'Chrome PDF Plugin', filename: 'internal-pdf-viewer', description: 'Portable Document Format' },
                        { name: 'Chrome PDF Viewer', filename: 'mhjfbmdgcfjbbpaeojofohoefgiehjai', description: '' },
                        { name: 'Native Client', filename: 'internal-nacl-plugin', description: '' }
                    ];
                    pluginArray.item = (i) => pluginArray[i];
                    pluginArray.namedItem = (name) => pluginArray.find(p => p.name === name);
                    pluginArray.refresh = () => {};
                    return pluginArray;
                }
            });
            
            // Set realistic hardware
            Object.defineProperty(navigator, 'hardwareConcurrency', { get: () => 8 });
            Object.defineProperty(navigator, 'deviceMemory', { get: () => 8 });
            Object.defineProperty(navigator, 'platform', { get: () => 'Win32' });
            
            // Battery API
            navigator.getBattery = () => Promise.resolve({
                charging: true,
                chargingTime: 0,
                dischargingTime: Infinity,
                level: 1
            });
            
            // Notification permission
            Object.defineProperty(Notification, 'permission', { get: () => 'default' });
            
            // Override toString methods to appear native
            const nativeToString = Function.prototype.toString;
            Function.prototype.toString = function() {
                if (this === window.chrome || this === window.chrome.runtime) {
                    return 'function () { [native code] }';
                }
                return nativeToString.call(this);
            };
        """)
        
        # Set viewport
        await page.set_viewport_size({"width": 1920, "height": 1080})
        
        # Set all headers from working curl
        await page.set_extra_http_headers({
            "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,image/avif,image/webp,image/apng,*/*;q=0.8,application/signed-exchange;v=b3;q=0.7",
            "Accept-Language": "en-US,en;q=0.9,ru;q=0.8",
            "Cache-Control": "no-cache",
            "DNT": "1",
            "Pragma": "no-cache",
            "Referer": "https://www.shoppersdrugmart.ca/",
            "sec-ch-ua": '"Not)A;Brand";v="8", "Chromium";v="138", "Google Chrome";v="138"',
            "sec-ch-ua-mobile": "?0",
            "sec-ch-ua-platform": '"Windows"',
        })
        
        # Random mouse movement to appear human
        await page.mouse.move(random.randint(100, 700), random.randint(100, 500))
        
        return page
    
    async def aggressive_parse(self, response):
        """Aggressively try to get product data using multiple strategies"""
        page = response.meta["playwright_page"]
        
        self.logger.info(f"🎯 Aggressive parsing for: {self.search_term}")
        
        try:
            # Strategy 1: Wait for various possible loading states
            self.logger.info("Strategy 1: Waiting for content to load...")
            
            # Check for blocking/captcha
            page_content = await page.content()
            if any(block in page_content.lower() for block in ["access denied", "blocked", "captcha", "403", "error"]):
                self.logger.warning("⚠️ Possible blocking detected, attempting bypass...")
                
                # Wait longer and refresh
                await page.wait_for_timeout(random.randint(5000, 10000))
                await page.reload()
                await page.wait_for_timeout(5000)
                page_content = await page.content()
            
            # Strategy 2: Try multiple wait conditions
            wait_strategies = [
                ('Wait for product selectors', '[data-testid="product-card"], .product-card, .product-item, [class*="product"]'),
                ('Wait for any content', 'body'),
                ('Wait for main content', 'main, #main, .main-content'),
            ]
            
            for strategy_name, selector in wait_strategies:
                try:
                    self.logger.info(f"Trying: {strategy_name}")
                    await page.wait_for_selector(selector, timeout=10000)
                    break
                except:
                    continue
            
            # Strategy 3: Scroll to trigger lazy loading
            self.logger.info("Strategy 2: Scrolling to trigger lazy loading...")
            for i in range(3):
                await page.evaluate("window.scrollBy(0, window.innerHeight)")
                await page.wait_for_timeout(1000)
            
            await page.evaluate("window.scrollTo(0, 0)")  # Back to top
            await page.wait_for_timeout(2000)
            
            # Strategy 4: Try to extract data from JavaScript objects
            self.logger.info("Strategy 3: Extracting data from page...")
            
            # Try to get data from window objects
            js_data = await page.evaluate("""
                () => {
                    // Look for product data in various places
                    const possibleData = {
                        windowData: window.__NEXT_DATA__ || window.__data || window.productData,
                        localStorage: Object.fromEntries(Object.entries(localStorage)),
                        dataLayer: window.dataLayer,
                    };
                    
                    // Try to find products in the DOM
                    const selectors = [
                        '[data-testid="product-card"]',
                        '.product-card',
                        '.product-item',
                        '.product-listing-item',
                        '[class*="product"]:not(script):not(style)',
                        'article[class*="product"]',
                        'div[class*="product-grid"] > div',
                        'div[class*="ProductCard"]',
                        'a[href*="/products/"]'
                    ];
                    
                    let products = [];
                    for (const selector of selectors) {
                        const elements = document.querySelectorAll(selector);
                        if (elements.length > 0) {
                            console.log(`Found ${elements.length} elements with selector: ${selector}`);
                            products = Array.from(elements).slice(0, 20).map(el => {
                                // Extract text content
                                const getText = (elem, selectors) => {
                                    for (const sel of selectors) {
                                        const found = elem.querySelector(sel);
                                        if (found && found.innerText) {
                                            return found.innerText.trim();
                                        }
                                    }
                                    return '';
                                };
                                
                                return {
                                    html: el.outerHTML.substring(0, 500),
                                    text: el.innerText || '',
                                    name: getText(el, ['h2', 'h3', 'h4', '.product-name', '.product-title', '[class*="name"]', '[class*="title"]']),
                                    price: getText(el, ['.price', '.product-price', '[class*="price"]', 'span[class*="price"]']),
                                    link: el.querySelector('a')?.href || el.href || '',
                                    image: el.querySelector('img')?.src || ''
                                };
                            });
                            break;
                        }
                    }
                    
                    return {
                        foundProducts: products.length,
                        products: products,
                        pageTitle: document.title,
                        url: window.location.href,
                        hasNextData: !!window.__NEXT_DATA__,
                        bodyText: document.body.innerText.substring(0, 1000)
                    };
                }
            """)
            
            self.logger.info(f"📊 JavaScript extraction results: Found {js_data.get('foundProducts', 0)} products")
            
            # Process extracted products
            if js_data.get('products'):
                for i, product in enumerate(js_data['products'][:20]):
                    if product.get('name') or product.get('text'):
                        yield {
                            'name': product.get('name') or product.get('text', '')[:100],
                            'price': product.get('price', ''),
                            'link': product.get('link', ''),
                            'image': product.get('image', ''),
                            'search_term': self.search_term,
                            'position': i + 1,
                            'extraction_method': 'aggressive_js'
                        }
            
            # Strategy 5: If no products found, try API endpoints
            if not js_data.get('products'):
                self.logger.warning("No products found via DOM, trying API endpoints...")
                
                # Try to intercept API calls
                api_data = await page.evaluate("""
                    async () => {
                        // Try common API patterns
                        const apiPatterns = [
                            '/api/products',
                            '/api/search',
                            '/api/v1/products',
                            '/api/v2/products',
                            '/_next/data',
                        ];
                        
                        for (const pattern of apiPatterns) {
                            try {
                                const response = await fetch(window.location.origin + pattern + '?q=' + '""" + self.search_term + """');
                                if (response.ok) {
                                    return await response.json();
                                }
                            } catch (e) {}
                        }
                        return null;
                    }
                """)
                
                if api_data:
                    self.logger.info("✓ Found data from API endpoint")
                    # Process API data here if found
            
            # Take screenshot for debugging
            await page.screenshot(path=f"aggressive_parse_{self.retry_count}.png", full_page=True)
            self.logger.info(f"📸 Screenshot saved: aggressive_parse_{self.retry_count}.png")
            
            # Save page content for analysis
            final_content = await page.content()
            with open(f"page_content_{self.retry_count}.html", "w", encoding="utf-8") as f:
                f.write(final_content)
            self.logger.info(f"📄 Page content saved: page_content_{self.retry_count}.html")
            
            # If still no products and haven't exceeded retries, try again
            if not js_data.get('products') and self.retry_count < self.max_retries:
                self.retry_count += 1
                self.logger.warning(f"🔄 Retry {self.retry_count}/{self.max_retries}")
                
                # Navigate to homepage first, then to products
                await page.goto("https://www.shoppersdrugmart.ca/", wait_until="networkidle")
                await page.wait_for_timeout(3000)
                
                # Navigate back to products page
                url = f"https://www.shoppersdrugmart.ca/shop/categories/offers/c/FS-Offers?q={self.search_term}&showInStock=true&page=1"
                await page.goto(url, wait_until="networkidle")
                await page.wait_for_timeout(5000)
                
                # Recursive call
                async for item in self.aggressive_parse(response):
                    yield item
            
        except Exception as e:
            self.logger.error(f"❌ Error in aggressive parse: {e}")
            await page.screenshot(path="error_screenshot.png", full_page=True)
            
        finally:
            # Keep browser open for debugging
            self.logger.info("🔍 Keeping browser open for 60 seconds for debugging...")
            await asyncio.sleep(60)
    
    def errback(self, failure):
        self.logger.error(f"Request failed: {failure}")
        self.logger.error(f"URL: {failure.request.url}")