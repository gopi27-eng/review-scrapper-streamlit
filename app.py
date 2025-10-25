# app.py

from dotenv import load_dotenv # 🛑 NEW IMPORT
load_dotenv()                 # 🛑 NEW CALL (Must be first)

import pandas as pd
import streamlit as st
from src.cloud_io import MongoIO
from src.constants import SESSION_PRODUCT_KEY
from src.scrapper.scrape import ScrapeReviews

# =================================================================
# CACHED RESOURCE (For performance)
# =================================================================
@st.cache_resource
def get_mongo_io():
    """Caches the MongoDB connection object to prevent recreation on every rerun."""
    try:
        return MongoIO()
    except Exception as e:
        st.error(f"Database Connection Failed: {e}")
        return None

# =================================================================
# STREAMLIT APP CONFIG
# =================================================================
st.set_page_config(
    page_title="myntra-review-scrapper",
    layout="wide" # Optional: use wider layout
)

st.title("Myntra Review Scrapper")
# Note: You can remove st.session_state["data"] = False if not used elsewhere

# =================================================================
# MAIN LOGIC
# =================================================================
def form_input():
    product = st.text_input("Search Products")
    st.session_state[SESSION_PRODUCT_KEY] = product
    no_of_products = st.number_input("No of products to search",
                                     step=1,
                                     min_value=1)

    if st.button("Scrape Reviews"):
        # 1. Initialize Scraper
        scrapper = ScrapeReviews(
            product_name=product,
            no_of_products=int(no_of_products)
        )

        # 2. Scrape Data with Feedback
        with st.spinner(f"Scraping reviews for **{product}**... This may take a moment."):
            scrapped_data = scrapper.get_review_data()
        
        # 3. Process and Store Data
        if scrapped_data is not None and not scrapped_data.empty:
            
            mongoio = get_mongo_io()
            
            if mongoio:
                with st.spinner(f"Storing {len(scrapped_data)} reviews in MongoDB..."):
                    # Assuming store_reviews takes product_name and reviews (DataFrame)
                    mongoio.store_reviews(product_name=product,
                                          reviews=scrapped_data)
                
                st.success(f"✅ Successfully scraped and stored {len(scrapped_data)} reviews for **{product}**.")
            
            st.dataframe(scrapped_data, use_container_width=True) # Optional: fit width

        elif scrapped_data is not None and scrapped_data.empty:
            st.error(f"⚠️ Found zero reviews for **{product}**. Try a different search term.")
            
        else:
            st.error(f"❌ An error occurred while scraping **{product}**. Check the scraper logs.")


if __name__ == "__main__":
    form_input() # Call the main function