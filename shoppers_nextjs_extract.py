from seleniumbase import Driver
import time
import json
import random

# Initialize driver
driver = Driver(uc=True, headless=True)

try:
    print("🎯 Extracting from Next.js __NEXT_DATA__...")
    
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
    
    # Extract Next.js data and analyze it thoroughly
    print("📦 Extracting __NEXT_DATA__ and other global objects...")
    
    nextjs_data = driver.execute_script("""
        function findProductsRecursively(obj, path = "", maxDepth = 10, currentDepth = 0) {
            if (currentDepth > maxDepth) return [];
            
            let results = [];
            
            if (Array.isArray(obj)) {
                obj.forEach((item, index) => {
                    const newPath = path ? `${path}[${index}]` : `[${index}]`;
                    
                    // Check if this item looks like a product
                    if (typeof item === 'object' && item !== null) {
                        const keys = Object.keys(item);
                        const hasProductFields = keys.some(key => 
                            ['name', 'title', 'productName', 'displayName', 'price', 'currentPrice', 
                             'salePrice', 'regularPrice', 'id', 'productId', 'sku', 'code', 'brand',
                             'manufacturer', 'description', 'shortDescription', 'image', 'imageUrl',
                             'thumbnail', 'category', 'categoryName', 'inStock', 'availability'].includes(key)
                        );
                        
                        if (hasProductFields || keys.length > 5) {
                            results.push({
                                path: newPath,
                                data: item,
                                keys: keys,
                                isLikelyProduct: hasProductFields,
                                keyCount: keys.length
                            });
                        }
                        
                        // Continue searching recursively
                        results.push(...findProductsRecursively(item, newPath, maxDepth, currentDepth + 1));
                    }
                });
            } else if (typeof obj === 'object' && obj !== null) {
                Object.keys(obj).forEach(key => {
                    const value = obj[key];
                    const newPath = path ? `${path}.${key}` : key;
                    
                    // If this key suggests products
                    if (['products', 'items', 'results', 'data', 'list', 'catalog', 'inventory', 
                         'productList', 'searchResults', 'content'].includes(key.toLowerCase())) {
                        if (Array.isArray(value) && value.length > 0) {
                            console.log(`Found potential product array at: ${newPath} (${value.length} items)`);
                            
                            // Add all items from this array
                            value.forEach((item, index) => {
                                if (typeof item === 'object' && item !== null) {
                                    results.push({
                                        path: `${newPath}[${index}]`,
                                        data: item,
                                        keys: Object.keys(item),
                                        isLikelyProduct: true,
                                        keyCount: Object.keys(item).length,
                                        sourceArray: key
                                    });
                                }
                            });
                        }
                    }
                    
                    // Continue recursing
                    if ((typeof value === 'object' && value !== null) || Array.isArray(value)) {
                        results.push(...findProductsRecursively(value, newPath, maxDepth, currentDepth + 1));
                    }
                });
            }
            
            return results;
        }
        
        // Get all global data
        const globalData = {
            nextData: window.__NEXT_DATA__ || null,
            initialState: window.__INITIAL_STATE__ || null,
            preloadedState: window.__PRELOADED_STATE__ || null,
            appData: window.APP_DATA || null,
            pageData: window.PAGE_DATA || null
        };
        
        console.log('Global data objects found:', Object.keys(globalData).filter(k => globalData[k] !== null));
        
        // Find products in all global objects
        let allProducts = [];
        
        Object.keys(globalData).forEach(dataKey => {
            if (globalData[dataKey]) {
                console.log(`Analyzing ${dataKey}...`);
                const products = findProductsRecursively(globalData[dataKey], dataKey);
                
                if (products.length > 0) {
                    console.log(`Found ${products.length} potential products in ${dataKey}`);
                    allProducts.push(...products);
                }
            }
        });
        
        // Also check if there are any other global objects with product-like data
        const additionalGlobals = {};
        ['dataLayer', 'gtag', 'analytics', 'ecommerce', 'productData', 'catalogData'].forEach(name => {
            if (window[name]) {
                additionalGlobals[name] = window[name];
            }
        });
        
        Object.keys(additionalGlobals).forEach(key => {
            const products = findProductsRecursively(additionalGlobals[key], `window.${key}`);
            if (products.length > 0) {
                console.log(`Found ${products.length} products in window.${key}`);
                allProducts.push(...products);
            }
        });
        
        // Return comprehensive results
        return {
            totalProductsFound: allProducts.length,
            productsBySource: allProducts.reduce((acc, product) => {
                const source = product.path.split('.')[0] || product.path.split('[')[0];
                if (!acc[source]) acc[source] = [];
                acc[source].push(product);
                return acc;
            }, {}),
            allProducts: allProducts,
            globalDataStructure: Object.keys(globalData).reduce((acc, key) => {
                if (globalData[key]) {
                    acc[key] = {
                        type: Array.isArray(globalData[key]) ? 'array' : typeof globalData[key],
                        keys: typeof globalData[key] === 'object' ? Object.keys(globalData[key]).slice(0, 10) : []
                    };
                }
                return acc;
            }, {}),
            pageInfo: {
                title: document.title,
                url: window.location.href,
                timestamp: new Date().toISOString()
            }
        };
    """)
    
    print(f"📊 Next.js Data Extraction Results:")
    print(f"  🔍 Total Products Found: {nextjs_data['totalProductsFound']}")
    print(f"  📚 Sources: {list(nextjs_data['productsBySource'].keys())}")
    print(f"  🌐 Global Objects: {list(nextjs_data['globalDataStructure'].keys())}")
    
    # Process and clean the products
    clean_products = []
    
    for source, products in nextjs_data['productsBySource'].items():
        print(f"\n📦 Processing {len(products)} products from {source}:")
        
        for i, product_info in enumerate(products):
            product_data = product_info['data']
            
            if isinstance(product_data, dict):
                # Extract common product fields
                clean_product = {
                    'source': source,
                    'path': product_info['path'],
                    'position': len(clean_products) + 1,
                    'is_likely_product': product_info.get('isLikelyProduct', False),
                    'key_count': product_info.get('keyCount', 0),
                    
                    # Standard product fields
                    'id': (product_data.get('id') or product_data.get('productId') or 
                           product_data.get('sku') or product_data.get('code')),
                    'name': (product_data.get('name') or product_data.get('title') or 
                             product_data.get('productName') or product_data.get('displayName')),
                    'brand': (product_data.get('brand') or product_data.get('manufacturer') or
                              product_data.get('brandName')),
                    'description': (product_data.get('description') or 
                                  product_data.get('shortDescription') or 
                                  product_data.get('longDescription')),
                    'price': (product_data.get('price') or product_data.get('currentPrice') or 
                             product_data.get('salePrice') or product_data.get('regularPrice')),
                    'original_price': (product_data.get('originalPrice') or 
                                     product_data.get('regularPrice') or 
                                     product_data.get('listPrice')),
                    'currency': product_data.get('currency', 'CAD'),
                    'availability': (product_data.get('availability') or 
                                   product_data.get('inStock') or 
                                   product_data.get('stockStatus')),
                    'image': (product_data.get('image') or product_data.get('imageUrl') or 
                             product_data.get('thumbnail') or product_data.get('picture')),
                    'url': (product_data.get('url') or product_data.get('productUrl') or 
                           product_data.get('link') or product_data.get('href')),
                    'category': (product_data.get('category') or 
                               product_data.get('categoryName') or 
                               product_data.get('categoryPath')),
                    'rating': (product_data.get('rating') or 
                             product_data.get('averageRating') or 
                             product_data.get('starRating')),
                    'reviews': (product_data.get('reviewCount') or 
                              product_data.get('numberOfReviews') or 
                              product_data.get('reviewsCount')),
                    
                    # Keep the raw data for reference
                    'raw_data': product_data,
                    'available_keys': list(product_data.keys())
                }
                
                # Only add if we have some meaningful data
                if (clean_product['name'] or clean_product['id'] or 
                    clean_product['price'] or clean_product['key_count'] > 3):
                    clean_products.append(clean_product)
                    
                    # Print sample for first few products
                    if len(clean_products) <= 10:
                        print(f"  Product {len(clean_products)}:")
                        print(f"    ID: {clean_product['id']}")
                        print(f"    Name: {clean_product['name']}")
                        print(f"    Brand: {clean_product['brand']}")
                        print(f"    Price: {clean_product['price']}")
                        print(f"    Keys: {clean_product['key_count']} ({', '.join(clean_product['available_keys'][:5])}...)")
    
    # Save comprehensive results
    final_data = {
        "search_term": search_term,
        "extraction_method": "nextjs_global_data_extraction",
        "extraction_timestamp": nextjs_data['pageInfo']['timestamp'],
        "page_title": nextjs_data['pageInfo']['title'],
        "page_url": nextjs_data['pageInfo']['url'],
        "extraction_summary": {
            "total_raw_products_found": nextjs_data['totalProductsFound'],
            "total_clean_products": len(clean_products),
            "sources_found": list(nextjs_data['productsBySource'].keys()),
            "global_objects": list(nextjs_data['globalDataStructure'].keys())
        },
        "global_data_structure": nextjs_data['globalDataStructure'],
        "products_by_source": {
            source: len(products) 
            for source, products in nextjs_data['productsBySource'].items()
        },
        "clean_products": clean_products,
        "raw_extraction_data": nextjs_data  # Keep for debugging
    }
    
    # Save to file
    with open("shoppers_nextjs_products.json", "w", encoding="utf-8") as f:
        json.dump(final_data, f, indent=2, ensure_ascii=False)
    
    print(f"\n🎉 EXTRACTION COMPLETE!")
    print(f"  💾 Saved {len(clean_products)} clean products to shoppers_nextjs_products.json")
    print(f"  📊 Raw data: {nextjs_data['totalProductsFound']} total items found")
    print(f"  🎯 Sources: {', '.join(list(nextjs_data['productsBySource'].keys()))}")
    
    if clean_products:
        print(f"\n🛒 Top Products Found:")
        for i, product in enumerate(clean_products[:5]):
            print(f"  {i+1}. {product['name'] or 'No name'}")
            print(f"     Brand: {product['brand'] or 'No brand'}")
            print(f"     Price: {product['price'] or 'No price'}")
            print(f"     ID: {product['id'] or 'No ID'}")
    
    # Save screenshot
    driver.save_screenshot("nextjs_extraction_screenshot.png")
    print("📸 Screenshot saved")

except Exception as e:
    print(f"❌ Error: {e}")
    import traceback
    traceback.print_exc()
    driver.save_screenshot("nextjs_extraction_error.png")

finally:
    driver.quit()
    print("🔚 Browser closed")