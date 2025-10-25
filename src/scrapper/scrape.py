import re
import time
import uuid
import json
import logging
import requests
from bs4 import BeautifulSoup
from selenium import webdriver
from selenium.webdriver.chrome.options import Options
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.chrome.service import Service as ChromeService
from webdriver_manager.chrome import ChromeDriverManager
from firebase_admin import credentials, firestore, initialize_app
from firebase_admin import auth
import pandas as pd
from pymongo import MongoClient

# Initialize Firestore and Auth instances
# Global variables from Canvas
appId = "review-scrapper-streamlit"
firebaseConfig = {
    # Replace with your actual Firebase config
}
db = None
auth_instance = None
userId = None

# Configure logging
logging.basicConfig(level=logging.INFO)

class ScrapeReviews:
    def __init__(self, product_name: str, no_of_products: int = 5):
        self.product_name = product_name
        self.no_of_products = no_of_products
        self.mongo_client = None
        self.db = None
        
        # 1. Setup Mongo Client
        try:
            mongo_url = self.get_mongo_db_url()
            self.mongo_client = MongoClient(mongo_url)
            self.db = self.mongo_client.get_database("scrapper_db")
        except Exception as e:
            logging.error(f"MongoDB connection failed: {e}")
            raise ConnectionError("MongoDB connection failed. Check MONGO_DB_URL.")

        # 2. Setup Selenium Options
        options = Options()
        options.add_argument("--headless")
        options.add_argument("--no-sandbox")
        options.add_argument("--disable-dev-shm-usage")
        options.add_argument("--disable-gpu")
        # --- FINAL CRITICAL FIX FOR RENDER DEPLOYMENT PATHING ---
        # Explicitly set the binary location installed in the Dockerfile
        options.binary_location = "/usr/bin/chromium"
        # ---------------------------------------------------------

        # 3. Initialize Driver using webdriver-manager and fixed options
        try:
            # Use ChromeDriverManager to automatically handle the chromedriver executable
            self.driver = webdriver.Chrome(service=ChromeService(ChromeDriverManager().install()), options=options)
        except Exception as e:
            logging.error(f"WebDriver initialization failed: {e}")
            raise e
        
    def get_mongo_db_url(self):
        """Retrieves the MongoDB URL from the environment variable."""
        import os
        url = os.environ.get("MONGO_DB_URL")
        if not url:
            raise ValueError("Environment key: MONGO_DB_URL is not set.")
        return url

    def scrape_product_urls(self):
        """Searches Myntra and returns a list of product URLs."""
        # ... (rest of the scrape_product_urls method remains the same)
        
        try:
            # Myntra search URL
            url = f"https://www.myntra.com/{self.product_name.replace(' ', '-')}"
            self.driver.get(url)
            
            # Wait for the main results container to load
            WebDriverWait(self.driver, 10).until(
                lambda driver: driver.find_elements(by=webdriver.common.by.By.CSS_SELECTOR, value=".results-base")
            )

            myntra_html = BeautifulSoup(self.driver.page_source, "html.parser")
            
            # Find the main product listing container
            pclass = myntra_html.findAll("ul", {"class": "results-base"})
            
            if not pclass:
                logging.warning("No product container found with class 'results-base'. Site structure may have changed.")
                return []
                
            product_list = []
            
            # Iterate through all list items (products)
            for item in pclass[0].findAll("li", {"class": "product-list"}):
                link_tag = item.find("a", {"href": True})
                if link_tag:
                    full_link = f"https://www.myntra.com/{link_tag['href']}"
                    product_list.append(full_link)
                    if len(product_list) >= self.no_of_products:
                        break
            
            return product_list

        except Exception as e:
            logging.error(f"Error during product URL scraping: {e}")
            return []

    def get_product_details(self, url):
        """Scrapes product title, price, and overall rating."""
        # ... (rest of the get_product_details method remains the same)
        
        try:
            self.driver.get(url)
            
            # Wait for the product details to load
            WebDriverWait(self.driver, 10).until(
                lambda driver: driver.find_elements(by=webdriver.common.by.By.CSS_SELECTOR, value=".index-overallRating")
            )

            prodRes_html = BeautifulSoup(self.driver.page_source, "html.parser")

            # 1. Title
            title_tag = prodRes_html.find("h1", {"class": "pdp-title"})
            title = title_tag.text.strip() if title_tag else "N/A"

            # 2. Overall Rating
            overallRating = prodRes_html.find("div", {"class": "index-overallRating"})
            rating = overallRating.text.strip() if overallRating else "N/A"

            # 3. Price
            price_tag = prodRes_html.find("span", {"class": "pdp-price"})
            price = price_tag.text.strip() if price_tag else "N/A"
            
            # 4. Reviews link (to navigate later)
            product_reviews_tag = prodRes_html.find("a", {"class": "detailed-reviews-allReviews"})
            reviews_link = product_reviews_tag['href'] if product_reviews_tag and 'href' in product_reviews_tag.attrs else None

            details = {
                "product_url": url,
                "title": title,
                "rating": rating,
                "price": price,
                "reviews_link": reviews_link
            }
            return details
        
        except Exception as e:
            logging.error(f"Error during product detail scraping for {url}: {e}")
            return {"product_url": url, "title": "N/A", "rating": "N/A", "price": "N/A", "reviews_link": None}


    def scrape_reviews(self, review_url):
        """Scrapes individual reviews from the dedicated reviews page."""
        # ... (rest of the scrape_reviews method remains the same)
        
        full_url = f"https://www.myntra.com/{review_url}"
        self.driver.get(full_url)

        try:
            # Wait for reviews to load
            WebDriverWait(self.driver, 10).until(
                lambda driver: driver.find_elements(by=webdriver.common.by.By.CSS_SELECTOR, value=".detailed-reviews-userReviewsContainer")
            )
            
            # Scroll down to load more reviews (Myntra often lazy-loads)
            for _ in range(3):
                self.driver.execute_script("window.scrollTo(0, document.body.scrollHeight);")
                time.sleep(2)
            
            review_html = BeautifulSoup(self.driver.page_source, "html.parser")
            
            # Find the main container for all reviews
            reviews_container = review_html.findAll("div", {"class": "detailed-reviews-userReviewsContainer"})
            
            reviews_list = []
            
            if reviews_container:
                # Iterate through individual review cards
                for card in reviews_container:
                    rating_tag = card.find("span", {"class": "detailed-reviews-ratingNumber"})
                    review_title_tag = card.find("div", {"class": "detailed-reviews-reviewTitle"})
                    review_text_tag = card.find("div", {"class": "detailed-reviews-reviewText"})
                    
                    review_data = {
                        "review_rating": rating_tag.text.strip() if rating_tag else "N/A",
                        "review_title": review_title_tag.text.strip() if review_title_tag else "N/A",
                        "review_text": review_text_tag.text.strip() if review_text_tag else "N/A"
                    }
                    reviews_list.append(review_data)
                    
            return reviews_list
            
        except Exception as e:
            logging.error(f"Error during review scraping for {full_url}: {e}")
            return []


    def get_review_data(self):
        """Orchestrates the entire scraping process and returns data as a DataFrame."""
        
        all_data = []
        try:
            # 1. Scrape URLs
            product_urls = self.scrape_product_urls()
            if not product_urls:
                logging.info("No product URLs found. Returning empty DataFrame.")
                return pd.DataFrame()

            # 2. Iterate through URLs
            for url in product_urls:
                product_details = self.get_product_details(url)
                
                if product_details and product_details.get("reviews_link"):
                    reviews = self.scrape_reviews(product_details["reviews_link"])
                else:
                    reviews = []
                
                # Combine details and reviews
                if reviews:
                    for review in reviews:
                        combined_record = {**product_details, **review}
                        combined_record.pop("reviews_link", None) # Remove intermediate link
                        all_data.append(combined_record)
                else:
                    # If no reviews, still add product details
                    product_details.pop("reviews_link", None)
                    product_details["review_rating"] = "N/A"
                    product_details["review_title"] = "N/A"
                    product_details["review_text"] = "N/A"
                    all_data.append(product_details)
            
            # 3. Save to MongoDB
            if all_data:
                collection = self.db.get_collection(f"{self.product_name.replace(' ', '_')}_reviews")
                collection.insert_many(all_data)
                logging.info(f"Successfully saved {len(all_data)} records to MongoDB.")

        except Exception as e:
            logging.error(f"Error in overall data pipeline: {e}")
            
        finally:
            # IMPORTANT: Ensure the driver always quits to free resources (memory leak prevention)
            if self.driver:
                self.driver.quit()

        return pd.DataFrame(all_data)

# NOTE: The Streamlit form logic in app.py remains the same, calling this class.
