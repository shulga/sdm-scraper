# pip3 install seleniumbase
from seleniumbase import Driver
import time
import random
import json

# Initialize driver with UC mode for bypassing detection
# headless=True since we're in WSL without GUI
driver = Driver(uc=True, headless=True)

try:
    # Start with homepage to establish session
    print("Navigating to homepage...")
    driver.uc_open_with_reconnect("https://www.shoppersdrugmart.ca/", 4)
    
    # Wait for page to load and simulate human behavior
    time.sleep(random.uniform(3, 5))
    
    # Scroll a bit to appear human
    driver.execute_script("window.scrollBy(0, 300)")
    time.sleep(random.uniform(1, 2))
    driver.execute_script("window.scrollBy(0, -150)")
    time.sleep(random.uniform(0.5, 1))
    
    # Now navigate to products page
    print("Navigating to products page...")
    search_term = "vitamins"
    url = f"https://www.shoppersdrugmart.ca/shop/categories/offers/c/FS-Offers?q={search_term}&showInStock=true&page=1&sort=top-rated"
    
    # Use uc_open_with_reconnect for the product page too
    driver.uc_open_with_reconnect(url, 6)
    
    # Wait for content to load
    time.sleep(5)
    
    # Try to extract product information
    print("Extracting product data...")
    
    # Based on the screenshot, products are in individual product containers
    # Each product has price, title, brand, and rating information
    
    products = driver.execute_script("""
        // Extract products based on the visible structure
        const productCards = [];
        
        // Look for product containers - they appear to be in a grid layout
        // Based on the successful extraction, we know articles work, but need to filter out ads
        const selectors = [
            'article:not([data-testid*="iab"])',  // Exclude ads (iab = interactive advertising bureau)
            'div[class*="product"]',
            'div[class*="card"]',
            '[data-testid*="product"]',
            'a[href*="/products/"]',
            'div[class*="item"]'
        ];
        
        let foundElements = [];
        for (const selector of selectors) {
            foundElements = document.querySelectorAll(selector);
            if (foundElements.length > 0) {
                console.log(`Found ${foundElements.length} elements with selector: ${selector}`);
                break;
            }
        }
        
        // Extract data from each product
        Array.from(foundElements).slice(0, 20).forEach((element, index) => {
            try {
                const getText = (selectors) => {
                    for (const sel of selectors) {
                        const el = element.querySelector(sel);
                        if (el && el.innerText) {
                            return el.innerText.trim();
                        }
                    }
                    return '';
                };
                
                const getAttr = (selectors, attr) => {
                    for (const sel of selectors) {
                        const el = element.querySelector(sel);
                        if (el && el.getAttribute(attr)) {
                            return el.getAttribute(attr);
                        }
                    }
                    return '';
                };
                
                // Extract product information based on screenshot structure
                // From the screenshot, we see: brand names, product titles, prices (current + original), ratings
                const brand = getText(['h3', 'h4', 'strong', '[class*="brand"]', '[class*="Brand"]']);
                const title = getText(['h2', 'h5', 'p', '[class*="title"]', '[class*="name"]']);
                const price = getText(['[class*="price"]', '[class*="Price"]', 'span[class*="dollar"]', 'span']);
                const originalPrice = getText(['[class*="original"]', '[class*="was"]', '[class*="regular"]', 'del']);
                const salePrice = getText(['[class*="sale"]', '[class*="Sale"]', '[class*="now"]', '[class*="discount"]']);
                const rating = getText(['[class*="rating"]', '[class*="star"]', '[class*="review"]']);
                
                // Additional fields from screenshot
                const availability = getText(['[class*="stock"]', '[class*="available"]', '[class*="inventory"]']);
                const badge = getText(['[class*="badge"]', '[class*="label"]', '[class*="tag"]']);
                
                // Get product link
                const link = getAttr(['a'], 'href') || element.href || '';
                
                // Get product image
                const image = getAttr(['img'], 'src') || '';
                
                // Check if this looks like a product (has price or title, and exclude ads)
                if ((price || title || brand) && !element.innerText.includes('Sponsored')) {
                    productCards.push({
                        position: index + 1,
                        brand: brand,
                        title: title,
                        price: price,
                        originalPrice: originalPrice,
                        salePrice: salePrice,
                        rating: rating,
                        availability: availability,
                        badge: badge,
                        link: link,
                        image: image,
                        fullText: element.innerText || '',
                        html: element.outerHTML.substring(0, 300)
                    });
                }
            } catch (e) {
                console.error('Error extracting product:', e);
            }
        });
        
        return {
            totalFound: foundElements.length,
            products: productCards,
            pageTitle: document.title,
            url: window.location.href
        };
    """)
    
    products_found = len(products.get('products', [])) > 0
    
    if products_found:
        print(f"✅ Found {len(products['products'])} products!")
        
        # Save to JSON file
        output_data = {
            "search_term": search_term,
            "total_products": len(products['products']),
            "page_title": products.get('pageTitle', ''),
            "url": products.get('url', ''),
            "extraction_timestamp": time.strftime("%Y-%m-%d %H:%M:%S"),
            "products": products['products']
        }
        
        with open("shoppers_products.json", "w", encoding="utf-8") as f:
            json.dump(output_data, f, indent=2, ensure_ascii=False)
        print(f"💾 Data saved to shoppers_products.json")
        
        # Display product details
        for product in products['products']:
            print(f"\n--- Product {product['position']} ---")
            if product['brand']:
                print(f"Brand: {product['brand']}")
            if product['title']:
                print(f"Title: {product['title']}")
            if product['price']:
                print(f"Price: {product['price']}")
            if product['salePrice']:
                print(f"Sale Price: {product['salePrice']}")
            if product['rating']:
                print(f"Rating: {product['rating']}")
            if product['link']:
                print(f"Link: {product['link']}")
            
            # Show some text content for debugging
            if product['fullText']:
                print(f"Text preview: {product['fullText'][:150]}...")
    else:
        print("❌ No products found with JavaScript extraction")
        
        # Save empty result to JSON
        empty_data = {
            "search_term": search_term,
            "total_products": 0,
            "page_title": products.get('pageTitle', ''),
            "url": products.get('url', ''),
            "extraction_timestamp": time.strftime("%Y-%m-%d %H:%M:%S"),
            "products": [],
            "error": "No products found"
        }
        
        with open("shoppers_products.json", "w", encoding="utf-8") as f:
            json.dump(empty_data, f, indent=2, ensure_ascii=False)
        print(f"💾 Empty result saved to shoppers_products.json")
    
    if not products_found:
        print("No products found on page")
        
        # Check if blocked
        page_source = driver.page_source
        if "access denied" in page_source.lower() or "403" in page_source:
            print("⚠️ Access denied - site detected automation")
        
        # Save page for debugging
        with open("page_content_selenium.html", "w", encoding="utf-8") as f:
            f.write(page_source)
        print("Page content saved to page_content_selenium.html")
    
    # Take screenshot
    driver.save_screenshot("shoppers_selenium.png")
    print("Screenshot saved as shoppers_selenium.png")
    
    # In headless mode, no need to keep open
    print("Execution completed.")
    
except Exception as e:
    print(f"Error occurred: {e}")
    driver.save_screenshot("error_selenium.png")
    
finally:
    # Close the browser
    driver.quit()
    print("Browser closed")