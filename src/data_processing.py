import pandas as pd
import os
import glob

# Path to the assignment data
DATA_DIR = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), 'assignment1 data')

def load_sales_data():
    """Load and normalize sales data."""
    sales_files = glob.glob(os.path.join(DATA_DIR, 'sales_*.csv'))
    dfs = []
    
    TARGET_COLS = {
        'Transaction Date': ['Transaction Date', 'Order Charged Date', 'Date'],
        'Charged Amount': ['Amount (Merchant Currency)', 'Charged Amount'],
        'Country of Buyer': ['Buyer Country', 'Country of Buyer'],
        'Product ID': ['Product id', 'Product ID'],
        'Transaction Type': ['Transaction Type', 'Financial Status'],
        'Sku Id': ['Sku Id', 'SKU ID']
    }

    for file in sales_files:
        try:
            # Try different encodings due to some files having different formats
            try:
                df = pd.read_csv(file, encoding='utf-8')
            except UnicodeError:
                df = pd.read_csv(file, encoding='utf-16')
                
            # Normalize Columns
            found_cols = {}
            for target, alternatives in TARGET_COLS.items():
                for alt in alternatives:
                    if alt in df.columns:
                        found_cols[alt] = target
                        break
            
            # Rename what we found
            df = df.rename(columns=found_cols)
            
            # Check for essential columns 
            # we can survive without SKU if needed, but need Date/Amount/ID
            essentials = ['Transaction Date', 'Charged Amount', 'Product ID']
            if not set(essentials).issubset(df.columns):
                print(f"Skipping {os.path.basename(file)}: Missing essential columns.")
                continue

            # Standardize transaction type
            if 'Transaction Type' in df.columns:
                 df['Transaction Type'] = df['Transaction Type'].replace({'Charged': 'Charge'})

            dfs.append(df)

        except Exception as e:
            print(f"Error reading {file}: {e}")
    
    if not dfs:
        return pd.DataFrame()

    full_sales_df = pd.concat(dfs, ignore_index=True)

    # We only care about this target app id so we filter for it
    target_app_id = 'com.vansteinengroentjes.apps.ddfive'
    ddfive_sales = full_sales_df[full_sales_df['Product ID'] == target_app_id].copy()
    
    # We are only looking for charge, and we can get this from 
    # the previously standardized transaction type
    if 'Transaction Type' in ddfive_sales.columns:
        ddfive_sales = ddfive_sales[ddfive_sales['Transaction Type'] == 'Charge']

    ddfive_sales['Transaction Date'] = pd.to_datetime(ddfive_sales['Transaction Date'],format='mixed', dayfirst=False) # Using a mixed approach because pd defaults to expecting m d, y but sometimes the csv uses ISO format
    ddfive_sales['Charged Amount'] = pd.to_numeric(ddfive_sales['Charged Amount'], errors='coerce').fillna(0)
    
    if 'Sku Id' in ddfive_sales.columns:
        ddfive_sales['Sku Id'] = ddfive_sales['Sku Id'].fillna('unknown')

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
    #exit(0)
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
