
# Personal Expense Tracker

A web-based Personal Expense Tracker developed using Python Flask and SQLite. This application helps users manage their daily income and expenses through an interactive dashboard.

## Features

- User Registration and Login
- Add Income Transactions
- Add Expense Transactions
- Edit and Delete Transactions
- Dashboard with Income and Expense Summaries
- Transaction History
- Reports and Financial Overview
- SQLite Database Integration

## Technologies Used

- Python
- Flask
- SQLite
- HTML
- CSS
- Bootstrap (if used in the project)
- Waitress
- Nginx
- AWS EC2 (Ubuntu)

## Project Structure

Personal_Expense_Tracker/
- app.py
- database.py
- requirements.txt
- static/
  - css/
- templates/
  - dashboard.html
  - login.html
  - register.html
  - transaction.html
  - edit_transaction.html
  - reports.html

## Installation

1. Clone the repository:

   git clone YOUR_GITHUB_REPOSITORY_URL

2. Navigate to the project:

   cd Personal_Expense_Tracker

3. Create a virtual environment:

   python3 -m venv venv

4. Activate the environment:

   source venv/bin/activate

5. Install dependencies:

   pip install -r requirements.txt

6. Run the application:

   python app.py

## Deployment

The application was deployed on AWS EC2 using Ubuntu, Waitress and Nginx.

## Author

Your Name
