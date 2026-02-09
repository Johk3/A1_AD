import pandas as pd
import os
import glob

# Path to the assignment data
DATA_DIR = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), 'assignment1 data')

def load_sales_data():
    """Load sales data"""
    sales_files = glob.glob(os.path.join(DATA_DIR, 'sales_*.csv'))
    dfs = []
    for file in sales_files:
        df = pd.read_csv(file)
        dfs.append(df)
    
    if not dfs:
        return pd.DataFrame()

    full_sales_df = pd.concat(dfs, ignore_index=True)

    # Filter for the specific product id
    ddfive_sales = full_sales_df[full_sales_df['Product Title'].str.contains('Complete Reference for Dungeons and Dragons' , na=False) | (full_sales_df['Product id'] == 'com.vansteinengroentjes.apps.ddfive')]
    
    # Check if entries actually exist
    if 'Transaction Date' in ddfive_sales.columns:
        ddfive_sales['Transaction Date'] = pd.to_datetime(ddfive_sales['Transaction Date'])
    elif 'Date' in ddfive_sales.columns:
         ddfive_sales['Transaction Date'] = pd.to_datetime(ddfive_sales['Date'])

    # Only process charges
    if 'Transaction Type' in ddfive_sales.columns:
        ddfive_sales = ddfive_sales[ddfive_sales['Transaction Type'] == 'Charge']

    return ddfive_sales

def load_crashes_data():
    """Loads crash data."""
    crash_files = glob.glob(os.path.join(DATA_DIR, 'stats_crashes_*.csv'))
    dfs = []
    for file in crash_files:
        #print(file)
        # The csv files are encoded weirdly so we process it explicitly
        try:
            df = pd.read_csv(file, encoding='utf-16')
        except UnicodeError:
            df = pd.read_csv(file, encoding='utf-8')
        dfs.append(df)
    
    if not dfs:
        return pd.DataFrame()

    crashes_df = pd.concat(dfs, ignore_index=True)
    if 'Date' in crashes_df.columns:
        crashes_df['Date'] = pd.to_datetime(crashes_df['Date'])
    
    return crashes_df

def load_ratings_data():
    """Loads ratings data."""
    country_files = glob.glob(os.path.join(DATA_DIR, 'stats_ratings_*_country.csv'))
    country_dfs = []
    for file in country_files:
        try:
            df = pd.read_csv(file, encoding='utf-16')
        except UnicodeError:
            df = pd.read_csv(file, encoding='utf-8')
        country_dfs.append(df)
    
    country_ratings_df = pd.concat(country_dfs, ignore_index=True) if country_dfs else pd.DataFrame()
    if 'Date' in country_ratings_df.columns:
        country_ratings_df['Date'] = pd.to_datetime(country_ratings_df['Date'])

    # Overview ratings
    overview_files = glob.glob(os.path.join(DATA_DIR, 'stats_ratings_*_overview.csv'))
    overview_dfs = []
    for file in overview_files:
        try:
            df = pd.read_csv(file, encoding='utf-16')
        except UnicodeError:
            df = pd.read_csv(file, encoding='utf-8')
        overview_dfs.append(df)
    
    overview_ratings_df = pd.concat(overview_dfs, ignore_index=True) if overview_dfs else pd.DataFrame()
    if 'Date' in overview_ratings_df.columns:
        overview_ratings_df['Date'] = pd.to_datetime(overview_ratings_df['Date'])

    return country_ratings_df, overview_ratings_df

def load_reviews_data():
    """Loads review data."""
    review_files = glob.glob(os.path.join(DATA_DIR, 'reviews_*.csv'))
    dfs = []
    for file in review_files:
        # Weird encoding once again so we try several formats
        try:
            df = pd.read_csv(file, encoding='utf-16')
        except UnicodeError:
            try:
                df = pd.read_csv(file, encoding='utf-8')
            except UnicodeError:
                df = pd.read_csv(file, encoding='latin1')
        dfs.append(df)

    if not dfs:
        return pd.DataFrame()

    reviews_df = pd.concat(dfs, ignore_index=True)
    return reviews_df

if __name__ == "__main__":
    # Test loading functions
    print("Loading Sales Data...")
    sales = load_sales_data()
    print(f"Sales Data Loaded: {len(sales)} records")
    print(sales.head())
    print("Amount of sales: ", sales.shape[0])

    print("\nLoading Crashes Data...")
    crashes = load_crashes_data()
    print(f"Crashes Data Loaded: {len(crashes)} records")
    print(crashes.head())
    print("Amount of crashes: ", crashes.shape[0])

    print("\nLoading Ratings Data...")
    country_ratings, overview_ratings = load_ratings_data()
    print(f"Country Ratings Loaded: {len(country_ratings)} records")
    print(country_ratings.head())
    print("Amount of country ratings: ", country_ratings.shape[0])
    print(f"Overview Ratings Loaded: {len(overview_ratings)} records")
    print(overview_ratings.head())
    print("Amount of overview ratings: ", overview_ratings.shape[0])
    
    print("\nLoading Reviews Data...")
    reviews = load_reviews_data()
    print(f"Reviews Loaded: {len(reviews)} records")
    print(reviews.head())
    print("Amount of reviews: ", reviews.shape[0])
