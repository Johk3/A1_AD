import pandas as pd
import geopandas as gpd
import json
import numpy as np
import os
from bokeh.plotting import figure, output_file, save
from bokeh.layouts import column, row, gridplot
from bokeh.models import (ColumnDataSource, HoverTool, LinearColorMapper, 
                          GeoJSONDataSource, CustomJS, Select, Slider, ColorBar, Div)
from bokeh.palettes import Viridis256, Cividis256, Inferno256
from bokeh.transform import factor_cmap

import data_processing as dp

# load the data
print("Loading data...")
sales = dp.load_sales_data()
crashes = dp.load_crashes_data()
country_ratings, overview_ratings = dp.load_ratings_data()

# do basic validation
if sales.empty:
    print("Warning: Sales data is empty.")
else:
    print(f"Sales data loaded: {len(sales)} records.")

if crashes.empty:
    print("Warning: Crashes data is empty.")

if country_ratings.empty:
    print("Warning: Ratings data is empty.")

# clean data 
if 'Transaction Date' in sales.columns:
    sales['Month'] = sales['Transaction Date'].dt.to_period('M').astype(str)
    sales['Date_Str'] = sales['Transaction Date'].dt.strftime('%Y-%m-%d')

# --- TASK 1 ---
print("Processing Task 1...")
# Group by Date
sales_daily = sales.groupby('Transaction Date').agg({
    'Charged Amount': 'sum',
    'Product ID': 'count'
}).rename(columns={'Charged Amount': 'Revenue', 'Product ID': 'Sales_Count'}).reset_index()

source_sales = ColumnDataSource(sales_daily)

p_sales = figure(title="Daily Sales Volume & Revenue", x_axis_type="datetime", 
                 width=900, height=350, tools="pan,wheel_zoom,box_zoom,reset,save")

# Plot the revenue
p_sales.line('Transaction Date', 'Revenue', source=source_sales, color='green', legend_label='Revenue (€)', line_width=2)
p_sales.circle('Transaction Date', 'Revenue', source=source_sales, color='green', fill_color='white', size=4)

# Plot the transaction count
p_volume = figure(title="Daily Transaction Count", x_axis_type="datetime", x_range=p_sales.x_range,
                  width=900, height=200, tools="pan,wheel_zoom,box_zoom,reset,save")
# Using teh vertical bar to show the sales volume and the width 36000000 is bokeh distance in ms which is about 10h
p_volume.vbar(x='Transaction Date', top='Sales_Count', source=source_sales, width=36000000, color='navy', alpha=0.5)

# Adding nice popup boxes on hover
p_sales.add_tools(HoverTool(tooltips=[("Date", "@{'Transaction Date'}{%F}"), ("Revenue", "@Revenue{0.2f}"), ("Count", "@Sales_Count")],
                            formatters={"@{'Transaction Date'}": 'datetime'}, mode='vline'))
p_volume.add_tools(HoverTool(tooltips=[("Date", "@{'Transaction Date'}{%F}"), ("Count", "@Sales_Count")],
                             formatters={"@{'Transaction Date'}": 'datetime'}, mode='vline'))


# --- TASK 2 ---
print("Processing Task 2...")
if 'Sku Id' in sales.columns:
    # Filter out the data
    sales['Sku Id'] = sales['Sku Id'].fillna('Unknown')
    
    # Prepare raw sales data, group by SKU, calculate the statistics of total money and total number of sales for each SKU
    # Then rename these new columns to look better, and reset index to convert SKU back from row index to normal column
    sku_stats = sales.groupby('Sku Id').agg({
        'Charged Amount': 'sum',
        'Product ID': 'count'
    }).rename(columns={'Charged Amount': 'Revenue', 'Product ID': 'Sales_Count'}).reset_index()
    
    # Convert pandas DF to a bokeh object so that it can be visualized with bokeh
    source_sku = ColumnDataSource(sku_stats)
    skus = sku_stats['Sku Id'].tolist()
    
    p_sku = figure(x_range=skus, title="Performance by Product Type", 
                   width=400, height=350, tools="hover,save")
    
    # Bar chart for Revenue
    p_sku.vbar(x='Sku Id', top='Revenue', source=source_sku, width=0.5, 
               color=factor_cmap('Sku Id', palette=Cividis256, factors=skus))
    
    p_sku.add_tools(HoverTool(tooltips=[("SKU", "@{Sku Id}"), ("Revenue", "@Revenue{0.2f}"), ("Count", "@Sales_Count")]))
else:
    p_sku = Div(text="Error: SKU ID column missing.")

# --- TASK 3 ---
print("Processing Task 3...")
if 'Date' in crashes.columns and 'Date' in country_ratings.columns:
    daily_avg_rating = country_ratings.groupby('Date')['Daily Average Rating'].mean().reset_index()
    stability_df = pd.merge(crashes, daily_avg_rating, on='Date', how='inner')
    
    # We use stability score to penalize the ratings based on teh number of daily crashes
    # the exponential decay makes sure that even a small number of crashes has a significant impact 
    stability_df['Stability_Score'] = (stability_df['Daily Average Rating'] * np.exp(-0.01 * stability_df['Daily Crashes'])).clip(0, 5)
    
    source_stab = ColumnDataSource(stability_df) 
    
    p_stab = figure(title="Stability Score vs Crashes", x_axis_label='Daily Crashes', y_axis_label='Stability Score',
                    width=450, height=350, tools="pan,wheel_zoom,reset,save")
    
    p_stab.scatter('Daily Crashes', 'Stability_Score', source=source_stab, size=8, color="firebrick", alpha=0.6)
    
    p_stab.add_tools(HoverTool(tooltips=[("Date", "@Date{%F}"), ("Crashes", "@{Daily Crashes}"), ("Score", "@Stability_Score{0.2f}")],
                               formatters={'@Date': 'datetime'}))
else:
    p_stab = Div(text="Error: Missing Crash or Rating Data.")


# --- TASK 4 ---
print("Processing Task 4...")

# Normalize country data
if 'Country of Buyer' in sales.columns:
    sales['Country of Buyer'] = sales['Country of Buyer'].astype(str).str.upper()

# World map, by default using the online copy
try:
    world = gpd.read_file("https://naciscdn.org/naturalearth/110m/cultural/ne_110m_admin_0_countries.zip")
except:
    try:
        world = gpd.read_file(gpd.datasets.get_path('naturalearth_lowres'))
    except:
        world = gpd.GeoDataFrame()

if not world.empty:
    # Identify ISO column
    # We would need the countries to be in ISO A2, if they are in A3 this program probably wont work
    iso_col = None
    for col in ['ISO_A2', 'ISO_A2_EH', 'iso_a2']:
        if col in world.columns:
            iso_col = col
            break
    
    if not iso_col:
        # Fallback 
        iso_col = 'ISO_A3' 
        print("Fallback: Using ISO_A3 but this might not work as intended.")
    
    # Aggregation
    geo_agg = sales.groupby(['Country of Buyer', 'Month']).agg({
        'Charged Amount': 'sum',
        'Product ID': 'count'
    }).rename(columns={'Charged Amount': 'Revenue', 'Product ID': 'Sales_Volume'}).reset_index()
    
    # Add ratings
    geo_ratings = country_ratings.groupby('Country')['Total Average Rating'].mean().reset_index()
    geo_ratings['Country'] = geo_ratings['Country'].astype(str).str.upper()
    
    geo_agg = pd.merge(geo_agg, geo_ratings, left_on='Country of Buyer', right_on='Country', how='left')
    
    months = sorted(geo_agg['Month'].unique())
    month_data = {}
    
    for m in months:
        subset = geo_agg[geo_agg['Month'] == m]
        merged = world.merge(subset, left_on=iso_col, right_on='Country of Buyer', how='left')
        
        # The dataset contains a lot of empty values so we fill NaNs 
        merged['Revenue'] = merged['Revenue'].fillna(0)
        merged['Sales_Volume'] = merged['Sales_Volume'].fillna(0)
        merged['Total Average Rating'] = merged['Total Average Rating'].fillna(0)
        
        month_data[m] = merged.to_json()
    
    curr_month = months[0] if months else '2021-01'
    geo_source = GeoJSONDataSource(geojson=month_data.get(curr_month, '{}'))
    
    mapper = LinearColorMapper(palette=Viridis256, low=0, high=geo_agg['Revenue'].max() if not geo_agg.empty else 100)
    
    p_map = figure(title="Geographical Performance", height=500, width=900, 
                   tools="pan,wheel_zoom,reset,save", x_axis_location=None, y_axis_location=None)
    
    renderer = p_map.patches('xs', 'ys', source=geo_source,
                             fill_color={'field': 'Revenue', 'transform': mapper},
                             line_color='white', line_width=0.5, fill_alpha=1)
    
    p_map.add_tools(HoverTool(tooltips=[("Country", "@ADMIN"), ("Revenue", "@Revenue{0.00}"), ("Vol", "@Sales_Volume"), ("Rating", "@{Total Average Rating}{0.0}")]))
    
    slider = Slider(start=0, end=max(0, len(months)-1), value=0, step=1, title="Month")
    select = Select(title="Metric", value="Revenue", options=["Revenue", "Sales_Volume", "Total Average Rating"])
    
    # Using a JS callback for an interactive experience by iterating over the months
    callback = CustomJS(args=dict(source=geo_source, renderer=renderer, mapper=mapper, 
                                  data=month_data, months=months, slider=slider, select=select), code="""
        const m = months[slider.value];
        const f = select.value;
        if(data[m]) {
            source.geojson = data[m];
            renderer.glyph.fill_color.field = f;
            
            // Auto-scale
            const feats = JSON.parse(source.geojson).features;
            let max_v = 0;
            for(let i=0; i<feats.length; i++) {
                let v = feats[i].properties[f];
                if(v > max_v) max_v = v;
            }
            mapper.high = max_v || 1;
            source.change.emit();
        }
    """)
    
    slider.js_on_change('value', callback)
    select.js_on_change('value', callback)
    
    map_layout = column(row(select, slider), p_map)

else:
    map_layout = Div(text="Error: Could not load world map.")


# Fancy header
header = Div(text="""
    <div style="
        background: linear-gradient(90deg, #064e3b 0%, #10b981 100%); 
        color: #ffffff; 
        padding: 30px; 
        border-radius: 12px; 
        font-family: 'Segoe UI', Tahoma, Geneva, Verdana, sans-serif;
        text-align: left;
        margin: 10px 0px 25px 0px;
        box-shadow: 0 10px 15px -3px rgba(0, 0, 0, 0.1);
        border-left: 10px solid #fbbf24;
    ">
        <h1 style="margin: 0; font-size: 2.8em; font-weight: 800; text-transform: uppercase; letter-spacing: -1px;">
            DnD Data & Diagrams
        </h1>
        <p style="margin: 8px 0 0; font-size: 1.3em; color: #d1fae5; font-weight: 300;">
            Insights for the DnD App
        </p>
    </div>
""", width=900)

layout = column(
    header,
    p_sales, 
    p_volume,
    row(p_sku, p_stab),
    map_layout
)

output_file("DnDDataDisplayed.html")
save(layout)
print("Dashboard generated successfully.")