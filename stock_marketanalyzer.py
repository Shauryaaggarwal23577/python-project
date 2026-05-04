# =================================================================
# STOCK MARKET ANALYZER (Beginner Friendly Version)
# This script downloads stock data, calculates averages, and plots
# graphs using popular Python libraries like Pandas and Matplotlib.
# =================================================================

import tkinter as tk
from tkinter import messagebox,ttk
import yfinance as yf
import pandas as pd
import matplotlib.pyplot as plt
from pymongo import MongoClient

# --- DATABASE SETUP ---
# We try to connect to MongoDB, but the app works fine even without it.
try:
    client=MongoClient("mongodb://localhost:27017/",serverSelectionTimeoutMS=2000)
    client.server_info()
    db=client["stockDB"]
    collection=db["stocks"]
    DB_CONNECTED=True
except Exception:
    DB_CONNECTED=False

# --- GLOBAL VARIABLES ---
# These variables store data that different functions need to access.
current_dataframe=None
current_symbol=""

# --- FUNCTIONS ---

def load_stock_data():
    """Downloads data from Yahoo Finance based on the user's input."""
    global current_dataframe,current_symbol

    symbol=entry_symbol.get().upper().strip()

    if symbol=="":
        messagebox.showwarning("Input Error","Please enter a symbol like 'AAPL' or 'TCS.NS'")
        return

    try:
        df=yf.download(symbol,start="2023-01-01",end="2024-01-01")

        if df.empty:
            messagebox.showerror("No Data",f"Could not find any data for '{symbol}'")
            return

        if isinstance(df.columns,pd.MultiIndex):
            df.columns=df.columns.get_level_values(0)

        df=df.reset_index()

        current_dataframe=df
        current_symbol=symbol

        refresh_table_display(df)
        messagebox.showinfo("Success",f"Data for {symbol} loaded successfully!")

    except Exception as e:
        messagebox.showerror("Error",f"An unexpected error occurred: {e}")

def run_technical_analysis():
    """Calculates Moving Averages (MA) using Pandas."""
    global current_dataframe

    if current_dataframe is None:
        messagebox.showwarning("Step Missing","Please 'Load Data' first!")
        return

    current_dataframe['MA50']=current_dataframe['Close'].rolling(window=50).mean()
    current_dataframe['MA100']=current_dataframe['Close'].rolling(window=100).mean()

    refresh_table_display(current_dataframe)
    messagebox.showinfo("Analysis","Moving Averages (50 & 100) have been calculated.")

def show_chart():
    """Opens a new window with a price chart showing only market price."""
    if current_dataframe is None:
        messagebox.showwarning("Step Missing","Load data first!")
        return

    plt.figure(figsize=(10,5))
    plt.plot(current_dataframe['Date'],current_dataframe['Close'],label="Market Price",color='blue')

    plt.title(f"Market Price History for {current_symbol}")
    plt.xlabel("Date")
    plt.ylabel("Price (USD/INR)")
    plt.legend()
    plt.grid(True)
    plt.show()

def refresh_table_display(df):
    """Updates the visual table in the GUI with data from the DataFrame."""
    for item in tree.get_children():
        tree.delete(item)

    columns=list(df.columns)
    tree["columns"]=columns

    for col in columns:
        tree.heading(col,text=col)
        tree.column(col,width=100)

    preview_data=df.tail(50).round(2)
    for index,row in preview_data.iterrows():
        row_values=[str(val) for val in row]
        tree.insert("", "end",values=row_values)

def save_summary_to_db():
    """Saves a simple summary of the stock to MongoDB."""
    if not DB_CONNECTED:
        messagebox.showerror("DB Error","MongoDB is not running on your computer.")
        return
    if current_dataframe is None:
        messagebox.showwarning("No Data","Nothing to save yet.")
        return

    summary={
        "symbol":current_symbol,
        "average_price":float(current_dataframe['Close'].mean()),
        "highest_price":float(current_dataframe['Close'].max()),
        "lowest_price":float(current_dataframe['Close'].min())
    }

    collection.insert_one(summary)
    messagebox.showinfo("Database",f"Summary for {current_symbol} saved to MongoDB.")

# --- GUI LAYOUT ---

app=tk.Tk()
app.title("Beginner Stock Analyzer")
app.geometry("900x600")

# 1. Input Section
input_frame=tk.Frame(app,pady=10)
input_frame.pack()

tk.Label(input_frame,text="Stock Symbol:").grid(row=0,column=0,padx=5)
entry_symbol=tk.Entry(input_frame)
entry_symbol.insert(0,"AAPL")
entry_symbol.grid(row=0,column=1,padx=5)

# 2. Buttons Section
button_frame=tk.Frame(app,pady=10)
button_frame.pack()

tk.Button(button_frame,text="1. Load Data",command=load_stock_data,width=15).grid(row=0,column=0,padx=5)
tk.Button(button_frame,text="2. Analyze",command=run_technical_analysis,width=15).grid(row=0,column=1,padx=5)
tk.Button(button_frame,text="3. Show Plot",command=show_chart,width=15).grid(row=0,column=2,padx=5)
tk.Button(button_frame,text="Save to DB",command=save_summary_to_db,width=15).grid(row=0,column=3,padx=5)

# 3. Table Section
table_label=tk.Label(app,text="Data Preview (Last 50 Days):",font=("Arial",10,"bold"))
table_label.pack(pady=(10,0))

tree_frame=tk.Frame(app)
tree_frame.pack(fill="both",expand=True,padx=20,pady=10)

tree=ttk.Treeview(tree_frame,show="headings")
tree.pack(side="left",fill="both",expand=True)

scrollbar=ttk.Scrollbar(tree_frame,orient="vertical",command=tree.yview)
tree.configure(yscrollcommand=scrollbar.set)
scrollbar.pack(side="right",fill="y")

# Start the application
app.mainloop()