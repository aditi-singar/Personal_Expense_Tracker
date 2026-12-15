import os 
from dotenv import load_dotenv

load_dotenv()

from flask import Flask, render_template, request, redirect, url_for, session, flash
from database import get_db_connection
from werkzeug.security import generate_password_hash, check_password_hash
from datetime import datetime
import math

app = Flask(__name__)

secret_key = os.environ.get('SECRET_KEY')

if not secret_key:
    raise RuntimeError("SECRET_KEY is not configured!")

app.secret_key = secret_key



# Home page
@app.route('/')
def home():
    if 'user_id' in session:
        return redirect(url_for('dashboard'))
    return redirect(url_for('login'))


# Registration
@app.route('/register', methods=['GET', 'POST'])
def register():

    if request.method == 'POST':

        username = request.form['username'].strip()
        email = request.form['email'].strip().lower()
        password = request.form['password']
        confirm_password = request.form['confirm_password']

        if not username or not email or not password:
            flash("Please fill in all required fields.", "danger")
            return redirect(url_for('register'))

        if password != confirm_password:
            flash("Passwords do not match!", "danger")
            return redirect(url_for('register'))

        if len(password) < 8:
            flash("Password must contain at least 8 characters.", "danger")
            return redirect(url_for('register'))

        password_hash = generate_password_hash(password)

        conn = get_db_connection()

        try:
            conn.execute(
                """INSERT INTO users (username, email, password_hash)
                   VALUES (?, ?, ?)""",
                (username, email, password_hash)
            )

            conn.commit()
            flash("Registration successful! Please log in.", "success")
            return redirect(url_for('login'))

        except Exception:
            flash("This email may already be registered.", "danger")
            return redirect(url_for('register'))

        finally:
            conn.close()

    return render_template('register.html')


# Login
@app.route('/login', methods=['GET', 'POST'])
def login():

    if request.method == 'POST':

        email = request.form['email'].strip().lower()
        password = request.form['password']

        conn = get_db_connection()

        user = conn.execute(
            "SELECT * FROM users WHERE email = ?",
            (email,)
        ).fetchone()

        conn.close()

        if user and check_password_hash(user['password_hash'], password):

            session.clear()
            session['user_id'] = user['id']
            session['username'] = user['username']

            return redirect(url_for('dashboard'))

        flash("Invalid email or password!", "danger")

    return render_template('login.html')


# Dashboard
@app.route('/dashboard')
def dashboard():

    if 'user_id' not in session:
        return redirect(url_for('login'))

    conn = get_db_connection()

    total_income = conn.execute(
        """SELECT COALESCE(SUM(amount), 0)
           FROM transactions
           WHERE user_id = ? AND type = 'Income'""",
        (session['user_id'],)
    ).fetchone()[0]

    total_expenses = conn.execute(
        """SELECT COALESCE(SUM(amount), 0)
           FROM transactions
           WHERE user_id = ? AND type = 'Expense'""",
        (session['user_id'],)
    ).fetchone()[0]

    transactions = conn.execute(
        """SELECT * FROM transactions
           WHERE user_id = ?
           ORDER BY date DESC, id DESC""",
        (session['user_id'],)
    ).fetchall()

    conn.close()

    balance = total_income - total_expenses

    return render_template(
        'dashboard.html',
        username=session['username'],
        total_income=total_income,
        total_expenses=total_expenses,
        balance=balance,
        transactions=transactions
    )

# Reports and Expense Analysis
@app.route('/reports')
def reports():

    if 'user_id' not in session:
        return redirect(url_for('login'))

    conn = get_db_connection()

    # Category-wise expense analysis
    category_expenses = conn.execute(
        """SELECT category, SUM(amount) AS total
           FROM transactions
           WHERE user_id = ? AND type = 'Expense'
           GROUP BY category
           ORDER BY total DESC""",
        (session['user_id'],)
    ).fetchall()

    # Monthly income and expense report
    monthly_reports = conn.execute(
        """SELECT
               strftime('%Y-%m', date) AS month,
               SUM(CASE WHEN type = 'Income' THEN amount ELSE 0 END) AS income,
               SUM(CASE WHEN type = 'Expense' THEN amount ELSE 0 END) AS expenses
           FROM transactions
           WHERE user_id = ?
           GROUP BY strftime('%Y-%m', date)
           ORDER BY month ASC""",
        (session['user_id'],)
    ).fetchall()

    # Overall financial summary
    total_income = conn.execute(
        """SELECT COALESCE(SUM(amount), 0)
           FROM transactions
           WHERE user_id = ? AND type = 'Income'""",
        (session['user_id'],)
    ).fetchone()[0]

    total_expenses = conn.execute(
        """SELECT COALESCE(SUM(amount), 0)
           FROM transactions
           WHERE user_id = ? AND type = 'Expense'""",
        (session['user_id'],)
    ).fetchone()[0]

    conn.close()

    balance = total_income - total_expenses

    return render_template(
        'reports.html',
        username=session['username'],
        category_expenses=category_expenses,
        monthly_reports=monthly_reports,
        total_income=total_income,
        total_expenses=total_expenses,
        balance=balance
    )



# Common function to add income or expense
def save_transaction(transaction_type):

    title = request.form.get('title', '').strip()
    amount_text = request.form.get('amount', '').strip()
    category = request.form.get('category', '').strip()
    transaction_date = request.form.get('date', '').strip()

    if not title or not amount_text or not category or not transaction_date:
        flash("Please fill in all fields.", "danger")
        return False

    try:
        amount = float(amount_text)

        if not math.isfinite(amount) or amount <= 0:
            flash("Please enter a valid amount greater than zero.", "danger")
            return False

        datetime.strptime(transaction_date, '%Y-%m-%d')

    except ValueError:
        flash("Please enter a valid amount and date.", "danger")
        return False

    conn = get_db_connection()

    try:
        conn.execute(
            """INSERT INTO transactions
               (user_id, title, amount, category, type, date)
               VALUES (?, ?, ?, ?, ?, ?)""",
            (
                session['user_id'],
                title,
                amount,
                category,
                transaction_type,
                transaction_date
            )
        )

        conn.commit()
        return True

    finally:
        conn.close()


# Add Income
@app.route('/add-income', methods=['GET', 'POST'])
def add_income():

    if 'user_id' not in session:
        return redirect(url_for('login'))

    if request.method == 'POST':

        if save_transaction('Income'):
            flash("Income added successfully!", "success")
            return redirect(url_for('dashboard'))

    return render_template(
        'transaction.html',
        transaction_type='Income'
    )


# Add Expense
@app.route('/add-expense', methods=['GET', 'POST'])
def add_expense():

    if 'user_id' not in session:
        return redirect(url_for('login'))

    if request.method == 'POST':

        if save_transaction('Expense'):
            flash("Expense added successfully!", "success")
            return redirect(url_for('dashboard'))

    return render_template(
        'transaction.html',
        transaction_type='Expense'
    )

# Edit Transaction
@app.route('/edit-transaction/<int:transaction_id>', methods=['GET', 'POST'])
def edit_transaction(transaction_id):

    if 'user_id' not in session:
        return redirect(url_for('login'))

    conn = get_db_connection()

    # Fetch transaction belonging to logged-in user
    transaction = conn.execute(
        """SELECT * FROM transactions
           WHERE id = ? AND user_id = ?""",
        (transaction_id, session['user_id'])
    ).fetchone()

    if transaction is None:
        conn.close()
        flash("Transaction not found!", "danger")
        return redirect(url_for('dashboard'))

    if request.method == 'POST':

        title = request.form.get('title', '').strip()
        amount_text = request.form.get('amount', '').strip()
        category = request.form.get('category', '').strip()
        transaction_date = request.form.get('date', '').strip()

        try:
            amount = float(amount_text)

            if not title or not category or not transaction_date:
                raise ValueError

            if not math.isfinite(amount) or amount <= 0:
                raise ValueError

            datetime.strptime(transaction_date, '%Y-%m-%d')

        except ValueError:
            conn.close()
            flash("Please enter valid transaction details.", "danger")
            return redirect(
                url_for('edit_transaction', transaction_id=transaction_id)
            )

        conn.execute(
            """UPDATE transactions
               SET title = ?, amount = ?, category = ?, date = ?
               WHERE id = ? AND user_id = ?""",
            (
                title,
                amount,
                category,
                transaction_date,
                transaction_id,
                session['user_id']
            )
        )

        conn.commit()
        conn.close()

        flash("Transaction updated successfully!", "success")
        return redirect(url_for('dashboard'))

    conn.close()

    return render_template(
        'edit_transaction.html',
        transaction=transaction
    )


# Delete Transaction
@app.route('/delete-transaction/<int:transaction_id>', methods=['POST'])
def delete_transaction(transaction_id):

    if 'user_id' not in session:
        return redirect(url_for('login'))

    conn = get_db_connection()

    result = conn.execute(
        """DELETE FROM transactions
           WHERE id = ? AND user_id = ?""",
        (transaction_id, session['user_id'])
    )

    conn.commit()
    conn.close()

    if result.rowcount > 0:
        flash("Transaction deleted successfully!", "success")
    else:
        flash("Transaction not found!", "danger")

    return redirect(url_for('dashboard'))



# Logout
@app.route('/logout')
def logout():

    session.clear()
    flash("You have logged out successfully.", "success")

    return redirect(url_for('login'))


# Run application
if __name__ == '__main__':
    app.run(debug=False)