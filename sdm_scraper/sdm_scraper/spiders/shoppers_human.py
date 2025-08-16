import scrapy
from scrapy_playwright.page import PageMethod
import asyncio
from urllib.parse import urljoin
import random


class ShoppersHumanSpider(scrapy.Spider):
    name = "shoppers_human"
    allowed_domains = ["shoppersdrugmart.ca"]
    
    custom_settings = {
        'CONCURRENT_REQUESTS': 1,
        'DOWNLOAD_DELAY': 2,
    }
    
    def __init__(self, search_term="vitamins", *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.search_term = search_term
    
    def start_requests(self):
        # Start from homepage like a real user
        yield scrapy.Request(
            "https://www.shoppersdrugmart.ca/",
            meta={
                "playwright": True,
                "playwright_include_page": True,
                "playwright_page_methods": [
                    PageMethod("wait_for_load_state", "networkidle"),
                ],
                "playwright_page_init_callback": self.init_page,
                "handle_httpstatus_list": [403, 503],  # Handle these status codes
            },
            callback=self.navigate_like_human,
            errback=self.errback,
            dont_filter=True,
        )
    
    async def init_page(self, page, request):
        """Initialize page to appear as human as possible"""
        
        # Apply stealth
        try:
            from playwright_stealth import stealth_async
            await stealth_async(page)
            self.logger.info("✓ Stealth mode applied")
        except:
            pass
        
        # Complete anti-detection script
        await page.add_init_script("""
            // Remove webdriver property
            delete Object.getPrototypeOf(navigator).webdriver;
            
            // Add chrome object with complete properties
            window.chrome = {
                app: {
                    isInstalled: false,
                    InstallState: {
                        DISABLED: 'disabled',
                        INSTALLED: 'installed', 
                        NOT_INSTALLED: 'not_installed'
                    },
                    RunningState: {
                        CANNOT_RUN: 'cannot_run',
                        READY_TO_RUN: 'ready_to_run',
                        RUNNING: 'running'
                    }
                },
                runtime: {
                    OnInstalledReason: {
                        CHROME_UPDATE: 'chrome_update',
                        INSTALL: 'install',
                        SHARED_MODULE_UPDATE: 'shared_module_update',
                        UPDATE: 'update'
                    },
                    OnRestartRequiredReason: {
                        APP_UPDATE: 'app_update',
                        OS_UPDATE: 'os_update',
                        PERIODIC: 'periodic'
                    },
                    PlatformArch: {
                        ARM: 'arm',
                        ARM64: 'arm64',
                        MIPS: 'mips',
                        MIPS64: 'mips64',
                        X86_32: 'x86-32',
                        X86_64: 'x86-64'
                    },
                    PlatformNaclArch: {
                        ARM: 'arm',
                        MIPS: 'mips',
                        MIPS64: 'mips64',
                        X86_32: 'x86-32',
                        X86_64: 'x86-64'
                    },
                    PlatformOs: {
                        ANDROID: 'android',
                        CROS: 'cros',
                        LINUX: 'linux',
                        MAC: 'mac',
                        OPENBSD: 'openbsd',
                        WIN: 'win'
                    },
                    RequestUpdateCheckStatus: {
                        NO_UPDATE: 'no_update',
                        THROTTLED: 'throttled',
                        UPDATE_AVAILABLE: 'update_available'
                    },
                    connect: function() {},
                    sendMessage: function() {}
                },
                loadTimes: function() {
                    return {
                        commitLoadTime: Date.now() / 1000 - 3,
                        connectionInfo: "h2",
                        finishDocumentLoadTime: Date.now() / 1000 - 2,
                        finishLoadTime: Date.now() / 1000 - 1,
                        firstPaintAfterLoadTime: 0,
                        firstPaintTime: Date.now() / 1000 - 2.5,
                        navigationType: "Other",
                        npnNegotiatedProtocol: "h2",
                        requestTime: Date.now() / 1000 - 4,
                        startLoadTime: Date.now() / 1000 - 3.5,
                        wasAlternateProtocolAvailable: false,
                        wasFetchedViaSpdy: true,
                        wasNpnNegotiated: true
                    }
                },
                csi: function() {
                    return {
                        onloadT: Date.now(),
                        pageT: Date.now() - 5000,
                        startE: Date.now() - 5000,
                        tran: 15
                    }
                }
            };
            
            // Fix navigator properties
            Object.defineProperty(navigator, 'webdriver', {get: () => undefined});
            Object.defineProperty(navigator, 'languages', {get: () => ['en-US', 'en']});
            Object.defineProperty(navigator, 'plugins', {
                get: () => {
                    const arr = [
                        {name: 'Chrome PDF Plugin', filename: 'internal-pdf-viewer'},
                        {name: 'Chrome PDF Viewer', filename: 'mhjfbmdgcfjbbpaeojofohoefgiehjai'},
                        {name: 'Native Client', filename: 'internal-nacl-plugin'}
                    ];
                    arr.item = i => arr[i];
                    arr.namedItem = name => arr.find(p => p.name === name);
                    arr.refresh = () => {};
                    return arr;
                }
            });
            
            // Hardware
            Object.defineProperty(navigator, 'hardwareConcurrency', {get: () => 8});
            Object.defineProperty(navigator, 'deviceMemory', {get: () => 8});
            Object.defineProperty(navigator, 'platform', {get: () => 'Win32'});
            
            // Permissions
            const originalQuery = window.navigator.permissions.query;
            window.navigator.permissions.query = (params) => {
                if (params.name === 'notifications') {
                    return Promise.resolve({state: Notification.permission});
                }
                return originalQuery(params);
            };
            
            // WebGL
            const getParameter = WebGLRenderingContext.prototype.getParameter;
            WebGLRenderingContext.prototype.getParameter = function(parameter) {
                if (parameter === 37445) return 'Intel Inc.';
                if (parameter === 37446) return 'Intel Iris OpenGL Engine';
                return getParameter.apply(this, arguments);
            };
            
            // Make functions native
            const nativeToString = Function.prototype.toString;
            Function.prototype.toString = function() {
                if (this === window.chrome) return 'function chrome() { [native code] }';
                if (this === window.chrome.runtime) return 'function runtime() { [native code] }';
                if (this === window.chrome.loadTimes) return 'function loadTimes() { [native code] }';
                if (this === window.chrome.csi) return 'function csi() { [native code] }';
                return nativeToString.call(this);
            };
        """)
        
        # Set viewport
        await page.set_viewport_size({"width": 1920, "height": 1080})
        
        # Set headers
        await page.set_extra_http_headers({
            "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,image/avif,image/webp,image/apng,*/*;q=0.8,application/signed-exchange;v=b3;q=0.7",
            "Accept-Language": "en-US,en;q=0.9",
            "Cache-Control": "no-cache",
            "Pragma": "no-cache",
            "sec-ch-ua": '"Not)A;Brand";v="8", "Chromium";v="138", "Google Chrome";v="138"',
            "sec-ch-ua-mobile": "?0",
            "sec-ch-ua-platform": '"Windows"',
        })
        
        return page
    
    async def navigate_like_human(self, response):
        """Navigate the site like a human would"""
        page = response.meta["playwright_page"]
        
        self.logger.info("🏠 Starting from homepage...")
        
        try:
            # Wait for page to fully load
            await page.wait_for_timeout(random.randint(3000, 5000))
            
            # Check if blocked
            content = await page.content()
            if "403" in content or "access denied" in content.lower():
                self.logger.warning("⚠️ Initial block detected, waiting...")
                await page.wait_for_timeout(10000)
                
                # Try to interact with the page
                await page.mouse.move(random.randint(100, 800), random.randint(100, 600))
                await page.mouse.click(random.randint(100, 800), random.randint(100, 600))
                await page.wait_for_timeout(2000)
            
            # Screenshot homepage
            await page.screenshot(path="homepage.png")
            
            # Human-like behavior: scroll a bit
            self.logger.info("👤 Simulating human behavior...")
            await page.evaluate("window.scrollBy(0, 300)")
            await page.wait_for_timeout(random.randint(1000, 2000))
            await page.evaluate("window.scrollBy(0, -150)")
            await page.wait_for_timeout(random.randint(500, 1000))
            
            # Move mouse randomly
            for _ in range(3):
                x = random.randint(100, 1000)
                y = random.randint(100, 700)
                await page.mouse.move(x, y)
                await page.wait_for_timeout(random.randint(200, 500))
            
            # Try to find and click on "Shop" or "Products" link first
            shop_selectors = [
                'a[href*="/shop"]',
                'a:has-text("Shop")',
                'a:has-text("Products")',
                'button:has-text("Shop")',
                '[class*="shop"]',
                '[class*="menu"] a'
            ]
            
            clicked_shop = False
            for selector in shop_selectors:
                try:
                    element = await page.query_selector(selector)
                    if element:
                        self.logger.info(f"📍 Found shop link: {selector}")
                        await element.hover()
                        await page.wait_for_timeout(random.randint(500, 1000))
                        await element.click()
                        clicked_shop = True
                        await page.wait_for_timeout(random.randint(3000, 5000))
                        break
                except:
                    continue
            
            # Now try to search
            self.logger.info(f"🔍 Looking for search functionality...")
            
            # Try different search approaches
            search_selectors = [
                'input[type="search"]',
                'input[placeholder*="Search"]',
                'input[placeholder*="search"]',
                'input[name="search"]',
                'input[name="q"]',
                'input[aria-label*="Search"]',
                'input[aria-label*="search"]',
                '#search',
                '.search-input',
                '[class*="search"] input',
            ]
            
            search_input = None
            for selector in search_selectors:
                try:
                    search_input = await page.query_selector(selector)
                    if search_input:
                        self.logger.info(f"✓ Found search input: {selector}")
                        break
                except:
                    continue
            
            if search_input:
                # Click on search input
                await search_input.click()
                await page.wait_for_timeout(random.randint(500, 1000))
                
                # Type slowly like a human
                for char in self.search_term:
                    await page.keyboard.type(char)
                    await page.wait_for_timeout(random.randint(50, 200))
                
                await page.wait_for_timeout(500)
                
                # Press Enter
                await page.keyboard.press("Enter")
                self.logger.info("✓ Search submitted")
                
                # Wait for results
                await page.wait_for_timeout(random.randint(5000, 7000))
                
            else:
                # If no search, navigate directly but with delay
                self.logger.info("📱 No search found, navigating to products page...")
                await page.wait_for_timeout(random.randint(2000, 3000))
                
                # Navigate to offers page
                url = f"https://www.shoppersdrugmart.ca/shop/categories/offers/c/FS-Offers?q={self.search_term}"
                await page.goto(url, wait_until="domcontentloaded")
                await page.wait_for_timeout(random.randint(5000, 7000))
            
            # Extract products
            await self.extract_products(page)
            
        except Exception as e:
            self.logger.error(f"❌ Error: {e}")
            await page.screenshot(path="error.png", full_page=True)
        
        finally:
            self.logger.info("🔍 Keeping browser open for debugging...")
            await asyncio.sleep(60)
    
    async def extract_products(self, page):
        """Extract product data from the page"""
        
        # Screenshot current page
        await page.screenshot(path="products_page.png", full_page=True)
        
        # Save HTML
        content = await page.content()
        with open("products_page.html", "w", encoding="utf-8") as f:
            f.write(content)
        
        self.logger.info("📸 Page captured for analysis")
        
        # Try to extract products
        products = await page.evaluate("""
            () => {
                const selectors = [
                    '[data-testid="product-card"]',
                    '.product-card',
                    '.product-item',
                    '[class*="product"]',
                    'article',
                    'a[href*="/products/"]'
                ];
                
                let found = [];
                for (const sel of selectors) {
                    const items = document.querySelectorAll(sel);
                    if (items.length > 0) {
                        found = Array.from(items).slice(0, 10).map(el => ({
                            text: el.innerText || '',
                            html: el.innerHTML.substring(0, 200)
                        }));
                        break;
                    }
                }
                
                return {
                    title: document.title,
                    url: window.location.href,
                    productCount: found.length,
                    products: found
                };
            }
        """)
        
        self.logger.info(f"📊 Found {products.get('productCount', 0)} potential products")
        
        if products.get('products'):
            for i, product in enumerate(products['products']):
                self.logger.info(f"Product {i+1}: {product.get('text', '')[:50]}...")
    
    def errback(self, failure):
        self.logger.error(f"Request failed: {failure}")