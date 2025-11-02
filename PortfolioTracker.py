import tkinter as tk
from tkinter import ttk, messagebox
import pandas as pd
import matplotlib.pyplot as plt
from matplotlib.backends.backend_tkagg import FigureCanvasTkAgg
import numpy as np
import random
from matplotlib.colors import to_hex

class PortfolioManagerApp:
    def __init__(self, master):
        self.master = master
        master.title("Python Portfolio Manager (Tkinter/Matplotlib)")

        # --- 1. Data Model Initialization (Using Pandas for easy handling) ---
        initial_data = {
            'Ticker': ['AAPL', 'MSFT', 'VTI', 'TLT', 'BTCUSD'],
            'Security Type': ['Stock', 'Stock', 'ETF', 'Bond', 'Crypto'],
            'Shares': [20.0, 10.0, 30.0, 40.0, 0.5],
            'Price': [180.00, 350.00, 220.00, 95.00, 35000.00],
            'Purchase Price': [150.00, 300.00, 200.00, 100.00, 25000.00],
        }
        self.portfolio_df = pd.DataFrame(initial_data)
        self.calculate_metrics()

        # --- 2. Main Layout Frames ---
        self.main_frame = ttk.Frame(master, padding="10 10 10 10")
        self.main_frame.grid(row=0, column=0, sticky=(tk.W, tk.E, tk.N, tk.S))
        master.grid_columnconfigure(0, weight=1)
        master.grid_rowconfigure(0, weight=1)

        # Set up grid configuration
        self.main_frame.grid_columnconfigure(0, weight=3, uniform="group1") # Charts Column
        self.main_frame.grid_columnconfigure(1, weight=2, uniform="group1") # Input/Pie Column
        self.main_frame.grid_rowconfigure(0, weight=1)
        self.main_frame.grid_rowconfigure(1, weight=1)
        self.main_frame.grid_rowconfigure(2, weight=1)

        # --- 3. Chart Frames & Canvases ---

        # Frame for Positions Bar Chart (Left, Top)
        self.positions_frame = ttk.LabelFrame(self.main_frame, text="My Positions (Value)", padding="10")
        self.positions_frame.grid(row=0, column=0, padx=5, pady=5, sticky=(tk.W, tk.E, tk.N, tk.S))
        self.positions_fig, self.positions_ax = plt.subplots(figsize=(4, 3))
        self.positions_canvas = FigureCanvasTkAgg(self.positions_fig, master=self.positions_frame)
        self.positions_widget = self.positions_canvas.get_tk_widget()
        self.positions_widget.pack(fill=tk.BOTH, expand=True)

        # Frame for Returns Bar Chart (Left, Middle)
        self.returns_frame = ttk.LabelFrame(self.main_frame, text="My Returns (%)", padding="10")
        self.returns_frame.grid(row=1, column=0, padx=5, pady=5, sticky=(tk.W, tk.E, tk.N, tk.S))
        self.returns_fig, self.returns_ax = plt.subplots(figsize=(4, 3))
        self.returns_canvas = FigureCanvasTkAgg(self.returns_fig, master=self.returns_frame)
        self.returns_widget = self.returns_canvas.get_tk_widget()
        self.returns_widget.pack(fill=tk.BOTH, expand=True)

        # Frame for Breakdown Pie Chart (Right, Top)
        self.breakdown_frame = ttk.LabelFrame(self.main_frame, text="Portfolio Breakdown", padding="10")
        self.breakdown_frame.grid(row=0, column=1, padx=5, pady=5, sticky=(tk.W, tk.E, tk.N, tk.S))
        self.breakdown_fig, self.breakdown_ax = plt.subplots(figsize=(4, 3))
        self.breakdown_canvas = FigureCanvasTkAgg(self.breakdown_fig, master=self.breakdown_frame)
        self.breakdown_widget = self.breakdown_canvas.get_tk_widget()
        self.breakdown_widget.pack(fill=tk.BOTH, expand=True)


        # --- 4. Data Table (Treeview) Setup (Right, Bottom) ---
        self.data_frame = ttk.LabelFrame(self.main_frame, text="Current Portfolio Positions", padding="10")
        self.data_frame.grid(row=2, column=0, columnspan=2, padx=5, pady=5, sticky=(tk.W, tk.E, tk.N, tk.S))
        self.data_frame.grid_columnconfigure(0, weight=1)
        self.data_frame.grid_rowconfigure(0, weight=1)

        self.tree = ttk.Treeview(self.data_frame, columns=('Ticker', 'Type', 'Shares', 'Price', 'Value', 'Cost', 'Return%'), show='headings')
        self.tree.grid(row=0, column=0, sticky='nsew')
        
        # Configure Columns
        cols = [('Ticker', 60), ('Type', 100), ('Shares', 60), ('Price', 80), ('Value', 90), ('Cost', 90), ('Return%', 80)]
        for col, width in cols:
            self.tree.heading(col, text=col)
            self.tree.column(col, width=width, anchor=tk.CENTER)

        # Add a scrollbar
        scrollbar = ttk.Scrollbar(self.data_frame, orient=tk.VERTICAL, command=self.tree.yview)
        self.tree.configure(yscrollcommand=scrollbar.set)
        scrollbar.grid(row=0, column=1, sticky='ns')
        
        # --- 5. Input Form (Right, Middle) ---
        self.input_frame = ttk.LabelFrame(self.main_frame, text="Add New Position", padding="10")
        self.input_frame.grid(row=1, column=1, padx=5, pady=5, sticky=(tk.W, tk.E, tk.N, tk.S))

        fields = ['Ticker', 'Shares', 'Current Price ($)', 'Purchase Price ($)', 'Security Type']
        self.entries = {}
        types = ['Stock', 'ETF', 'Bond', 'International', 'Crypto']

        for i, field in enumerate(fields):
            ttk.Label(self.input_frame, text=field + ":").grid(row=i, column=0, padx=5, pady=2, sticky=tk.W)
            if field == 'Security Type':
                var = tk.StringVar(self.input_frame)
                var.set(types[0]) # default value
                entry = ttk.Combobox(self.input_frame, textvariable=var, values=types)
            else:
                entry = ttk.Entry(self.input_frame)
            
            entry.grid(row=i, column=1, padx=5, pady=2, sticky=(tk.W, tk.E))
            self.entries[field] = entry

        ttk.Button(self.input_frame, text="Add Position", command=self.add_position).grid(row=len(fields), column=0, columnspan=2, pady=10)

        # --- 6. Initial Update ---
        self.update_all()

    # --- Calculation Logic ---

    def calculate_metrics(self):
        """Calculates Value, Cost Basis, and Total Return % for the DataFrame."""
        try:
            # Ensure Shares, Price, and Purchase Price are numeric
            self.portfolio_df['Shares'] = pd.to_numeric(self.portfolio_df['Shares'])
            self.portfolio_df['Price'] = pd.to_numeric(self.portfolio_df['Price'])
            self.portfolio_df['Purchase Price'] = pd.to_numeric(self.portfolio_df['Purchase Price'])
            
            self.portfolio_df['Value'] = self.portfolio_df['Shares'] * self.portfolio_df['Price']
            self.portfolio_df['Cost Basis'] = self.portfolio_df['Shares'] * self.portfolio_df['Purchase Price']
            
            # Use np.where to safely calculate Total Return % (avoiding division by zero)
            self.portfolio_df['Total Return %'] = np.where(
                self.portfolio_df['Purchase Price'] != 0,
                ((self.portfolio_df['Price'] - self.portfolio_df['Purchase Price']) / self.portfolio_df['Purchase Price']) * 100,
                0.0
            )
            self.portfolio_df['Total Return'] = self.portfolio_df['Value'] - self.portfolio_df['Cost Basis']
            
        except Exception as e:
            print(f"Error during metrics calculation: {e}")
            messagebox.showerror("Data Error", "Could not calculate portfolio metrics. Please check data types.")

    # --- Update Functions ---

    def update_treeview(self):
        """Refreshes the data table."""
        # Clear existing rows
        for item in self.tree.get_children():
            self.tree.delete(item)
        
        # Insert new rows
        for index, row in self.portfolio_df.iterrows():
            self.tree.insert('', tk.END, values=(
                row['Ticker'],
                row['Security Type'],
                f"{row['Shares']:.2f}",
                f"${row['Price']:.2f}",
                f"${row['Value']:,.2f}",
                f"${row['Cost Basis']:,.2f}",
                f"{row['Total Return %']:.2f}%"
            ))

    def update_positions_chart(self):
        """Updates the 'My Positions' Bar Chart."""
        self.positions_ax.clear()
        
        if self.portfolio_df.empty:
            self.positions_ax.text(0.5, 0.5, "No Data", ha='center', va='center')
        else:
            # Sort by value for better visualization
            df_sorted = self.portfolio_df.sort_values(by='Value', ascending=False)
            
            bars = self.positions_ax.bar(df_sorted['Ticker'], df_sorted['Value'], color='#3498db')
            self.positions_ax.set_ylabel('Current Value ($)', fontsize=8)
            self.positions_ax.tick_params(axis='x', rotation=45, labelsize=8)
            self.positions_ax.tick_params(axis='y', labelsize=8)
            self.positions_ax.set_title('My Positions (By Value)', fontsize=10)
            self.positions_ax.grid(axis='y', linestyle='--', alpha=0.6)
            
            # Optional: Add value labels on top of bars
            # for bar in bars:
            #     height = bar.get_height()
            #     self.positions_ax.text(bar.get_x() + bar.get_width()/2., height,
            #             f'${height:,.0f}', ha='center', va='bottom', fontsize=6)
        
        self.positions_fig.tight_layout()
        self.positions_canvas.draw()

    def update_breakdown_chart(self):
        """Updates the 'Portfolio Breakdown' Pie Chart."""
        self.breakdown_ax.clear()
        
        if self.portfolio_df.empty:
            self.breakdown_ax.text(0.5, 0.5, "No Data", ha='center', va='center')
        else:
            breakdown = self.portfolio_df.groupby('Security Type')['Value'].sum()
            
            if breakdown.sum() == 0:
                 self.breakdown_ax.text(0.5, 0.5, "Zero Total Value", ha='center', va='center')
            else:
                # Custom colors for security types (to match common conventions)
                colors = {'Stock': '#e74c3c', 'ETF': '#3498db', 'Bond': '#2ecc71', 
                          'International': '#f1c40f', 'Crypto': '#9b59b6'}
                
                labels = breakdown.index
                sizes = breakdown.values
                
                # Assign colors based on index, using defaults for missing types
                pie_colors = [colors.get(label, to_hex(np.random.rand(3))) for label in labels]

                self.breakdown_ax.pie(sizes, labels=labels, autopct='%1.1f%%', startangle=90, 
                                      colors=pie_colors, wedgeprops={'edgecolor': 'black', 'linewidth': 1})
                self.breakdown_ax.axis('equal') # Equal aspect ratio ensures that pie is drawn as a circle.
                self.breakdown_ax.set_title('Portfolio Breakdown by Type', fontsize=10)
        
        self.breakdown_fig.tight_layout()
        self.breakdown_canvas.draw()

    def update_returns_chart(self):
        """Updates the 'My Returns' Horizontal Bar Chart."""
        self.returns_ax.clear()

        if self.portfolio_df.empty:
            self.returns_ax.text(0.5, 0.5, "No Data", ha='center', va='center')
        else:
            # Sort by return %
            df_sorted = self.portfolio_df.sort_values(by='Total Return %', ascending=True)

            # Define colors: green for positive, red for negative
            colors = ['#2ecc71' if x >= 0 else '#e74c3c' for x in df_sorted['Total Return %']]
            
            bars = self.returns_ax.barh(df_sorted['Ticker'], df_sorted['Total Return %'], color=colors)
            self.returns_ax.set_xlabel('Total Return (%)', fontsize=8)
            self.returns_ax.tick_params(axis='x', labelsize=8)
            self.returns_ax.tick_params(axis='y', labelsize=8)
            self.returns_ax.set_title('My Returns (Percent)', fontsize=10)
            self.returns_ax.axvline(0, color='grey', linewidth=0.8) # Zero line
            self.returns_ax.grid(axis='x', linestyle='--', alpha=0.6)
            
            # Adjust y-axis limits to prevent labels from being cut off
            self.returns_ax.set_ylim(-0.5, len(df_sorted['Ticker']) - 0.5)

        self.returns_fig.tight_layout()
        self.returns_canvas.draw()

    def update_all(self):
        """Calls all update methods."""
        self.calculate_metrics()
        self.update_treeview()
        self.update_positions_chart()
        self.update_breakdown_chart()
        self.update_returns_chart()

    # --- User Interaction Logic ---
    
    def add_position(self):
        """Handles the submission of a new position from the input form."""
        new_data = {}
        try:
            # Basic input validation
            new_data['Ticker'] = self.entries['Ticker'].get().strip().upper()
            if not new_data['Ticker']:
                raise ValueError("Ticker cannot be empty.")
            
            new_data['Shares'] = float(self.entries['Shares'].get())
            new_data['Price'] = float(self.entries['Current Price ($)'].get())
            new_data['Purchase Price'] = float(self.entries['Purchase Price ($)'].get())
            new_data['Security Type'] = self.entries['Security Type'].get()

            if new_data['Shares'] <= 0 or new_data['Purchase Price'] <= 0:
                raise ValueError("Shares and Purchase Price must be positive.")

        except ValueError as e:
            messagebox.showerror("Input Error", f"Invalid input: {e}\nPlease ensure Shares, Price, and Purchase Price are numbers.")
            return

        # Check if Ticker already exists
        if new_data['Ticker'] in self.portfolio_df['Ticker'].values:
            messagebox.showwarning("Warning", f"Ticker {new_data['Ticker']} already exists. Please delete the old entry and re-add it if you need to update.")
            return

        # Add new data as a single-row DataFrame and concatenate
        new_row_df = pd.DataFrame([new_data])
        self.portfolio_df = pd.concat([self.portfolio_df, new_row_df], ignore_index=True)
        
        # Clear the input fields
        for field in self.entries:
            if field != 'Security Type':
                self.entries[field].delete(0, tk.END)
        
        # Refresh all views
        self.update_all()
        messagebox.showinfo("Success", f"Position {new_data['Ticker']} added successfully!")


if __name__ == '__main__':
    # Initialize the main Tkinter window
    root = tk.Tk()
    # Apply a modern theme to the Tkinter widgets
    try:
        root.tk.call("source", "azure.tcl") # Attempt to load modern Azure theme if available
        root.tk.call("set_theme", "light")
    except tk.TclError:
        # Fallback if theme is not available
        pass 
        
    app = PortfolioManagerApp(root)
    root.mainloop()
