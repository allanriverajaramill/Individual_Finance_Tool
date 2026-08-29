import tkinter as tk
from tkinter import messagebox, ttk
import csv
import hashlib
import os
import pandas as pd
import matplotlib.pyplot as plt

# Constants
USERS_FILE = "users.csv"
DATA_FOLDER = "user_data"

# Global variable to store the logged-in username
current_username = None

# Ensure the users file and data folder exist
if not os.path.exists(USERS_FILE):
    with open(USERS_FILE, mode='w', newline='') as file:
        writer = csv.writer(file)
        writer.writerow(["Username", "Password"])

if not os.path.exists(DATA_FOLDER):
    os.makedirs(DATA_FOLDER)

def hash_password(password):
    """Hash the password for secure storage."""
    return hashlib.sha256(password.encode()).hexdigest()

def register_user():
    """Register a new user."""
    username = reg_username_entry.get()
    password = reg_password_entry.get()

    hashed_password = hash_password(password)

    try:
        with open(USERS_FILE, mode='r') as file:
            users = [row[0] for row in csv.reader(file)]
            if username in users:
                messagebox.showerror("Error", "Username already exists. Please try again.")
                return

        with open(USERS_FILE, mode='a', newline='') as file:
            writer = csv.writer(file)
            writer.writerow([username, hashed_password])
            pd.DataFrame(columns=["Date", "Category", "Type", "Amount", "Description"]).to_csv(
                os.path.join(DATA_FOLDER, f"{username}_finance.csv"), index=False
            )
            pd.DataFrame(columns=["Month", "Category", "Budget"]).to_csv(
                os.path.join(DATA_FOLDER, f"{username}_budget.csv"), index=False
            )
        messagebox.showinfo("Success", "Registration successful! You can now log in.")
    except FileNotFoundError:
        messagebox.showerror("Error", "Users file not found. Please check the path.")

def login_user():
    """Log in an existing user."""
    global current_username
    username = login_username_entry.get()
    password = login_password_entry.get()

    hashed_password = hash_password(password)

    with open(USERS_FILE, mode='r') as file:
        for row in csv.reader(file):
            if row[0] == username and row[1] == hashed_password:
                current_username = username
                messagebox.showinfo("Success", "Login successful!")
                update_username_labels()
                show_transaction_tab()
                return

    messagebox.showerror("Error", "Invalid username or password. Please try again.")

def update_username_labels():
    """Update the username labels in all tabs."""
    trans_username_label.config(text=f"Logged in as: {current_username}")
    salary_username_label.config(text=f"Logged in as: {current_username}")
    budget_username_label.config(text=f"Logged in as: {current_username}")
    view_budget_username_label.config(text=f"Logged in as: {current_username}")
    summary_username_label.config(text=f"Logged in as: {current_username}")
    visualize_username_label.config(text=f"Logged in as: {current_username}")

def add_transaction():
    """Add a transaction for the logged-in user and provide budget warnings."""
    global current_username
    date = trans_date_entry.get().strip()
    category = trans_category_combobox.get()
    trans_type = trans_type_combobox.get()
    amount = float(trans_amount_entry.get().strip())
    description = trans_description_entry.get().strip()

    # Read existing transactions and budgets
    finance_file_path = os.path.join(DATA_FOLDER, f"{current_username}_finance.csv")
    budget_file_path = os.path.join(DATA_FOLDER, f"{current_username}_budget.csv")
    finance_df = pd.read_csv(finance_file_path)
    budget_df = pd.read_csv(budget_file_path)

    # Add the transaction
    new_entry = pd.DataFrame([{
        "Date": date,
        "Category": category,
        "Type": trans_type,
        "Amount": amount,
        "Description": description
    }])
    finance_df = pd.concat([finance_df, new_entry], ignore_index=True)
    finance_df.to_csv(finance_file_path, index=False)
    messagebox.showinfo("Success", "Transaction added successfully!")

    # Budget warnings for expense transactions
    if trans_type == "Expense":
        transaction_month = "-".join(date.split("-")[:2])

        # Filter expenses for the current category and month
        finance_df["Month"] = finance_df["Date"].str[:7]
        monthly_expenses = finance_df[
            (finance_df["Month"] == transaction_month) &
            (finance_df["Category"] == category) &
            (finance_df["Type"] == "Expense")
        ]["Amount"].sum()

        # Check the budget for the category in the current month
        category_budget = budget_df[
            (budget_df["Month"] == transaction_month) &
            (budget_df["Category"] == category)
        ]
        if not category_budget.empty:
            budget_amount = category_budget["Budget"].iloc[0]
            if monthly_expenses > budget_amount:
                messagebox.showwarning("Warning", f"You have exceeded the budget for {category} in {transaction_month} by ${monthly_expenses - budget_amount:.2f}!")
            elif monthly_expenses >= 0.9 * budget_amount:
                messagebox.showwarning("Alert", f"You have spent 90% of the budget for {category} in {transaction_month}!")

def auto_record_salary():
    """Automatically record salary income transactions for every month."""
    global current_username
    salary = float(salary_entry.get().strip())

    # Load the user's finance data
    finance_file_path = os.path.join(DATA_FOLDER, f"{current_username}_finance.csv")
    finance_df = pd.read_csv(finance_file_path)

    if finance_df.empty:
        messagebox.showerror("Error", "No transactions found. Please add a transaction before recording salary.")
        return

    # Extract the range of months from the first and last transaction
    finance_df["Date"] = finance_df["Date"].astype(str)
    first_month = "-".join(finance_df["Date"].min().split("-")[:2])
    last_month = "-".join(finance_df["Date"].max().split("-")[:2])

    # Generate months between the first and last transaction
    first_year, first_month_num = map(int, first_month.split("-"))
    last_year, last_month_num = map(int, last_month.split("-"))

    new_entries = []
    for year in range(first_year, last_year + 1):
        start_month = first_month_num if year == first_year else 1
        end_month = last_month_num if year == last_year else 12

        for month in range(start_month, end_month + 1):
            month_str = f"{year}-{month:02d}"
            salary_date = f"{month_str}-01"

            # Check if a salary transaction already exists for this month
            existing_salary = finance_df[
                (finance_df["Category"] == "Salary") &
                (finance_df["Date"] == salary_date) &
                (finance_df["Description"] == "Monthly Salary")
            ]

            if existing_salary.empty:
                # Add a new salary transaction
                new_entries.append({
                    "Date": salary_date,
                    "Category": "Salary",
                    "Type": "Income",
                    "Amount": salary,
                    "Description": "Monthly Salary"
                })

    # Append new salary transactions to the DataFrame
    if new_entries:
        new_entries_df = pd.DataFrame(new_entries)
        finance_df = pd.concat([finance_df, new_entries_df], ignore_index=True)

        # Sort the DataFrame by date
        finance_df = finance_df.sort_values(by="Date").reset_index(drop=True)

        # Save the updated and sorted DataFrame back to the CSV file
        finance_df.to_csv(finance_file_path, index=False)
        messagebox.showinfo("Success", f"Salary recorded for {len(new_entries)} months.")
    else:
        messagebox.showinfo("Info", "All monthly salaries are already recorded.")

def set_budget():
    """Set or update a monthly budget for a specific category."""
    global current_username
    month = budget_month_entry.get().strip()
    category = budget_category_combobox.get()
    new_budget = float(budget_amount_entry.get().strip())

    file_path = os.path.join(DATA_FOLDER, f"{current_username}_budget.csv")
    budget_df = pd.read_csv(file_path)

    # Check if the budget for the selected category and month exists
    existing_entry = (budget_df["Month"] == month) & (budget_df["Category"] == category)
    if existing_entry.any():
        # Update the existing budget
        budget_df.loc[existing_entry, "Budget"] = new_budget
        messagebox.showinfo("Success", f"Updated budget for {category} in {month}: ${new_budget:.2f}")
    else:
        # Add a new budget entry
        new_entry = pd.DataFrame([{"Month": month, "Category": category, "Budget": new_budget}])
        budget_df = pd.concat([budget_df, new_entry], ignore_index=True)
        messagebox.showinfo("Success", f"Set new budget for {category} in {month}: ${new_budget:.2f}")

    # Save the updated budget to the CSV file
    budget_df.to_csv(file_path, index=False)
def view_budget():
    """View the budget and spending for a specific month."""
    global current_username
    month = budget_view_month_entry.get().strip()

    budget_file_path = os.path.join(DATA_FOLDER, f"{current_username}_budget.csv")
    finance_file_path = os.path.join(DATA_FOLDER, f"{current_username}_finance.csv")

    # Load budgets and transactions
    budget_df = pd.read_csv(budget_file_path)
    finance_df = pd.read_csv(finance_file_path)

    # Check if there are budgets for the given month
    month_budgets = budget_df[budget_df["Month"] == month]
    if month_budgets.empty:
        messagebox.showinfo("Info", f"No budgets set for {month}. Please set a budget first.")
        return

    # Check if there are transactions for the given month
    finance_df["Date"] = pd.to_datetime(finance_df["Date"])
    finance_df["Month"] = finance_df["Date"].dt.to_period("M").astype(str)
    month_transactions = finance_df[finance_df["Month"] == month]
    if month_transactions.empty:
        budget_summary = f"--- Budget Summary for {month} ---\n"
        for _, row in month_budgets.iterrows():
            category = row["Category"]
            budget = row["Budget"]
            budget_summary += f"{category}: Budget = ${budget:.2f}, Spent = $0.00, Remaining = ${budget:.2f}\n"
        budget_summary += "\nNo transactions recorded for this month."
        budget_text.delete(1.0, tk.END)
        budget_text.insert(tk.END, budget_summary)
        return

    budget_summary = f"--- Budget Summary for {month} ---\n"

    # Calculate total budget and total expenses
    total_budget = month_budgets["Budget"].sum()
    total_expenses = month_transactions[month_transactions["Type"] == "Expense"]["Amount"].sum()

    # Display budget and expense details
    budget_summary += f"Total Budget: ${total_budget:.2f}\n"
    budget_summary += f"Total Expenses: ${total_expenses:.2f}\n"

    if total_expenses > total_budget:
        exceeded_amount = total_expenses - total_budget
        budget_summary += f"⚠️ WARNING: You have exceeded your total budget for {month} by ${exceeded_amount:.2f}!\n"
    else:
        remaining_budget = total_budget - total_expenses
        budget_summary += f"✅ Good job! You are within your total budget. Remaining budget: ${remaining_budget:.2f}\n"

    # Per-category details
    for _, budget_row in month_budgets.iterrows():
        category = budget_row["Category"]
        budget = budget_row["Budget"]
        spent = month_transactions[(month_transactions["Category"] == category) & (month_transactions["Type"] == "Expense")]["Amount"].sum()
        remaining = budget - spent

        budget_summary += f"{category}: Budget = ${budget:.2f}, Spent = ${spent:.2f}, Remaining = ${remaining:.2f}\n"

        if spent > budget:
            budget_summary += f"⚠️ ALERT: You have exceeded your budget for {category} by ${spent - budget:.2f}!\n"
        elif spent >= 0.9 * budget:
            budget_summary += f"⚠️ ALERT: You have spent 90% of your budget for {category}!\n"

    budget_text.delete(1.0, tk.END)
    budget_text.insert(tk.END, budget_summary)

def view_summary():
    """View financial summary for the logged-in user."""
    global current_username
    file_path = os.path.join(DATA_FOLDER, f"{current_username}_finance.csv")
    df = pd.read_csv(file_path)

    if df.empty:
        summary_text.delete(1.0, tk.END)
        summary_text.insert(tk.END, "No transactions available.")
        return

    choice = summary_choice.get()

    if choice == "1":
        # Filter by month
        month = summary_month_entry.get().strip()
        df["Date"] = pd.to_datetime(df["Date"])
        df["Month"] = df["Date"].dt.to_period("M").astype(str)
        month_df = df[df["Month"] == month]

        if month_df.empty:
            summary_text.delete(1.0, tk.END)
            summary_text.insert(tk.END, f"No transactions found for {month}.")
            return

        # Calculate and display the summary for the month
        summary = f"--- Financial Summary for {month} ---\n"
        total_income = month_df[month_df["Type"] == "Income"]["Amount"].sum()
        total_expense = month_df[month_df["Type"] == "Expense"]["Amount"].sum()
        net_balance = total_income - total_expense

        summary += f"Total Income: ${total_income:.2f}\n"
        summary += f"Total Expense: ${total_expense:.2f}\n"
        summary += f"Net Balance: ${net_balance:.2f}\n"

    elif choice == "2":
        # Calculate and display the summary for the whole period
        summary = "--- Financial Summary for the Whole Period ---\n"
        total_income = df[df["Type"] == "Income"]["Amount"].sum()
        total_expense = df[df["Type"] == "Expense"]["Amount"].sum()
        net_balance = total_income - total_expense

        summary += f"Total Income: ${total_income:.2f}\n"
        summary += f"Total Expense: ${total_expense:.2f}\n"
        summary += f"Net Balance: ${net_balance:.2f}\n"

    else:
        summary_text.delete(1.0, tk.END)
        summary_text.insert(tk.END, "Invalid choice. Please try again.")
        return

    summary_text.delete(1.0, tk.END)
    summary_text.insert(tk.END, summary)

def visualize_expense_breakdown():
    """Visualize expense breakdown by category."""
    global current_username
    finance_file_path = os.path.join(DATA_FOLDER, f"{current_username}_finance.csv")
    finance_df = pd.read_csv(finance_file_path)
    expense_df = finance_df[finance_df["Type"] == "Expense"]
    category_totals = expense_df.groupby("Category")["Amount"].sum()

    if category_totals.empty:
        messagebox.showinfo("Info", "No expense data available to visualize.")
        return

    plt.figure(figsize=(8, 6))
    category_totals.plot.pie(autopct='%1.1f%%', startangle=90)
    plt.title("Expense Breakdown by Category")
    plt.ylabel("")  # Remove the default y-axis label
    plt.show()

def visualize_income_vs_expense():
    """Visualize income vs expense over time based on provided data."""
    global current_username
    finance_file_path = os.path.join(DATA_FOLDER, f"{current_username}_finance.csv")
    finance_df = pd.read_csv(finance_file_path)

    # Ensure the Date column is treated as a string and extract the month (YYYY-MM)
    finance_df["Date"] = finance_df["Date"].astype(str)
    finance_df["Month"] = finance_df["Date"].str[:7]  # Extract YYYY-MM

    # Group by Month and Type (Income/Expense) and sum the amounts
    grouped = finance_df.groupby(["Month", "Type"])["Amount"].sum().unstack(fill_value=0)

    if grouped.empty:
        messagebox.showinfo("Info", "No transaction data available to visualize.")
        return

    # Plot the Income vs Expense over time
    grouped.plot(kind="line", marker="o", figsize=(10, 6))
    plt.title("Income vs Expense Over Time")
    plt.xlabel("Month")
    plt.ylabel("Amount")
    plt.legend(["Income", "Expense"])
    plt.grid()
    plt.show()

def visualize_budget_vs_spending():
    """Visualize budget vs spending for each category."""
    global current_username
    budget_file_path = os.path.join(DATA_FOLDER, f"{current_username}_budget.csv")
    finance_file_path = os.path.join(DATA_FOLDER, f"{current_username}_finance.csv")
    budget_df = pd.read_csv(budget_file_path)
    finance_df = pd.read_csv(finance_file_path)

    finance_df["Date"] = pd.to_datetime(finance_df["Date"])
    finance_df["Month"] = finance_df["Date"].dt.to_period("M").astype(str)

    month = budget_vs_spending_month_entry.get().strip()
    month_budget = budget_df[budget_df["Month"] == month]
    month_expenses = finance_df[(finance_df["Month"] == month) & (finance_df["Type"] == "Expense")]

    if month_budget.empty:
        messagebox.showinfo("Info", f"No budget data for {month}.")
        return

    if month_expenses.empty:
        messagebox.showinfo("Info", f"No transaction data for {month}.")
        return

    budget_vs_spent = month_budget.set_index("Category").join(
        month_expenses.groupby("Category")["Amount"].sum(), how="left"
    ).fillna(0)
    budget_vs_spent.rename(columns={"Amount": "Spent"}, inplace=True)

    budget_vs_spent.plot(kind="bar", figsize=(10, 6))
    plt.title(f"Budget vs Spending for {month}")
    plt.xlabel("Category")
    plt.ylabel("Amount")
    plt.legend(["Budget", "Spent"])
    plt.grid(axis="y")
    plt.show()


def visualize_net_balance_over_time():
    """Visualize net balance over time."""
    global current_username
    finance_file_path = os.path.join(DATA_FOLDER, f"{current_username}_finance.csv")
    finance_df = pd.read_csv(finance_file_path)
    finance_df["Date"] = pd.to_datetime(finance_df["Date"])
    finance_df["Net_Balance"] = finance_df.apply(lambda x: x["Amount"] if x["Type"] == "Income" else -x["Amount"],
                                                 axis=1)
    grouped = finance_df.groupby(finance_df["Date"].dt.to_period("M"))["Net_Balance"].sum().cumsum()

    if grouped.empty:
        messagebox.showinfo("Info", "No transaction data available to visualize.")
        return

    grouped.plot(kind="line", marker="o", figsize=(10, 6))
    plt.title("Net Balance Over Time")
    plt.xlabel("Month")
    plt.ylabel("Net Balance")
    plt.grid()
    plt.show()


def visualize_top_expense_categories():
    """Visualize top expense categories."""
    global current_username
    finance_file_path = os.path.join(DATA_FOLDER, f"{current_username}_finance.csv")
    finance_df = pd.read_csv(finance_file_path)
    expense_df = finance_df[finance_df["Type"] == "Expense"]
    category_totals = expense_df.groupby("Category")["Amount"].sum().sort_values(ascending=False).head(5)

    if category_totals.empty:
        messagebox.showinfo("Info", "No expense data available to visualize.")
        return

    category_totals.plot(kind="bar", figsize=(10, 6))
    plt.title("Top 5 Expense Categories")
    plt.xlabel("Category")
    plt.ylabel("Amount Spent")
    plt.grid(axis="y")
    plt.show()


def show_transaction_tab():
    """Show the transaction tab for the logged-in user."""
    global current_username
    tab_control.select(transaction_tab)
    trans_username_label.config(text=f"Logged in as: {current_username}")


def show_salary_tab():
    """Show the salary tab for the logged-in user."""
    global current_username
    tab_control.select(salary_tab)
    salary_username_label.config(text=f"Logged in as: {current_username}")


def show_budget_tab():
    """Show the budget tab for the logged-in user."""
    global current_username
    tab_control.select(budget_tab)
    budget_username_label.config(text=f"Logged in as: {current_username}")


def show_view_budget_tab():
    """Show the view budget tab for the logged-in user."""
    global current_username
    tab_control.select(view_budget_tab)
    view_budget_username_label.config(text=f"Logged in as: {current_username}")


def show_summary_tab():
    """Show the summary tab for the logged-in user."""
    global current_username
    tab_control.select(summary_tab)
    summary_username_label.config(text=f"Logged in as: {current_username}")


def show_visualize_tab():
    """Show the visualize tab for the logged-in user."""
    global current_username
    tab_control.select(visualize_tab)
    visualize_username_label.config(text=f"Logged in as: {current_username}")


# Tkinter setup
root = tk.Tk()
root.title("Financial Budgeting Tool")
root.geometry("400x700")

# Create a tab control
tab_control = ttk.Notebook(root)

# Create registration tab
register_tab = ttk.Frame(tab_control)
tab_control.add(register_tab, text="Register")

# Create login tab
login_tab = ttk.Frame(tab_control)
tab_control.add(login_tab, text="Login")

# Create transaction tab
transaction_tab = ttk.Frame(tab_control)
tab_control.add(transaction_tab, text="Add Transaction")

# Create salary tab
salary_tab = ttk.Frame(tab_control)
tab_control.add(salary_tab, text="Record Salary")

# Create budget tab
budget_tab = ttk.Frame(tab_control)
tab_control.add(budget_tab, text="Set Budget")

# Create view budget tab
view_budget_tab = ttk.Frame(tab_control)
tab_control.add(view_budget_tab, text="View Budget")

# Create summary tab
summary_tab = ttk.Frame(tab_control)
tab_control.add(summary_tab, text="View Summary")

# Create visualize tab
visualize_tab = ttk.Frame(tab_control)
tab_control.add(visualize_tab, text="Visualize Expenses")

tab_control.pack(expand=1, fill="both")

# Registration widgets
reg_username_label = tk.Label(register_tab, text="Username:")
reg_username_label.pack(pady=5)
reg_username_entry = tk.Entry(register_tab)
reg_username_entry.pack(pady=5)

reg_password_label = tk.Label(register_tab, text="Password:")
reg_password_label.pack(pady=5)
reg_password_entry = tk.Entry(register_tab, show="*")
reg_password_entry.pack(pady=5)

register_button = tk.Button(register_tab, text="Register", command=register_user)
register_button.pack(pady=20)

# Login widgets
login_username_label = tk.Label(login_tab, text="Username:")
login_username_label.pack(pady=5)
login_username_entry = tk.Entry(login_tab)
login_username_entry.pack(pady=5)

login_password_label = tk.Label(login_tab, text="Password:")
login_password_label.pack(pady=5)
login_password_entry = tk.Entry(login_tab, show="*")
login_password_entry.pack(pady=5)

login_button = tk.Button(login_tab, text="Login", command=login_user)
login_button.pack(pady=20)

# Transaction widgets
trans_username_label = tk.Label(transaction_tab, text="Logged in as: ")
trans_username_label.pack(pady=5)

trans_date_label = tk.Label(transaction_tab, text="Date (YYYY-MM-DD):")
trans_date_label.pack(pady=5)
trans_date_entry = tk.Entry(transaction_tab)
trans_date_entry.pack(pady=5)

trans_category_label = tk.Label(transaction_tab, text="Category:")
trans_category_label.pack(pady=5)
trans_category_combobox = ttk.Combobox(transaction_tab,
                                       values=["Food", "Rent", "Transport", "Entertainment", "Utilities", "Shopping",
                                               "Investment", "Salary", "Other"])
trans_category_combobox.pack(pady=5)

trans_type_label = tk.Label(transaction_tab, text="Type:")
trans_type_label.pack(pady=5)
trans_type_combobox = ttk.Combobox(transaction_tab, values=["Income", "Expense"])
trans_type_combobox.pack(pady=5)

trans_amount_label = tk.Label(transaction_tab, text="Amount:")
trans_amount_label.pack(pady=5)
trans_amount_entry = tk.Entry(transaction_tab)
trans_amount_entry.pack(pady=5)

trans_description_label = tk.Label(transaction_tab, text="Description:")
trans_description_label.pack(pady=5)
trans_description_entry = tk.Entry(transaction_tab)
trans_description_entry.pack(pady=5)

add_transaction_button = tk.Button(transaction_tab, text="Add Transaction", command=add_transaction)
add_transaction_button.pack(pady=20)

# Salary widgets
salary_username_label = tk.Label(salary_tab, text="Logged in as: ")
salary_username_label.pack(pady=5)

salary_label = tk.Label(salary_tab, text="Monthly Salary:")
salary_label.pack(pady=5)
salary_entry = tk.Entry(salary_tab)
salary_entry.pack(pady=5)

record_salary_button = tk.Button(salary_tab, text="Record Salary", command=auto_record_salary)
record_salary_button.pack(pady=20)

# Budget widgets
budget_username_label = tk.Label(budget_tab, text="Logged in as: ")
budget_username_label.pack(pady=5)

budget_month_label = tk.Label(budget_tab, text="Month (YYYY-MM):")
budget_month_label.pack(pady=5)
budget_month_entry = tk.Entry(budget_tab)
budget_month_entry.pack(pady=5)

budget_category_label = tk.Label(budget_tab, text="Category:")
budget_category_label.pack(pady=5)
budget_category_combobox = ttk.Combobox(budget_tab,
                                        values=["Food", "Rent", "Transport", "Entertainment", "Utilities", "Shopping",
                                                "Investment", "Other"])
budget_category_combobox.pack(pady=5)

budget_amount_label = tk.Label(budget_tab, text="Budget Amount:")
budget_amount_label.pack(pady=5)
budget_amount_entry = tk.Entry(budget_tab)
budget_amount_entry.pack(pady=5)

set_budget_button = tk.Button(budget_tab, text="Set Budget", command=set_budget)
set_budget_button.pack(pady=20)

# View Budget widgets
view_budget_username_label = tk.Label(view_budget_tab, text="Logged in as: ")
view_budget_username_label.pack(pady=5)

budget_view_month_label = tk.Label(view_budget_tab, text="Month (YYYY-MM):")
budget_view_month_label.pack(pady=5)
budget_view_month_entry = tk.Entry(view_budget_tab)
budget_view_month_entry.pack(pady=5)

view_budget_button = tk.Button(view_budget_tab, text="View Budget", command=view_budget)
view_budget_button.pack(pady=20)

budget_text = tk.Text(view_budget_tab, height=15, width=50)
budget_text.pack(pady=5)

# Summary widgets
summary_username_label = tk.Label(summary_tab, text="Logged in as: ")
summary_username_label.pack(pady=5)

summary_choice = tk.StringVar(value="1")
summary_month_radio = tk.Radiobutton(summary_tab, text="Specific Month", variable=summary_choice, value="1")
summary_month_radio.pack(pady=5)
summary_whole_radio = tk.Radiobutton(summary_tab, text="Whole Period", variable=summary_choice, value="2")
summary_whole_radio.pack(pady=5)
summary_month_label = tk.Label(summary_tab, text="Month (YYYY-MM):")
summary_month_label.pack(pady=5)
summary_month_entry = tk.Entry(summary_tab)
summary_month_entry.pack(pady=5)

view_summary_button = tk.Button(summary_tab, text="View Summary", command=view_summary)
view_summary_button.pack(pady=20)

summary_text = tk.Text(summary_tab, height=15, width=50)
summary_text.pack(pady=5)

# Visualization widgets
visualize_username_label = tk.Label(visualize_tab, text="Logged in as: ")
visualize_username_label.pack(pady=5)

visualize_expense_button = tk.Button(visualize_tab, text="Expense Breakdown by Category", command=visualize_expense_breakdown)
visualize_expense_button.pack(pady=5)

visualize_income_expense_button = tk.Button(visualize_tab, text="Income vs Expense Over Time", command=visualize_income_vs_expense)
visualize_income_expense_button.pack(pady=5)

visualize_budget_spending_label = tk.Label(visualize_tab, text="Month (YYYY-MM):")
visualize_budget_spending_label.pack(pady=5)
budget_vs_spending_month_entry = tk.Entry(visualize_tab)
budget_vs_spending_month_entry.pack(pady=5)

visualize_budget_spending_button = tk.Button(visualize_tab, text="Budget vs Spending", command=visualize_budget_vs_spending)
visualize_budget_spending_button.pack(pady=5)

visualize_net_balance_button = tk.Button(visualize_tab, text="Net Balance Over Time", command=visualize_net_balance_over_time)
visualize_net_balance_button.pack(pady=5)

visualize_top_expense_button = tk.Button(visualize_tab, text="Top Expense Categories", command=visualize_top_expense_categories)
visualize_top_expense_button.pack(pady=5)

root.mainloop()