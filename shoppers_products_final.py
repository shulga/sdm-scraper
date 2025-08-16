from seleniumbase import Driver
import time
import json

# Initialize driver
driver = Driver(uc=True, headless=True)

try:
    print("🎯 Final attempt: Extracting actual product data...")
    
    # Navigate directly to products page
    search_term = "vitamins"
    products_url = f"https://www.shoppersdrugmart.ca/shop/categories/offers/c/FS-Offers?q={search_term}&showInStock=true&page=1&sort=top-rated"
    
    print(f"🛒 Loading products page: {search_term}")
    driver.get(products_url)
    time.sleep(10)  # Wait longer for all data to load
    
    # Extract and analyze the Next.js data more systematically
    print("🔍 Deep diving into Next.js data structure...")
    
    extraction_result = driver.execute_script("""
        function deepSearch(obj, searchTerms, currentPath = '', maxDepth = 20, currentDepth = 0) {
            if (currentDepth > maxDepth) return [];
            
            let findings = [];
            
            if (typeof obj !== 'object' || obj === null) return findings;
            
            // Check if this object/array contains what we're looking for
            if (Array.isArray(obj)) {
                // If it's an array with multiple objects that have product-like properties
                if (obj.length > 1) {
                    let productLikeCount = 0;
                    let sampleKeys = new Set();
                    
                    obj.slice(0, 5).forEach(item => {
                        if (typeof item === 'object' && item !== null) {
                            const keys = Object.keys(item);
                            keys.forEach(k => sampleKeys.add(k));
                            
                            // Check for product indicators
                            const hasProductKeys = keys.some(key => 
                                searchTerms.some(term => key.toLowerCase().includes(term.toLowerCase()))
                            );
                            
                            if (hasProductKeys || keys.length > 8) {
                                productLikeCount++;
                            }
                        }
                    });
                    
                    if (productLikeCount > 0) {
                        findings.push({
                            path: currentPath,
                            type: 'array',
                            length: obj.length,
                            productLikeItems: productLikeCount,
                            sampleKeys: Array.from(sampleKeys),
                            sample: obj[0],
                            confidence: productLikeCount / Math.min(obj.length, 5)
                        });
                    }
                }
                
                // Continue recursing through array items
                obj.forEach((item, index) => {
                    findings.push(...deepSearch(item, searchTerms, `${currentPath}[${index}]`, maxDepth, currentDepth + 1));
                });
                
            } else {
                // If it's an object, check its properties
                Object.keys(obj).forEach(key => {
                    const value = obj[key];
                    const newPath = currentPath ? `${currentPath}.${key}` : key;
                    
                    // If the key itself suggests products
                    if (searchTerms.some(term => key.toLowerCase().includes(term.toLowerCase()))) {
                        findings.push({
                            path: newPath,
                            type: Array.isArray(value) ? 'array' : typeof value,
                            keyName: key,
                            length: Array.isArray(value) ? value.length : 1,
                            sample: Array.isArray(value) ? value[0] : value,
                            confidence: 1.0,
                            foundByKey: true
                        });
                    }
                    
                    // Continue recursing
                    findings.push(...deepSearch(value, searchTerms, newPath, maxDepth, currentDepth + 1));
                });
            }
            
            return findings;
        }
        
        // Search terms for product-related data
        const productSearchTerms = [
            'product', 'item', 'result', 'catalog', 'inventory', 'listing',
            'name', 'title', 'price', 'brand', 'sku', 'description'
        ];
        
        const nextData = window.__NEXT_DATA__;
        if (!nextData) {
            return { error: 'No __NEXT_DATA__ found' };
        }
        
        console.log('Starting deep search of Next.js data...');
        const findings = deepSearch(nextData, productSearchTerms);
        
        // Sort findings by confidence and potential
        const sortedFindings = findings
            .filter(f => f.confidence > 0.1)
            .sort((a, b) => {
                // Prioritize arrays with high confidence and good length
                const scoreA = (f.confidence || 0) * (f.length || 0) * (f.foundByKey ? 2 : 1);
                const scoreB = (f.confidence || 0) * (f.length || 0) * (f.foundByKey ? 2 : 1);
                return scoreB - scoreA;
            });
        
        console.log(`Found ${sortedFindings.length} potential product data sources`);
        
        // Extract actual product data from the most promising sources
        let extractedProducts = [];
        
        sortedFindings.slice(0, 5).forEach((finding, index) => {
            console.log(`Extracting from source ${index + 1}: ${finding.path}`);
            
            try {
                // Navigate to the data using the path
                let data = nextData;
                const pathParts = finding.path.split('.').filter(p => p);
                
                for (let part of pathParts) {
                    if (part.includes('[') && part.includes(']')) {
                        // Handle array indices
                        const [key, indexStr] = part.split('[');
                        const index = parseInt(indexStr.replace(']', ''));
                        if (key) data = data[key];
                        data = data[index];
                    } else {
                        data = data[part];
                    }
                    
                    if (!data) break;
                }
                
                if (Array.isArray(data)) {
                    data.forEach((item, idx) => {
                        if (typeof item === 'object' && item !== null) {
                            extractedProducts.push({
                                source: `${finding.path}[${idx}]`,
                                confidence: finding.confidence,
                                data: item
                            });
                        }
                    });
                } else if (typeof data === 'object' && data !== null) {
                    extractedProducts.push({
                        source: finding.path,
                        confidence: finding.confidence,
                        data: data
                    });
                }
            } catch (e) {
                console.error(`Error extracting from ${finding.path}:`, e);
            }
        });
        
        return {
            totalFindings: findings.length,
            promisingFindings: sortedFindings.length,
            topFindings: sortedFindings.slice(0, 10),
            extractedProducts: extractedProducts,
            nextDataStructure: {
                hasProps: !!nextData.props,
                hasPageProps: !!(nextData.props && nextData.props.pageProps),
                topLevelKeys: Object.keys(nextData)
            }
        };
    """)
    
    print(f"📊 Deep Search Results:")
    print(f"  🔍 Total Findings: {extraction_result['totalFindings']}")
    print(f"  🎯 Promising Findings: {extraction_result['promisingFindings']}")
    print(f"  📦 Extracted Products: {len(extraction_result['extractedProducts'])}")
    
    print(f"\n🔍 Top Findings:")
    for i, finding in enumerate(extraction_result['topFindings'][:5]):
        print(f"  {i+1}. Path: {finding['path']}")
        print(f"     Type: {finding['type']}, Length: {finding.get('length', 'N/A')}")
        print(f"     Confidence: {finding['confidence']:.2f}")
        if finding.get('sampleKeys'):
            print(f"     Sample Keys: {', '.join(finding['sampleKeys'][:8])}...")
    
    # Process the extracted products
    clean_products = []
    
    for product_info in extraction_result['extractedProducts']:
        raw_data = product_info['data']
        
        if isinstance(raw_data, dict):
            # Extract all possible product information
            clean_product = {
                'source_path': product_info['source'],
                'confidence': product_info['confidence'],
                'position': len(clean_products) + 1,
                
                # Try multiple field variations
                'id': (raw_data.get('id') or raw_data.get('productId') or raw_data.get('sku') or 
                       raw_data.get('code') or raw_data.get('barcode')),
                'name': (raw_data.get('name') or raw_data.get('title') or raw_data.get('productName') or
                         raw_data.get('displayName') or raw_data.get('label')),
                'brand': (raw_data.get('brand') or raw_data.get('manufacturer') or raw_data.get('brandName')),
                'description': (raw_data.get('description') or raw_data.get('shortDescription') or 
                              raw_data.get('longDescription') or raw_data.get('summary')),
                'price': (raw_data.get('price') or raw_data.get('currentPrice') or raw_data.get('salePrice') or
                         raw_data.get('finalPrice') or raw_data.get('amount')),
                'original_price': (raw_data.get('originalPrice') or raw_data.get('regularPrice') or 
                                 raw_data.get('listPrice') or raw_data.get('wasPrice')),
                'image': (raw_data.get('image') or raw_data.get('imageUrl') or raw_data.get('thumbnail') or
                         raw_data.get('picture') or raw_data.get('photo')),
                'url': (raw_data.get('url') or raw_data.get('link') or raw_data.get('href') or 
                       raw_data.get('productUrl')),
                'category': (raw_data.get('category') or raw_data.get('categoryName') or 
                           raw_data.get('categoryPath')),
                'availability': (raw_data.get('availability') or raw_data.get('inStock') or 
                               raw_data.get('stockStatus') or raw_data.get('available')),
                'rating': (raw_data.get('rating') or raw_data.get('averageRating') or raw_data.get('stars')),
                'reviews': (raw_data.get('reviews') or raw_data.get('reviewCount') or 
                          raw_data.get('numberOfReviews')),
                
                # Keep track of what we found
                'available_fields': list(raw_data.keys()),
                'field_count': len(raw_data.keys()),
                'raw_data': raw_data
            }
            
            clean_products.append(clean_product)
    
    # Save final results
    final_data = {
        "search_term": search_term,
        "extraction_method": "deep_nextjs_analysis",
        "extraction_timestamp": time.strftime("%Y-%m-%d %H:%M:%S"),
        "page_url": products_url,
        "analysis_summary": {
            "total_findings": extraction_result['totalFindings'],
            "promising_findings": extraction_result['promisingFindings'],
            "products_extracted": len(clean_products)
        },
        "top_data_sources": extraction_result['topFindings'][:10],
        "nextjs_structure": extraction_result['nextDataStructure'],
        "products": clean_products
    }
    
    with open("shoppers_final_extraction.json", "w", encoding="utf-8") as f:
        json.dump(final_data, f, indent=2, ensure_ascii=False)
    
    print(f"\n🎉 FINAL EXTRACTION COMPLETE!")
    print(f"  💾 Saved to: shoppers_final_extraction.json")
    print(f"  📦 Products Found: {len(clean_products)}")
    
    if clean_products:
        print(f"\n🛒 Sample Products:")
        for i, product in enumerate(clean_products[:10]):
            print(f"  {i+1}. Name: {product['name'] or 'No name'}")
            print(f"     ID: {product['id'] or 'No ID'}")
            print(f"     Price: {product['price'] or 'No price'}")
            print(f"     Brand: {product['brand'] or 'No brand'}")
            print(f"     Fields: {product['field_count']} ({', '.join(product['available_fields'][:5])}...)")
            print(f"     Source: {product['source_path']}")
            print()

except Exception as e:
    print(f"❌ Error: {e}")
    import traceback
    traceback.print_exc()

finally:
    driver.quit()
    print("🔚 Browser closed")