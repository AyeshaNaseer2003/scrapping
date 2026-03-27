from playwright.sync_api import sync_playwright
from bs4 import BeautifulSoup
import random
import time
from pymongo import MongoClient
import requests
import os
import shutil

page_limit = 5
base_url = "https://bonanzasatrangi.com"
url = base_url + "/collections/unstitched-lawn?page=1"

# MongoDB setup
client = MongoClient('mongodb://localhost:27017/')
db = client['Bonanza_Dresses']
collection = db['dresses']

with sync_playwright() as p:

    browser = p.chromium.launch(headless=False)
    page = browser.new_page()

    counter =1
    while url:

        delay = random.uniform(2, 8)
        time.sleep(delay)

        try:
            page.goto(url, timeout=120000)
        except Exception as e:
            print(f"Navigation failed for {url}: {e}")
            break

        try:
            page.wait_for_selector(".sr4-product", timeout=120000)
        except Exception:
            print("Main content selector did not appear; using page source anyway.")

        delay = random.uniform(3, 10)
        time.sleep(delay)

        html = page.content()
        soup = BeautifulSoup(html, "html.parser")

        container = soup.select_one("div.sr4-website-wrapper main#MainContent section.sr4-section-main div.sr4-container div.sr4-row") 

        if container:
            print("Container found.")
        else:
            print("Container not found.")

        products = soup.select(".sr4-product") if container else []
        
        if products:
            print(f"Found {len(products)} products on page {counter}.")
        else:
            print(f"No products found on page {counter}.")

        for product in products:
            
            image_tag = product.select_one("div.sr4-product-inner div.flickitysr4-viewport div.flickitysr4-slider div.ccc.sr4-pr-slide a img")
            Image = image_tag.get("src") if image_tag else None
            print("IMAGE:", Image)

            title_tag = product.select_one("div.sr4-product-info h3.sr4-product-title a")
            Title = title_tag.text.strip() if title_tag else None
            print("TITLE:", Title)

            price_tag = product.select_one("div.sr4-product-info div.sr4-product-price span.money")
            Price = price_tag.text.strip() if price_tag else None
            print("PRICE:", Price)

            vendor_tag = product.select_one("div.sr4-product-info div.sr4-product-vendor")
            Vendor = vendor_tag.text.strip() if vendor_tag else None
            print("VENDOR:", Vendor)

            image_path = None
            if Image:
                image_url = "https:" + Image
                try:
                    response = requests.get(image_url, stream=True)
                    response.raise_for_status()
                    
                    image_name = os.path.basename(image_url.split('?')[0])
                    image_path = os.path.join("downloaded_images", image_name)

                    with open(image_path, 'wb') as out_file:
                        shutil.copyfileobj(response.raw, out_file)
                    print(f"Image saved to {image_path}")

                except requests.exceptions.RequestException as e:
                    print(f"Failed to download {image_url}: {e}")
                    image_path = None

            product_data = {
                "image_url": Image,
                "image_path": image_path,
                "title": Title,
                "price": Price,
                "vendor": Vendor,
                "source_url": url
            }
            collection.insert_one(product_data)
            print("Product data saved to MongoDB.")

            print("-"*70)

        print("*"*70)

        next_button = soup.select_one("div.sr4-row.sr4-prs-footer div.sr4-pagination-wrapper a") if container else None
        next_page = next_button.get("href") if next_button else None
        
        if next_button:
            print(f"Next button found: {next_page}")
        else:
            print("Next button not found.")

        if next_page and counter <= page_limit:
            url = base_url + next_page
            counter += 1
        else:
            print("No more pages to process or page limit reached.")
            url = None

    client.close()
    browser.close()


