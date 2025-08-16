# pip3 install seleniumbase
from seleniumbase import Driver
import time
import random
import json

# Initialize driver with UC mode for bypassing detection
driver = Driver(uc=True, headless=True)

try:
    print("🚀 Starting Shoppers Drug Mart scraper...")
    
    # Start with homepage
    print("📍 Navigating to homepage...")
    driver.uc_open_with_reconnect("https://www.shoppersdrugmart.ca/", 4)
    time.sleep(random.uniform(3, 5))
    
    # Human-like behavior
    driver.execute_script("window.scrollBy(0, 300)")
    time.sleep(random.uniform(1, 2))
    driver.execute_script("window.scrollBy(0, -150)")
    time.sleep(random.uniform(0.5, 1))
    
    # Navigate to trending offers page
    search_term = "trending"
    url = "https://www.shoppersdrugmart.ca/shop/categories/offers/c/FS-Offers?nav=%2Fshop%2Fcategories%2Foffers&q=trending&showInStock=true&page=1&sort=top-rated"
    print(f"🛒 Navigating to trending offers page")
    driver.uc_open_with_reconnect(url, 6)
    time.sleep(5)
    
    # Enhanced product extraction using data-testid attributes
    print("🔍 Extracting product data...")
    
    products = driver.execute_script("""
        const productCards = [];
        
        // Use the data-testid we found in the successful extraction
        const productGrid = document.querySelector('[data-testid="product-grid"]');
        if (!productGrid) {
            return {totalFound: 0, products: [], error: "No product grid found"};
        }
        
        // Find individual product containers within the grid
        const productElements = productGrid.querySelectorAll('.chakra-linkbox, [class*="product"]');
        
        Array.from(productElements).forEach((element, index) => {
            try {
                // Skip sponsored/ad elements
                if (element.innerText.includes('Sponsored') || element.querySelector('[data-testid*="iab"]')) {
                    return;
                }
                
                // Extract structured data using data-testid attributes
                const priceElement = element.querySelector('[data-testid="price"]');
                const wasPriceElement = element.querySelector('[data-testid="was-price"]');
                const productImageElement = element.querySelector('[data-testid="product-image"]');
                
                // Get price information
                let currentPrice = '';
                let wasPrice = '';
                
                if (priceElement) {
                    // Remove the "sale" text and get just the price
                    currentPrice = priceElement.innerText.replace(/sale\\s*/gi, '').trim();
                }
                
                if (wasPriceElement) {
                    wasPrice = wasPriceElement.innerText.replace(/was\\s*/gi, '').trim();
                }
                
                // Get product link
                const linkElement = element.querySelector('a') || element;
                const productLink = linkElement.href || '';
                
                // Get product image
                let productImage = '';
                if (productImageElement) {
                    const img = productImageElement.querySelector('img');
                    if (img) productImage = img.src || '';
                }
                
                // Extract brand and title from text content
                const fullText = element.innerText || '';
                const textLines = fullText.split('\\n').map(line => line.trim()).filter(line => line);
                
                let brand = '';
                let title = '';
                
                // Logic to identify brand and title from the text
                for (let i = 0; i < textLines.length; i++) {
                    const line = textLines[i];
                    
                    // Skip price-related lines
                    if (line.includes('$') || line.toLowerCase().includes('sale') || 
                        line.toLowerCase().includes('plus tax') || line.toLowerCase().includes('was')) {
                        continue;
                    }
                    
                    // Brand is usually a single word/short phrase
                    if (!brand && line.length < 30 && !line.toLowerCase().includes('add')) {
                        brand = line;
                    }
                    // Title is usually longer and descriptive
                    else if (!title && line.length > 10 && line.length < 150) {
                        title = line;
                    }
                    
                    if (brand && title) break;
                }
                
                // Only add if we have meaningful data
                if (currentPrice || productLink || brand || title) {
                    productCards.push({
                        position: productCards.length + 1,
                        brand: brand,
                        title: title,
                        currentPrice: currentPrice,
                        originalPrice: wasPrice,
                        productLink: productLink,
                        productImage: productImage,
                        fullText: fullText,
                        extractedFrom: 'data-testid-based'
                    });
                }
                
            } catch (e) {
                console.error('Error extracting product:', e);
            }
        });
        
        return {
            totalFound: productElements.length,
            products: productCards,
            pageTitle: document.title,
            url: window.location.href,
            timestamp: new Date().toISOString()
        };
    """)
    
    # Process and display results
    total_products = len(products.get('products', []))
    print(f"✅ Successfully extracted {total_products} products!")
    
    if total_products > 0:
        # Save to JSON
        output_data = {
            "search_term": search_term,
            "total_products": total_products,
            "page_title": products.get('pageTitle', ''),
            "url": products.get('url', ''),
            "extraction_timestamp": products.get('timestamp', ''),
            "extraction_method": "seleniumbase_uc_mode",
            "products": products['products']
        }
        
        with open("shoppers_trending_products.json", "w", encoding="utf-8") as f:
            json.dump(output_data, f, indent=2, ensure_ascii=False)
        print(f"💾 Results saved to shoppers_trending_products.json")
        
        # Display products
        for i, product in enumerate(products['products'][:10], 1):
            print(f"\n=== Product {i} ===")
            if product['brand']:
                print(f"🏷️  Brand: {product['brand']}")
            if product['title']:
                print(f"📦 Title: {product['title']}")
            if product['currentPrice']:
                print(f"💰 Price: {product['currentPrice']}")
            if product['originalPrice']:
                print(f"🔖 Was: {product['originalPrice']}")
            if product['productLink']:
                print(f"🔗 Link: {product['productLink']}")
            if product['productImage']:
                print(f"🖼️  Image: {product['productImage']}")
    
    else:
        print("❌ No products found")
        # Save debug info
        with open("debug_info.json", "w") as f:
            json.dump(products, f, indent=2)
    
    # Save screenshot
    driver.save_screenshot("shoppers_trending_screenshot.png")
    print("📸 Screenshot saved")
    
    print("🎉 Scraping completed successfully!")
    
except Exception as e:
    print(f"❌ Error occurred: {e}")
    driver.save_screenshot("error_screenshot.png")
    
finally:
    driver.quit()
    print("🔚 Browser closed")