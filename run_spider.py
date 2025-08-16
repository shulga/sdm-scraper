#!/usr/bin/env python
"""
Simple script to run the Shoppers Drug Mart spider
"""
import subprocess
import sys
import os

# Change to the scrapy project directory
os.chdir('sdm_scraper')

# Run the spider with JSON output
cmd = [
    'scrapy', 'crawl', 'shoppers',
    '-o', 'output.json',  # Output to JSON file
    '-L', 'INFO'  # Log level
]

print("Starting Shoppers Drug Mart scraper...")
print("Browser will be visible for testing purposes")
print("-" * 50)

try:
    subprocess.run(cmd, check=True)
    print("\nScraping completed successfully!")
    print("Results saved to: sdm_scraper/output.json")
except subprocess.CalledProcessError as e:
    print(f"\nError running spider: {e}")
    sys.exit(1)