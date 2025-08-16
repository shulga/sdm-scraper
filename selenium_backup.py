# pip3 install seleniumbase
from seleniumbase import Driver
import time
import random

# Initialize driver with UC mode for bypassing detection
# headless=False to see what's happening
driver = Driver(uc=True, headless=False)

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
    
    # Multiple selector strategies
    product_selectors = [
        '[data-testid="product-card"]',
        '.product-card',
        '.product-item',
        '[class*="product"]',
        'article[class*="product"]',
        'a[href*="/products/"]'
    ]
    
    products_found = False
    for selector in product_selectors:
        try:
            elements = driver.find_elements(selector)
            if elements:
                print(f"Found {len(elements)} products with selector: {selector}")
                products_found = True
                
                # Extract data from first few products
                for i, element in enumerate(elements[:5]):
                    try:
                        text = element.text
                        if text:
                            print(f"Product {i+1}: {text[:100]}...")
                    except:
                        pass
                break
        except:
            continue
    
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
    
    # Keep browser open for inspection
    print("Browser will stay open for 30 seconds for debugging...")
    time.sleep(30)
    
except Exception as e:
    print(f"Error occurred: {e}")
    driver.save_screenshot("error_selenium.png")
    
finally:
    # Close the browser
    driver.quit()
    print("Browser closed")