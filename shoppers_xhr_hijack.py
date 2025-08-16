from seleniumbase import Driver
import time
import json
import random

# Initialize driver
driver = Driver(uc=True, headless=True)

try:
    print("🎯 Starting XHR hijacking scraper...")
    
    # Set up request interception BEFORE navigating
    print("⚡ Setting up network interception...")
    
    # Enable request interception
    driver.execute_cdp_cmd('Network.enable', {})
    driver.execute_cdp_cmd('Runtime.enable', {})
    
    # List to store captured API responses
    captured_data = []
    
    # JavaScript to intercept XHR and fetch requests
    xhr_intercept_script = """
    window.capturedRequests = [];
    window.capturedResponses = [];
    
    // Intercept XMLHttpRequest
    const originalXHROpen = XMLHttpRequest.prototype.open;
    const originalXHRSend = XMLHttpRequest.prototype.send;
    
    XMLHttpRequest.prototype.open = function(method, url, async, user, password) {
        this._method = method;
        this._url = url;
        return originalXHROpen.apply(this, arguments);
    };
    
    XMLHttpRequest.prototype.send = function(data) {
        const xhr = this;
        
        // Capture request
        if (xhr._url && (xhr._url.includes('api') || xhr._url.includes('product') || xhr._url.includes('search'))) {
            window.capturedRequests.push({
                method: xhr._method,
                url: xhr._url,
                data: data,
                timestamp: new Date().toISOString()
            });
        }
        
        // Intercept response
        const originalOnReadyStateChange = xhr.onreadystatechange;
        xhr.onreadystatechange = function() {
            if (xhr.readyState === 4 && xhr.status === 200) {
                if (xhr._url && (xhr._url.includes('api') || xhr._url.includes('product') || xhr._url.includes('search'))) {
                    try {
                        const responseData = JSON.parse(xhr.responseText);
                        window.capturedResponses.push({
                            url: xhr._url,
                            method: xhr._method,
                            status: xhr.status,
                            response: responseData,
                            timestamp: new Date().toISOString()
                        });
                        console.log('🎯 Captured API response:', xhr._url);
                    } catch (e) {
                        // Not JSON, skip
                    }
                }
            }
            if (originalOnReadyStateChange) {
                return originalOnReadyStateChange.apply(this, arguments);
            }
        };
        
        return originalXHRSend.apply(this, arguments);
    };
    
    // Intercept fetch API
    const originalFetch = window.fetch;
    window.fetch = function(input, init) {
        const url = typeof input === 'string' ? input : input.url;
        const method = (init && init.method) || 'GET';
        
        // Capture request
        if (url && (url.includes('api') || url.includes('product') || url.includes('search'))) {
            window.capturedRequests.push({
                method: method,
                url: url,
                data: init ? init.body : null,
                timestamp: new Date().toISOString()
            });
        }
        
        return originalFetch.apply(this, arguments).then(response => {
            if (url && (url.includes('api') || url.includes('product') || url.includes('search')) && response.ok) {
                response.clone().json().then(data => {
                    window.capturedResponses.push({
                        url: url,
                        method: method,
                        status: response.status,
                        response: data,
                        timestamp: new Date().toISOString()
                    });
                    console.log('🎯 Captured fetch response:', url);
                }).catch(() => {
                    // Not JSON, skip
                });
            }
            return response;
        });
    };
    
    console.log('✅ XHR/Fetch interception setup complete');
    """
    
    # Navigate to homepage first
    print("🏠 Navigating to homepage...")
    driver.get("https://www.shoppersdrugmart.ca/")
    
    # Inject the interception script
    driver.execute_script(xhr_intercept_script)
    
    # Wait and simulate human behavior
    time.sleep(random.uniform(3, 5))
    driver.execute_script("window.scrollBy(0, 300)")
    time.sleep(1)
    
    # Navigate to products page
    search_term = "vitamins"
    products_url = f"https://www.shoppersdrugmart.ca/shop/categories/offers/c/FS-Offers?q={search_term}&showInStock=true&page=1&sort=top-rated"
    
    print(f"🛒 Navigating to products page: {search_term}")
    driver.get(products_url)
    
    # Wait for page to load and API calls to complete
    print("⏳ Waiting for API calls to complete...")
    time.sleep(8)
    
    # Scroll to trigger lazy loading of more products
    for i in range(3):
        driver.execute_script(f"window.scrollTo(0, {(i+1) * 1000})")
        time.sleep(2)
    
    # Extract captured API responses
    print("📡 Extracting captured API data...")
    
    captured_responses = driver.execute_script("return window.capturedResponses || [];")
    captured_requests = driver.execute_script("return window.capturedRequests || [];")
    
    print(f"📊 Captured {len(captured_requests)} requests and {len(captured_responses)} responses")
    
    # Analyze and extract product data from responses
    all_products = []
    product_apis = []
    
    for response_data in captured_responses:
        url = response_data['url']
        response = response_data['response']
        
        print(f"🔍 Analyzing API: {url}")
        
        # Look for product data in the response
        if isinstance(response, dict):
            # Common patterns for product data
            product_data = None
            
            # Check various possible structures
            if 'products' in response:
                product_data = response['products']
            elif 'items' in response:
                product_data = response['items']
            elif 'results' in response:
                product_data = response['results']
            elif 'data' in response and isinstance(response['data'], list):
                product_data = response['data']
            elif 'data' in response and 'products' in response['data']:
                product_data = response['data']['products']
            elif 'data' in response and 'items' in response['data']:
                product_data = response['data']['items']
            elif isinstance(response, list):
                product_data = response
            
            # If we found product-like data
            if product_data and isinstance(product_data, list) and len(product_data) > 0:
                # Check if items look like products
                sample_item = product_data[0]
                if isinstance(sample_item, dict):
                    # Look for product-like fields
                    product_fields = ['name', 'title', 'price', 'id', 'sku', 'brand', 'description']
                    if any(field in sample_item for field in product_fields):
                        print(f"✅ Found {len(product_data)} products in API: {url}")
                        
                        product_apis.append({
                            'url': url,
                            'product_count': len(product_data),
                            'sample_fields': list(sample_item.keys())[:10]
                        })
                        
                        # Process products
                        for idx, product in enumerate(product_data):
                            if isinstance(product, dict):
                                # Extract common product fields
                                clean_product = {
                                    'source_api': url,
                                    'position': len(all_products) + 1,
                                    'api_index': idx,
                                    'id': product.get('id') or product.get('sku') or product.get('productId'),
                                    'name': product.get('name') or product.get('title') or product.get('productName'),
                                    'brand': product.get('brand') or product.get('manufacturer'),
                                    'description': product.get('description') or product.get('shortDescription'),
                                    'price': product.get('price') or product.get('currentPrice') or product.get('salePrice'),
                                    'original_price': product.get('originalPrice') or product.get('regularPrice') or product.get('listPrice'),
                                    'currency': product.get('currency', 'CAD'),
                                    'availability': product.get('availability') or product.get('inStock') or product.get('stock'),
                                    'image': product.get('image') or product.get('imageUrl') or product.get('thumbnail'),
                                    'url': product.get('url') or product.get('productUrl') or product.get('link'),
                                    'rating': product.get('rating') or product.get('averageRating'),
                                    'reviews': product.get('reviewCount') or product.get('numberOfReviews'),
                                    'category': product.get('category') or product.get('categoryName'),
                                    'raw_data': product  # Keep original for reference
                                }
                                
                                # Only add if we have meaningful data
                                if clean_product['name'] or clean_product['id']:
                                    all_products.append(clean_product)
    
    # Save results
    output_data = {
        "search_term": search_term,
        "extraction_method": "xhr_hijacking",
        "extraction_timestamp": time.strftime("%Y-%m-%d %H:%M:%S"),
        "total_api_requests": len(captured_requests),
        "total_api_responses": len(captured_responses),
        "product_apis_found": product_apis,
        "total_products_extracted": len(all_products),
        "products": all_products,
        "captured_requests": captured_requests,  # For debugging
        "captured_responses_metadata": [
            {
                'url': r['url'], 
                'method': r['method'], 
                'status': r['status'],
                'response_keys': list(r['response'].keys()) if isinstance(r['response'], dict) else 'not_dict'
            } 
            for r in captured_responses
        ]
    }
    
    # Save to file
    with open("shoppers_xhr_data.json", "w", encoding="utf-8") as f:
        json.dump(output_data, f, indent=2, ensure_ascii=False)
    
    print(f"💾 Saved {len(all_products)} products to shoppers_xhr_data.json")
    
    # Display summary
    print(f"\n📈 SUMMARY:")
    print(f"  🔗 API Requests Captured: {len(captured_requests)}")
    print(f"  📡 API Responses Captured: {len(captured_responses)}")
    print(f"  🎯 Product APIs Found: {len(product_apis)}")
    print(f"  📦 Total Products Extracted: {len(all_products)}")
    
    if product_apis:
        print(f"\n🔍 Product APIs:")
        for api in product_apis:
            print(f"  • {api['url']} ({api['product_count']} products)")
            print(f"    Fields: {', '.join(api['sample_fields'])}")
    
    if all_products:
        print(f"\n📦 Sample Products:")
        for i, product in enumerate(all_products[:5]):
            print(f"\n  Product {i+1}:")
            print(f"    ID: {product['id']}")
            print(f"    Name: {product['name']}")
            print(f"    Brand: {product['brand']}")
            print(f"    Price: {product['price']}")
            print(f"    Original Price: {product['original_price']}")
            print(f"    URL: {product['url']}")
    
    # Save debug screenshot
    driver.save_screenshot("xhr_hijack_screenshot.png")
    print("📸 Screenshot saved")
    
    print("🎉 XHR hijacking completed!")

except Exception as e:
    print(f"❌ Error: {e}")
    driver.save_screenshot("xhr_error_screenshot.png")
    
finally:
    driver.quit()
    print("🔚 Browser closed")