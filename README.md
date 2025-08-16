# Shoppers Drug Mart Scraper

A Scrapy-based web scraper for shoppersdrugmart.ca using Playwright for JavaScript rendering and stealth techniques to avoid detection.

## Features

- **Playwright Integration**: Handles JavaScript-rendered content
- **Stealth Mode**: Uses playwright-stealth to avoid detection
- **Visible Browser**: Configured to show browser window for testing/debugging
- **Anti-Detection**: Multiple techniques to appear as a regular browser
- **Respectful Scraping**: Includes delays between requests

## Installation

1. Install dependencies:
```bash
pip install -r requirements.txt
```

2. Install Playwright browsers:
```bash
playwright install chromium
```

Note: You may need to install system dependencies for Playwright:
```bash
sudo playwright install-deps
```

## Usage

### Basic Spider (Homepage)

Run the basic spider that visits the homepage:
```bash
python run_spider.py
```

Or directly with Scrapy:
```bash
cd sdm_scraper
scrapy crawl shoppers -o output.json
```

### Product Search Spider

Search for specific products:
```bash
cd sdm_scraper
scrapy crawl shoppers_products -a search_term="vitamins" -o products.json
```

You can change the search term:
```bash
scrapy crawl shoppers_products -a search_term="shampoo" -o shampoo_products.json
```

## Spider Details

### shoppers.py
- Basic spider that visits the homepage
- Extracts page title and links
- Demonstrates stealth setup

### shoppers_products.py
- Advanced spider for product search
- Performs search queries
- Extracts product information (name, price, link, image)
- Handles pagination
- Takes screenshots for debugging

## Configuration

Key settings in `settings.py`:
- `ROBOTSTXT_OBEY = False`: Disabled for testing (enable for production)
- `headless: False`: Browser is visible for testing
- `DOWNLOAD_DELAY = 1`: 1-second delay between requests
- Stealth mode anti-detection features

## Output

Spiders output JSON files with extracted data:
- `output.json`: Basic homepage data
- `products.json`: Product search results

## Debugging

- Browser window is visible during scraping
- Screenshots are saved on errors:
  - `search_error.png`: If search fails
  - `search_results.png`: Shows search results page
- HTML content saved to `page_content.html` if no products found

## Notes

- The scraper is configured for testing/development with visible browser
- For production, set `headless: True` in settings.py
- Always respect website terms of service and robots.txt
- Consider implementing caching and rate limiting for production use
- The product selectors may need adjustment based on website changes

## Customization

To scrape different data:
1. Modify the selectors in the spider files
2. Adjust the data extraction logic in `parse` methods
3. Add new fields to the yielded items
4. Consider creating Item classes for structured data