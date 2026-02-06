import os
import requests
from bs4 import BeautifulSoup
from urllib.parse import urljoin
import re
import time
import csv

# 1. SETUP
folder_name = 'omoku_inventory_images'
csv_file = 'omoku_inventory.csv'
if not os.path.exists(folder_name):
    os.makedirs(folder_name)

url = "https://www.jumia.com.ng/mobile-phone-bluetooth-accessories/#catalog-listing" 

headers = {
    'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/119.0.0.0 Safari/537.36'
}

def clean_filename(text):
    if not text: return "unnamed_gadget"
    text = re.sub(r'[^\w\s-]', '', text).strip().lower()
    return re.sub(r'[-\s]+', '-', text)[:50]

# Prepare to store data for CSV
inventory_data = []

try:
    print(f"Connecting to Jumia...")
    response = requests.get(url, headers=headers, timeout=20)
    response.raise_for_status()
    soup = BeautifulSoup(response.text, 'html.parser')

    products = soup.find_all('article', class_='prd')
    print(f"Found {len(products)} products. Processing data and images...")

    for product in products:
        # A. GET PRODUCT NAME
        name_tag = product.find('h3', class_='name')
        if not name_tag: continue
        full_name = name_tag.get_text().strip()
        safe_name = clean_filename(full_name)

        # B. GET PRICE (Jumia uses class 'prc')
        price_tag = product.find('div', class_='prc')
        raw_price = price_tag.get_text().strip() if price_tag else "Check Price"
        # Optional: Remove '₦' and commas to make it a number
        clean_price = re.sub(r'[^\d]', '', raw_price)

        # C. GET IMAGE URL
        img_tag = product.find('img', class_='img')
        img_url = img_tag.get('data-src') or img_tag.get('src') if img_tag else None
        
        if not img_url or 'data:image' in img_url: continue
        img_url = urljoin(url, img_url)

        # D. DOWNLOAD IMAGE
        filename = f"{safe_name}.jpg"
        file_path = os.path.join(folder_name, filename)
        
        try:
            time.sleep(0.3) # Avoid getting banned
            img_data = requests.get(img_url, headers=headers, timeout=10).content
            if len(img_data) > 5000:
                with open(file_path, 'wb') as f:
                    f.write(img_data)
                
                # E. ADD TO CSV LIST
                inventory_data.append({
                    'Product Name': full_name,
                    'Price (NGN)': clean_price,
                    'Image Filename': filename,
                    'Source URL': img_url
                })
                print(f"Captured: {full_name[:30]}...")
        except:
            continue

    # 3. WRITE TO CSV FILE
    keys = ['Product Name', 'Price (NGN)', 'Image Filename', 'Source URL']
    with open(csv_file, 'w', newline='', encoding='utf-8') as output_file:
        dict_writer = csv.DictWriter(output_file, fieldnames=keys)
        dict_writer.writeheader()
        dict_writer.writerows(inventory_data)

    print(f"\n--- MISSION SUCCESS ---")
    print(f"Saved {len(inventory_data)} items to {csv_file}")
    print(f"Images are in the '{folder_name}' folder.")

except Exception as e:
    print(f"Error: {e}")