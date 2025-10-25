# database_connect.py (or src/database_connect.py)

import pandas as pd
from pymongo import MongoClient
from typing import Dict, List, Any

# Define the custom class that provides database operations
class mongo_operation:
    """
    A wrapper class for MongoDB operations using pymongo.

    This class provides methods for connecting, inserting dataframes,
    and retrieving data from MongoDB.
    """

    def __init__(self, client_url: str, database_name: str):
        """
        Initializes the MongoDB client and selects the database.
        
        Args:
            client_url (str): The MongoDB connection string (e.g., 'mongodb+srv://...').
            database_name (str): The name of the database to connect to.
        """
        try:
            # Connect to the MongoDB client using the provided URL
            self.client = MongoClient(client_url)
            
            # Select the database
            self.db = self.client[database_name]
            
            print(f"Successfully connected to MongoDB database: {database_name}")
            
        except Exception as e:
            # Re-raise the exception to be caught by CustomException in MongoIO
            raise ConnectionError(f"Failed to connect to MongoDB: {e}")

    
    def bulk_insert(self, dataframe: pd.DataFrame, collection_name: str):
        """
        Performs a bulk insert of records from a pandas DataFrame into a collection.
        
        Args:
            dataframe (pd.DataFrame): The data to insert.
            collection_name (str): The name of the target collection.
        """
        if dataframe.empty:
            print(f"Warning: DataFrame is empty. No documents inserted into '{collection_name}'.")
            return
            
        # Convert DataFrame to a list of dictionaries (JSON-like documents)
        records = dataframe.to_dict('records')
        
        # Get the collection object
        collection = self.db[collection_name]
        
        # Perform the bulk insert
        result = collection.insert_many(records)
        print(f"Successfully inserted {len(result.inserted_ids)} documents into collection: '{collection_name}'")


    def find(self, collection_name: str, query: Dict[str, Any] = None) -> List[Dict[str, Any]]:
        """
        Retrieves all documents from a specified collection based on a query.
        
        Args:
            collection_name (str): The name of the source collection.
            query (Dict[str, Any], optional): The query filter. Defaults to all documents ({}).
            
        Returns:
            List[Dict[str, Any]]: A list of all matching documents.
        """
        query = query if query is not None else {}
        
        collection = self.db[collection_name]
        
        # Use list(collection.find()) to fetch all results as a list of dicts
        data = list(collection.find(query))
        
        print(f"Found {len(data)} documents in collection: '{collection_name}'")
        return data

# Note: The original MongoIO class expects the class name 'mongo_operation' 
#       to be the object being imported from 'database_connect'.
#       from database_connect import mongo_operation as mongo 
# This structure satisfies that import.