from seleniumbase import Driver
import time
import json
import random
import re

# Initialize driver
driver = Driver(uc=True, headless=True)

try:
    print("🎯 Starting API discovery scraper...")
    
    # Navigate to homepage first
    print("🏠 Loading homepage...")
    driver.get("https://www.shoppersdrugmart.ca/")
    time.sleep(3)
    
    # Navigate to search results  
    search_term = "vitamins"
    products_url = f"https://www.shoppersdrugmart.ca/shop/categories/offers/c/FS-Offers?q={search_term}&showInStock=true&page=1&sort=top-rated"
    
    print(f"🛒 Loading products page: {search_term}")
    driver.get(products_url)
    time.sleep(8)
    
    # Get the page source and look for API endpoints or data
    print("🔍 Analyzing page source for API endpoints...")
    page_source = driver.page_source
    
    # Look for common API patterns in the HTML
    api_patterns = [
        r'https?://[^"\']*api[^"\']*',
        r'https?://[^"\']*product[^"\']*',
        r'https?://[^"\']*search[^"\']*',
        r'https?://[^"\']*catalog[^"\']*',
        r'https?://[^"\']*graphql[^"\']*',
        r'/api/[^"\']*',
        r'/v\d+/[^"\']*',
    ]
    
    found_apis = set()
    for pattern in api_patterns:
        matches = re.findall(pattern, page_source, re.IGNORECASE)
        found_apis.update(matches)
    
    print(f"📡 Found {len(found_apis)} potential API endpoints in page source")
    
    # Look for embedded JSON data in script tags
    print("📦 Looking for embedded JSON data...")
    
    script_data = driver.execute_script("""
        const scripts = document.querySelectorAll('script');
        const jsonData = [];
        const potentialAPIs = [];
        
        scripts.forEach((script, index) => {
            const content = script.textContent || script.innerHTML;
            
            // Look for JSON-like structures
            if (content.includes('{') && content.includes('products') || content.includes('items')) {
                try {
                    // Try to extract JSON objects
                    const jsonMatches = content.match(/\\{[^{}]*"[^"]*"[^{}]*\\}/g) || [];
                    jsonMatches.forEach(match => {
                        try {
                            const parsed = JSON.parse(match);
                            if (parsed && (parsed.products || parsed.items || parsed.name)) {
                                jsonData.push({
                                    scriptIndex: index,
                                    data: parsed,
                                    source: 'script_tag'
                                });
                            }
                        } catch (e) {}
                    });
                } catch (e) {}
                
                // Look for API URLs in scripts
                const apiMatches = content.match(/https?:\\/\\/[^"'\\s]*(?:api|product|search|catalog)[^"'\\s]*/gi) || [];
                potentialAPIs.push(...apiMatches);
            }
        });
        
        // Look for window.__data or similar global objects
        const globalData = {};
        ['__NEXT_DATA__', '__INITIAL_STATE__', '__PRELOADED_STATE__', 'APP_DATA', 'INITIAL_DATA'].forEach(key => {
            if (window[key]) {
                globalData[key] = window[key];
            }
        });
        
        return {
            jsonData: jsonData,
            potentialAPIs: [...new Set(potentialAPIs)],
            globalData: globalData,
            pageTitle: document.title,
            url: window.location.href
        };
    """)
    
    print(f"📊 Script analysis results:")
    print(f"  🔗 JSON Objects Found: {len(script_data['jsonData'])}")
    print(f"  🌐 API URLs in Scripts: {len(script_data['potentialAPIs'])}")
    print(f"  📚 Global Data Objects: {len(script_data['globalData'])}")
    
    # Try to make direct API calls to discovered endpoints
    discovered_products = []
    
    # Combine all found API URLs
    all_api_urls = list(found_apis) + script_data['potentialAPIs']
    
    # Test some common API patterns
    base_domain = "https://www.shoppersdrugmart.ca"
    test_apis = [
        f"{base_domain}/api/search?q={search_term}",
        f"{base_domain}/api/products?q={search_term}",
        f"{base_domain}/api/v1/products?query={search_term}",
        f"{base_domain}/api/v1/search?q={search_term}",
        f"{base_domain}/shop/api/search?q={search_term}",
        f"{base_domain}/graphql",
    ]
    
    print("🚀 Testing API endpoints...")
    
    for api_url in test_apis:
        try:
            print(f"  Testing: {api_url}")
            
            # Use the browser to make the request to maintain session
            response_data = driver.execute_script(f"""
                return fetch('{api_url}')
                    .then(response => response.json())
                    .then(data => {{
                        return {{
                            success: true,
                            data: data,
                            status: 200
                        }};
                    }})
                    .catch(error => {{
                        return {{
                            success: false,
                            error: error.message,
                            status: 'error'
                        }};
                    }});
            """)
            
            if response_data and response_data.get('success'):
                data = response_data['data']
                print(f"    ✅ Success! Got data from {api_url}")
                
                # Look for products in the response
                if isinstance(data, dict):
                    product_keys = ['products', 'items', 'results', 'data']
                    for key in product_keys:
                        if key in data and isinstance(data[key], list):
                            products = data[key]
                            print(f"    📦 Found {len(products)} items in '{key}'")
                            
                            for product in products:
                                discovered_products.append({
                                    'source_api': api_url,
                                    'source_key': key,
                                    'data': product
                                })
                            break
            else:
                print(f"    ❌ Failed: {response_data.get('error', 'Unknown error')}")
                
        except Exception as e:
            print(f"    ❌ Error testing {api_url}: {e}")
        
        time.sleep(0.5)  # Be respectful
    
    # Look for product data in global objects
    products_from_global = []
    for key, global_obj in script_data['globalData'].items():
        if isinstance(global_obj, dict):
            def find_products_recursive(obj, path=""):
                found = []
                if isinstance(obj, dict):
                    for k, v in obj.items():
                        new_path = f"{path}.{k}" if path else k
                        if k in ['products', 'items', 'results'] and isinstance(v, list):
                            for item in v:
                                if isinstance(item, dict) and any(field in item for field in ['name', 'title', 'price', 'id']):
                                    found.append({
                                        'source': f'global.{key}',
                                        'path': new_path,
                                        'data': item
                                    })
                        elif isinstance(v, (dict, list)):
                            found.extend(find_products_recursive(v, new_path))
                elif isinstance(obj, list):
                    for i, item in enumerate(obj):
                        found.extend(find_products_recursive(item, f"{path}[{i}]"))
                return found
            
            products = find_products_recursive(global_obj)
            if products:
                print(f"📦 Found {len(products)} products in global.{key}")
                products_from_global.extend(products)
    
    # Compile final results
    all_products = discovered_products + products_from_global
    
    final_data = {
        "search_term": search_term,
        "extraction_method": "api_discovery_and_direct_calls",
        "extraction_timestamp": time.strftime("%Y-%m-%d %H:%M:%S"),
        "page_title": script_data.get('pageTitle'),
        "page_url": script_data.get('url'),
        "discovery_summary": {
            "api_urls_from_source": len(found_apis),
            "api_urls_from_scripts": len(script_data['potentialAPIs']),
            "json_objects_in_scripts": len(script_data['jsonData']),
            "global_data_objects": len(script_data['globalData']),
            "total_products_found": len(all_products)
        },
        "discovered_apis": {
            "from_source": list(found_apis),
            "from_scripts": script_data['potentialAPIs'],
            "tested_apis": test_apis
        },
        "products": all_products,
        "script_json_data": script_data['jsonData'],
        "global_data_keys": list(script_data['globalData'].keys())
    }
    
    # Save results
    with open("shoppers_api_discovery.json", "w", encoding="utf-8") as f:
        json.dump(final_data, f, indent=2, ensure_ascii=False)
    
    print(f"\n📈 FINAL RESULTS:")
    print(f"  🔍 API URLs Discovered: {len(found_apis) + len(script_data['potentialAPIs'])}")
    print(f"  📦 Products Found: {len(all_products)}")
    print(f"  💾 Data saved to: shoppers_api_discovery.json")
    
    if all_products:
        print(f"\n🎯 Sample Products:")
        for i, product in enumerate(all_products[:5]):
            print(f"  Product {i+1} (from {product['source']}):")
            data = product['data']
            if isinstance(data, dict):
                name = data.get('name') or data.get('title') or 'No name'
                price = data.get('price') or data.get('currentPrice') or 'No price'
                print(f"    Name: {name}")
                print(f"    Price: {price}")
    
    # Save screenshot
    driver.save_screenshot("api_discovery_screenshot.png")
    print("📸 Screenshot saved")

except Exception as e:
    print(f"❌ Error: {e}")
    import traceback
    traceback.print_exc()
    driver.save_screenshot("api_discovery_error.png")

finally:
    driver.quit()
    print("🔚 Browser closed")