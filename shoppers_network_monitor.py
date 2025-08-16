from seleniumbase import Driver
from selenium.webdriver.common.by import By
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC
import time
import json
import random

# Initialize driver with network logging enabled
options = {
    'args': ['--enable-logging', '--log-level=0', '--enable-network-service-logging']
}

driver = Driver(uc=True, headless=True, chromium_arg=options['args'])

try:
    print("🌐 Starting network monitoring scraper...")
    
    # Enable network domain for DevTools
    driver.execute_cdp_cmd('Network.enable', {})
    driver.execute_cdp_cmd('Runtime.enable', {})
    driver.execute_cdp_cmd('Page.enable', {})
    
    # Storage for captured requests
    network_requests = []
    api_responses = []
    
    # Enhanced JavaScript injection for comprehensive monitoring
    comprehensive_monitor = """
    // More comprehensive monitoring
    window.networkMonitor = {
        requests: [],
        responses: [],
        logs: []
    };
    
    // Monitor all network activity
    const observer = new PerformanceObserver((list) => {
        for (const entry of list.getEntries()) {
            if (entry.name && (
                entry.name.includes('api') || 
                entry.name.includes('product') || 
                entry.name.includes('search') ||
                entry.name.includes('graphql') ||
                entry.name.includes('/v1/') ||
                entry.name.includes('/v2/') ||
                entry.name.includes('json')
            )) {
                window.networkMonitor.requests.push({
                    name: entry.name,
                    type: entry.initiatorType,
                    startTime: entry.startTime,
                    duration: entry.duration,
                    size: entry.transferSize
                });
                console.log('📡 Network entry:', entry.name);
            }
        }
    });
    observer.observe({entryTypes: ['resource']});
    
    // Enhanced XHR monitoring
    const originalXHR = window.XMLHttpRequest;
    window.XMLHttpRequest = function() {
        const xhr = new originalXHR();
        const originalOpen = xhr.open;
        const originalSend = xhr.send;
        
        xhr.open = function(method, url, ...args) {
            this._method = method;
            this._url = url;
            
            // Log all requests
            window.networkMonitor.logs.push(`XHR ${method}: ${url}`);
            console.log(`🔍 XHR ${method}: ${url}`);
            
            return originalOpen.call(this, method, url, ...args);
        };
        
        xhr.send = function(data) {
            const startTime = Date.now();
            
            const originalReadyState = xhr.onreadystatechange;
            xhr.onreadystatechange = function() {
                if (xhr.readyState === 4) {
                    const duration = Date.now() - startTime;
                    
                    window.networkMonitor.logs.push(`XHR Response: ${xhr.status} ${xhr._url} (${duration}ms)`);
                    console.log(`📥 XHR Response: ${xhr.status} ${xhr._url} (${duration}ms)`);
                    
                    if (xhr.status === 200 && xhr.responseText) {
                        try {
                            const responseData = JSON.parse(xhr.responseText);
                            window.networkMonitor.responses.push({
                                url: xhr._url,
                                method: xhr._method,
                                status: xhr.status,
                                response: responseData,
                                responseText: xhr.responseText.substring(0, 1000) + '...',
                                timestamp: new Date().toISOString(),
                                duration: duration
                            });
                            console.log('✅ Captured XHR JSON response:', xhr._url);
                        } catch (e) {
                            window.networkMonitor.responses.push({
                                url: xhr._url,
                                method: xhr._method,
                                status: xhr.status,
                                responseText: xhr.responseText.substring(0, 500),
                                timestamp: new Date().toISOString(),
                                duration: duration,
                                error: 'Non-JSON response'
                            });
                        }
                    }
                }
                
                if (originalReadyState) {
                    return originalReadyState.call(this);
                }
            };
            
            return originalSend.call(this, data);
        };
        
        return xhr;
    };
    
    // Enhanced Fetch monitoring
    const originalFetch = window.fetch;
    window.fetch = function(input, init = {}) {
        const url = typeof input === 'string' ? input : input.url;
        const method = init.method || 'GET';
        const startTime = Date.now();
        
        window.networkMonitor.logs.push(`Fetch ${method}: ${url}`);
        console.log(`🚀 Fetch ${method}: ${url}`);
        
        return originalFetch(input, init).then(response => {
            const duration = Date.now() - startTime;
            
            window.networkMonitor.logs.push(`Fetch Response: ${response.status} ${url} (${duration}ms)`);
            console.log(`📥 Fetch Response: ${response.status} ${url} (${duration}ms)`);
            
            if (response.ok) {
                const clonedResponse = response.clone();
                clonedResponse.text().then(text => {
                    try {
                        const jsonData = JSON.parse(text);
                        window.networkMonitor.responses.push({
                            url: url,
                            method: method,
                            status: response.status,
                            response: jsonData,
                            responseText: text.substring(0, 1000) + '...',
                            timestamp: new Date().toISOString(),
                            duration: duration
                        });
                        console.log('✅ Captured Fetch JSON response:', url);
                    } catch (e) {
                        window.networkMonitor.responses.push({
                            url: url,
                            method: method,
                            status: response.status,
                            responseText: text.substring(0, 500),
                            timestamp: new Date().toISOString(),
                            duration: duration,
                            error: 'Non-JSON response'
                        });
                    }
                });
            }
            
            return response;
        });
    };
    
    // Monitor window.performance for API calls
    setInterval(() => {
        const entries = performance.getEntriesByType('resource');
        entries.forEach(entry => {
            if (entry.name && !window.networkMonitor.requests.some(r => r.name === entry.name)) {
                if (entry.name.includes('api') || 
                    entry.name.includes('product') || 
                    entry.name.includes('search') ||
                    entry.name.includes('graphql') ||
                    entry.name.includes('.json')) {
                    
                    window.networkMonitor.requests.push({
                        name: entry.name,
                        type: entry.initiatorType,
                        startTime: entry.startTime,
                        duration: entry.duration,
                        size: entry.transferSize || 0
                    });
                    console.log('🔍 Performance API found:', entry.name);
                }
            }
        });
    }, 1000);
    
    console.log('🎯 Comprehensive network monitoring active');
    """
    
    # Navigate to homepage and inject monitoring
    print("🏠 Loading homepage...")
    driver.get("https://www.shoppersdrugmart.ca/")
    
    # Inject the comprehensive monitoring script
    driver.execute_script(comprehensive_monitor)
    
    # Wait a bit for initial load
    time.sleep(3)
    
    # Navigate to search results
    search_term = "vitamins"
    products_url = f"https://www.shoppersdrugmart.ca/shop/categories/offers/c/FS-Offers?q={search_term}&showInStock=true&page=1&sort=top-rated"
    
    print(f"🛒 Loading products page: {search_term}")
    driver.get(products_url)
    
    # Wait for page to load completely
    print("⏳ Waiting for page to load...")
    time.sleep(8)
    
    # Try to wait for products to load
    try:
        WebDriverWait(driver, 10).until(
            EC.presence_of_element_located((By.CSS_SELECTOR, "[data-testid='product-grid'], .product-card, [class*='product']"))
        )
        print("✅ Products container found")
    except:
        print("⚠️ Products container not found, continuing...")
    
    # Scroll to trigger more API calls
    print("📜 Scrolling to load more content...")
    for i in range(5):
        driver.execute_script(f"window.scrollTo(0, {i * 800})")
        time.sleep(2)
        
        # Check for new network activity after each scroll
        current_logs = driver.execute_script("return window.networkMonitor.logs.length || 0")
        print(f"  Scroll {i+1}: {current_logs} network events")
    
    # Let everything finish loading
    time.sleep(5)
    
    # Extract all monitoring data
    print("📊 Extracting monitoring data...")
    
    monitoring_data = driver.execute_script("""
        return {
            requests: window.networkMonitor?.requests || [],
            responses: window.networkMonitor?.responses || [],
            logs: window.networkMonitor?.logs || [],
            performanceEntries: performance.getEntriesByType('resource').map(entry => ({
                name: entry.name,
                type: entry.initiatorType,
                duration: entry.duration,
                size: entry.transferSize
            })).filter(entry => 
                entry.name.includes('api') || 
                entry.name.includes('product') || 
                entry.name.includes('search') ||
                entry.name.includes('graphql') ||
                entry.name.includes('.json') ||
                entry.name.includes('shop') ||
                entry.name.includes('catalog')
            ),
            pageTitle: document.title,
            url: window.location.href,
            timestamp: new Date().toISOString()
        }
    """)
    
    print(f"📈 Monitoring Results:")
    print(f"  🔗 Monitored Requests: {len(monitoring_data.get('requests', []))}")
    print(f"  📡 API Responses: {len(monitoring_data.get('responses', []))}")
    print(f"  📝 Network Logs: {len(monitoring_data.get('logs', []))}")
    print(f"  ⚡ Performance Entries: {len(monitoring_data.get('performanceEntries', []))}")
    
    # Also check browser network logs
    logs = driver.get_log('performance')
    network_logs = []
    for log in logs:
        message = log.get('message', '')
        if 'Network.' in message or 'api' in message.lower():
            network_logs.append(log)
    
    print(f"  🌐 Browser Network Logs: {len(network_logs)}")
    
    # Process responses for product data
    all_products = []
    product_sources = []
    
    for response_data in monitoring_data.get('responses', []):
        if 'response' in response_data and isinstance(response_data['response'], dict):
            response = response_data['response']
            url = response_data['url']
            
            # Look for product arrays in various structures
            product_candidates = []
            
            def find_product_arrays(obj, path=""):
                if isinstance(obj, dict):
                    for key, value in obj.items():
                        new_path = f"{path}.{key}" if path else key
                        if isinstance(value, list) and len(value) > 0:
                            # Check if this looks like a product array
                            if len(value) > 2:  # At least 3 items
                                sample = value[0] if isinstance(value[0], dict) else {}
                                if any(field in str(sample).lower() for field in ['name', 'title', 'price', 'product', 'id', 'sku']):
                                    product_candidates.append((new_path, value))
                        elif isinstance(value, (dict, list)):
                            find_product_arrays(value, new_path)
                elif isinstance(obj, list):
                    for i, item in enumerate(obj):
                        find_product_arrays(item, f"{path}[{i}]")
            
            find_product_arrays(response)
            
            if product_candidates:
                print(f"🎯 Found product data in {url}")
                product_sources.append({
                    'url': url,
                    'candidates': [(path, len(products)) for path, products in product_candidates]
                })
                
                # Take the largest product array
                best_candidate = max(product_candidates, key=lambda x: len(x[1]))
                products = best_candidate[1]
                
                for idx, product in enumerate(products[:50]):  # Limit to 50 products
                    if isinstance(product, dict):
                        all_products.append({
                            'source_url': url,
                            'source_path': best_candidate[0],
                            'position': len(all_products) + 1,
                            'raw_data': product
                        })
    
    # Save comprehensive results
    final_data = {
        "search_term": search_term,
        "extraction_method": "comprehensive_network_monitoring",
        "extraction_timestamp": monitoring_data.get('timestamp'),
        "page_title": monitoring_data.get('pageTitle'),
        "page_url": monitoring_data.get('url'),
        "monitoring_summary": {
            "total_requests": len(monitoring_data.get('requests', [])),
            "total_responses": len(monitoring_data.get('responses', [])),
            "total_logs": len(monitoring_data.get('logs', [])),
            "performance_entries": len(monitoring_data.get('performanceEntries', [])),
            "browser_network_logs": len(network_logs)
        },
        "product_sources": product_sources,
        "total_products": len(all_products),
        "products": all_products,
        "network_data": monitoring_data,
        "browser_logs": network_logs[:50]  # Limit logs
    }
    
    # Save to file
    with open("shoppers_network_monitor.json", "w", encoding="utf-8") as f:
        json.dump(final_data, f, indent=2, ensure_ascii=False)
    
    print(f"💾 Saved comprehensive data to shoppers_network_monitor.json")
    print(f"📦 Extracted {len(all_products)} products total")
    
    if product_sources:
        print(f"\n🔍 Product Data Sources Found:")
        for source in product_sources:
            print(f"  • {source['url']}")
            for path, count in source['candidates']:
                print(f"    └─ {path}: {count} items")
    
    # Show some network activity
    print(f"\n📡 Sample Network Activity:")
    for log in monitoring_data.get('logs', [])[:10]:
        print(f"  • {log}")
    
    # Save screenshot
    driver.save_screenshot("network_monitor_screenshot.png")
    print("📸 Screenshot saved")

except Exception as e:
    print(f"❌ Error: {e}")
    import traceback
    traceback.print_exc()
    driver.save_screenshot("network_monitor_error.png")

finally:
    driver.quit()
    print("🔚 Browser closed")