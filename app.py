from flask import Flask, render_template, request, redirect, url_for, flash, session, send_file
from flask_mysqldb import MySQL
from werkzeug.security import generate_password_hash, check_password_hash
from itsdangerous import BadSignature, SignatureExpired, URLSafeTimedSerializer
from flask_mail import Message
import MySQLdb.cursors
import csv
import io
import hashlib
import hmac
from functools import wraps
from config import *
from email_service import init_mail, mail, send_budget_alert, send_bill_reminder
import sys

app = Flask(__name__)
app.config['MYSQL_HOST'] = MYSQL_HOST
app.config['MYSQL_USER'] = MYSQL_USER
app.config['MYSQL_PASSWORD'] = MYSQL_PASSWORD
app.config['MYSQL_DB'] = MYSQL_DB
app.secret_key = SECRET_KEY

mysql = MySQL(app)
init_mail(app)  # Initialize email service


# -------- ERROR HANDLER -------
@app.before_request
def log_request():
    pass

@app.errorhandler(Exception)
def handle_error(e):
    import traceback
    with open('error.log', 'a') as f:
        f.write(f"\n\nERROR: {e}\n")
        f.write(traceback.format_exc())
    return "Server Error", 500


def login_required(f):
    @wraps(f)
    def decorated_function(*args, **kwargs):
        if 'user_id' not in session:
            return redirect(url_for('login'))
        return f(*args, **kwargs)
    return decorated_function


# Root route
@app.route('/')
def index():
    if 'user_id' in session:
        return redirect(url_for('dashboard'))
    return redirect(url_for('login'))

# REGISTER
@app.route('/register', methods=['GET', 'POST'])
def register():
    with open('register_debug.log', 'a') as f:
        f.write(f"REGISTER CALLED: method={request.method}\n")
    if request.method == 'POST':
        with open('register_debug.log', 'a') as f:
            f.write("POST processing\n")
            f.write(f"Form data: {dict(request.form)}\n")
        name = request.form.get('name')
        email = request.form.get('email')
        password = request.form.get('password')
        
        with open('register_debug.log', 'a') as f:
            f.write(f"Values: name={name}, email={email}, password={'*' if password else 'NONE'}\n")
        
        if not name or not email or not password:
            with open('register_debug.log', 'a') as f:
                f.write("Missing fields error\n")
            return "Missing fields", 400
        
        try:
            with open('register_debug.log', 'a') as f:
                f.write("Starting registration\n")
            password = generate_password_hash(password)
            cursor = mysql.connection.cursor()
            cursor.execute("INSERT INTO users (name,email,password) VALUES (%s,%s,%s)",
                           (name, email, password))
            mysql.connection.commit()
            cursor.close()
            with open('register_debug.log', 'a') as f:
                f.write("Insert successful\n")
        except Exception as e:
            with open('register_debug.log', 'a') as f:
                f.write(f"DB Error: {e}\n")
                import traceback
                f.write(traceback.format_exc())
            return f"DB Error: {e}", 500
            
        with open('register_debug.log', 'a') as f:
            f.write("About to redirect to login\n")
        return redirect(url_for('login'))
    with open('register_debug.log', 'a') as f:
        f.write("GET - rendering template\n")
    return render_template('register.html')

# ---------------- LOGIN ----------------
@app.route('/login', methods=['GET', 'POST'])
def login():
    if request.method == 'POST':
        email = request.form['email']
        password = request.form['password']

        cursor = mysql.connection.cursor(MySQLdb.cursors.DictCursor)
        cursor.execute("SELECT * FROM users WHERE email=%s", (email,))
        user = cursor.fetchone()

        if user:
            if check_password_hash(user['password'], password):
                session['user_id'] = user['id']
                session['name'] = user['name']
                return redirect(url_for('dashboard'))
            else:
                flash("Wrong Password", "error")
        else:
            flash("User not found", "error")

    return render_template('login.html')

# ---------------- PASSWORD RESET ----------------
def _password_reset_fingerprint(password_hash):
    return hmac.new(
        str(SECRET_KEY).encode('utf-8'),
        password_hash.encode('utf-8'),
        hashlib.sha256
    ).hexdigest()


@app.route('/forgot-password', methods=['GET', 'POST'])
def forgot_password():
    if request.method == 'POST':
        if not MAIL_USERNAME:
            app.logger.warning("Password reset requested but email is not configured.")
            flash("Password reset email is not configured. Please contact the administrator.")
            return redirect(url_for('forgot_password'))

        email = request.form.get('email', '').strip()
        cursor = mysql.connection.cursor(MySQLdb.cursors.DictCursor)
        cursor.execute("SELECT email, password FROM users WHERE email=%s", (email,))
        user = cursor.fetchone()
        cursor.close()

        if user:
            serializer = URLSafeTimedSerializer(SECRET_KEY)
            token = serializer.dumps({
                'email': user['email'],
                'fingerprint': _password_reset_fingerprint(user['password'])
            }, salt='password-reset')
            reset_url = url_for('reset_password', token=token, _external=True)
            message = Message(
                subject='Reset your Smart Expense Tracker password',
                recipients=[user['email']],
                body=(
                    'We received a request to reset your password. '
                    'Use this link within one hour:\n\n'
                    f'{reset_url}\n\n'
                    'If you did not request this, you can ignore this email.'
                )
            )
            try:
                mail.send(message)
            except Exception:
                app.logger.exception("Failed to send password reset email.")

        flash("If an account exists for that email, a password reset link will be sent.")
        return redirect(url_for('forgot_password'))

    return render_template('forgot_password.html')


@app.route('/reset-password/<token>', methods=['GET', 'POST'])
def reset_password(token):
    serializer = URLSafeTimedSerializer(SECRET_KEY)
    try:
        reset_data = serializer.loads(token, salt='password-reset', max_age=3600)
    except SignatureExpired:
        flash("This password reset link has expired. Please request a new one.")
        return redirect(url_for('forgot_password'))
    except BadSignature:
        flash("This password reset link is invalid. Please request a new one.")
        return redirect(url_for('forgot_password'))

    cursor = mysql.connection.cursor(MySQLdb.cursors.DictCursor)
    cursor.execute(
        "SELECT id, password FROM users WHERE email=%s",
        (reset_data.get('email'),)
    )
    user = cursor.fetchone()
    if not user or not hmac.compare_digest(
        reset_data.get('fingerprint', ''),
        _password_reset_fingerprint(user['password'])
    ):
        cursor.close()
        flash("This password reset link is invalid or has already been used.")
        return redirect(url_for('forgot_password'))

    if request.method == 'POST':
        password = request.form.get('password', '')
        confirm_password = request.form.get('confirm_password', '')
        if len(password) < 6:
            flash("Your password must be at least 6 characters.")
        elif password != confirm_password:
            flash("The passwords do not match.")
        else:
            cursor.execute(
                "UPDATE users SET password=%s WHERE id=%s",
                (generate_password_hash(password), user['id'])
            )
            mysql.connection.commit()
            cursor.close()
            flash("Your password has been reset. You can now sign in.")
            return redirect(url_for('login'))

    cursor.close()
    return render_template('reset_password.html')

# ---------------- DASHBOARD ----------------
@app.route('/dashboard')
@login_required
def dashboard():
    # Get filter parameters
    category_filter = request.args.get('category', '')
    search_query = request.args.get('search', '')
    sort_by = request.args.get('sort', 'date_desc')

    cursor = mysql.connection.cursor(MySQLdb.cursors.DictCursor)
    
    # Build query with filters
    query = "SELECT * FROM expenses WHERE user_id=%s"
    params = [session['user_id']]
    
    if category_filter:
        query += " AND category=%s"
        params.append(category_filter)
    
    if search_query:
        query += " AND description LIKE %s"
        params.append(f"%{search_query}%")
    
    # Add sorting
    if sort_by == 'date_asc':
        query += " ORDER BY date ASC"
    elif sort_by == 'amount_desc':
        query += " ORDER BY amount DESC"
    elif sort_by == 'amount_asc':
        query += " ORDER BY amount ASC"
    else:  # date_desc (default)
        query += " ORDER BY date DESC"
    
    cursor.execute(query, params)
    expenses = cursor.fetchall()

    cursor.execute("SELECT SUM(amount) AS total FROM expenses WHERE user_id=%s",
                   (session['user_id'],))
    total = cursor.fetchone()['total'] or 0

    # Get unique categories for filter dropdown
    cursor.execute("SELECT DISTINCT category FROM expenses WHERE user_id=%s ORDER BY category",
                   (session['user_id'],))
    categories = cursor.fetchall()

    return render_template('dashboard.html', expenses=expenses, total=total, 
                         categories=categories, category_filter=category_filter,
                         search_query=search_query, sort_by=sort_by)

# ---------------- ADD EXPENSE ----------------
@app.route('/add', methods=['GET','POST'])
@login_required
def add_expense():
    if request.method == 'POST':
        amount = request.form['amount']
        category = request.form['category']
        description = request.form['description']
        date = request.form['date']

        cursor = mysql.connection.cursor(MySQLdb.cursors.DictCursor)
        cursor.execute("""INSERT INTO expenses
                       (user_id, amount, category, description, date)
                       VALUES (%s,%s,%s,%s,%s)""",
                       (session['user_id'], amount, category, description, date))
        mysql.connection.commit()
        
        # Check budget and send alert if needed
        try:
            cursor.execute("SELECT alert_preferences.* FROM alert_preferences WHERE user_id=%s", 
                          (session['user_id'],))
            prefs = cursor.fetchone()
            
            if prefs and prefs['budget_alert_enabled'] and prefs['email_notifications_enabled']:
                # Get current month spending
                cursor.execute("""SELECT SUM(amount) as total FROM expenses 
                                 WHERE user_id=%s AND MONTH(date)=MONTH(NOW()) AND YEAR(date)=YEAR(NOW())""",
                              (session['user_id'],))
                current_spending = cursor.fetchone()['total'] or 0
                
                # Get budget
                cursor.execute("SELECT monthly_limit FROM budget WHERE user_id=%s", (session['user_id'],))
                budget_row = cursor.fetchone()
                budget_limit = budget_row['monthly_limit'] if budget_row else 0
                
                if budget_limit > 0:
                    percentage = (float(current_spending) / float(budget_limit)) * 100
                    alert_threshold = prefs['budget_alert_percentage']
                    
                    if percentage >= alert_threshold:
                        # Get user email
                        cursor.execute("SELECT email, name FROM users WHERE id=%s", (session['user_id'],))
                        user = cursor.fetchone()
                        send_budget_alert(user['email'], user['name'], float(current_spending), 
                                        float(budget_limit), percentage)
        except Exception as e:
            import traceback
            print(f"Error sending budget alert: {e}")
            traceback.print_exc()
        
        return redirect(url_for('dashboard'))
    return render_template('add_expense.html')

# ---------------- DELETE ----------------
@app.route('/delete/<int:id>')
@login_required
def delete_expense(id):
    cursor = mysql.connection.cursor()
    cursor.execute("DELETE FROM expenses WHERE id=%s AND user_id=%s", (id, session['user_id']))
    mysql.connection.commit()
    return redirect(url_for('dashboard'))

# ---------------- EDIT EXPENSE ----------------
@app.route('/edit/<int:id>', methods=['GET', 'POST'])
def edit_expense(id):
    if 'user_id' not in session:
        return redirect(url_for('login'))
    
    cursor = mysql.connection.cursor(MySQLdb.cursors.DictCursor)
    
    if request.method == 'POST':
        amount = request.form['amount']
        category = request.form['category']
        description = request.form['description']
        date = request.form['date']
        
        cursor.execute("""UPDATE expenses 
                        SET amount=%s, category=%s, description=%s, date=%s 
                        WHERE id=%s AND user_id=%s""",
                       (amount, category, description, date, id, session['user_id']))
        mysql.connection.commit()
        flash("Expense Updated Successfully!", "success")
        return redirect(url_for('dashboard'))
    
    # Fetch expense details
    cursor.execute("SELECT * FROM expenses WHERE id=%s AND user_id=%s", (id, session['user_id']))
    expense = cursor.fetchone()
    
    if not expense:
        flash("Expense not found!", "error")
        return redirect(url_for('dashboard'))
    
    return render_template('edit_expense.html', expense=expense)

# ---------------- CSV EXPORT ----------------
@app.route('/analytics')
@login_required
def analytics():
    if 'user_id' not in session:
        return redirect(url_for('login'))
    
    cursor = mysql.connection.cursor(MySQLdb.cursors.DictCursor)
    
    # Category breakdown
    cursor.execute("""SELECT category, SUM(amount) as total, COUNT(*) as count 
                      FROM expenses WHERE user_id=%s 
                      GROUP BY category ORDER BY total DESC""",
                   (session['user_id'],))
    category_data = cursor.fetchall()
    
    # Monthly breakdown (last 12 months)
    cursor.execute("""SELECT DATE_FORMAT(date, '%%Y-%%m') as month, SUM(amount) as total 
                      FROM expenses WHERE user_id=%s 
                      GROUP BY DATE_FORMAT(date, '%%Y-%%m') 
                      ORDER BY month DESC LIMIT 12""",
                   (session['user_id'],))
    monthly_data = cursor.fetchall()
    
    # Get total
    cursor.execute("SELECT SUM(amount) AS total FROM expenses WHERE user_id=%s",
                   (session['user_id'],))
    total = cursor.fetchone()['total'] or 0
    
    # Format data for charts
    categories = [item['category'] for item in category_data]
    amounts = [float(item['total']) for item in category_data]
    
    months = [item['month'] for item in reversed(monthly_data)]
    monthly_amounts = [float(item['total']) for item in reversed(monthly_data)]
    
    return render_template('analytics.html', 
                         categories=categories, amounts=amounts,
                         months=months, monthly_amounts=monthly_amounts,
                         category_data=category_data, total=total)

# ---------------- CSV EXPORT ----------------
@app.route('/export')
@login_required
def export_csv():
    cursor = mysql.connection.cursor(MySQLdb.cursors.DictCursor)
    cursor.execute("SELECT amount,category,description,date FROM expenses WHERE user_id=%s",
                   (session['user_id'],))
    data = cursor.fetchall()

    output = io.StringIO()
    writer = csv.writer(output)
    writer.writerow(['Amount','Category','Description','Date'])

    for row in data:
        writer.writerow([row['amount'], row['category'], row['description'], row['date']])

    output.seek(0)
    return send_file(io.BytesIO(output.getvalue().encode()),
                     mimetype="text/csv",
                     as_attachment=True,
                     download_name="expenses.csv")

# ---------------- BUDGET MANAGEMENT ----------------
@app.route('/budget', methods=['GET', 'POST'])
def budget():
    if 'user_id' not in session:
        return redirect(url_for('login'))
    
    cursor = mysql.connection.cursor(MySQLdb.cursors.DictCursor)
    
    if request.method == 'POST':
        monthly_limit = request.form['monthly_limit']
        
        # Check if budget exists
        cursor.execute("SELECT * FROM budget WHERE user_id=%s", (session['user_id'],))
        budget_exists = cursor.fetchone()
        
        if budget_exists:
            cursor.execute("UPDATE budget SET monthly_limit=%s WHERE user_id=%s",
                          (monthly_limit, session['user_id']))
        else:
            cursor.execute("INSERT INTO budget (user_id, monthly_limit) VALUES (%s, %s)",
                          (session['user_id'], monthly_limit))
        mysql.connection.commit()
        flash("Budget Updated Successfully!", "success")
        return redirect(url_for('budget'))
    
    # Get current budget
    cursor.execute("SELECT monthly_limit FROM budget WHERE user_id=%s", (session['user_id'],))
    budget_row = cursor.fetchone()
    current_budget = budget_row['monthly_limit'] if budget_row else 0
    
    # Get current month spending
    cursor.execute("""SELECT SUM(amount) as total FROM expenses 
                      WHERE user_id=%s AND MONTH(date)=MONTH(NOW()) AND YEAR(date)=YEAR(NOW())""",
                   (session['user_id'],))
    current_spending = cursor.fetchone()['total'] or 0
    
    remaining = float(current_budget) - float(current_spending) if current_budget else 0
    percentage = (float(current_spending) / float(current_budget) * 100) if current_budget and float(current_budget) > 0 else 0
    
    return render_template('budget.html', current_budget=current_budget, 
                         current_spending=current_spending, remaining=remaining,
                         percentage=min(percentage, 100))

# ---------------- USER PROFILE ----------------
@app.route('/profile', methods=['GET', 'POST'])
def profile():
    if 'user_id' not in session:
        return redirect(url_for('login'))
    
    cursor = mysql.connection.cursor(MySQLdb.cursors.DictCursor)
    
    if request.method == 'POST':
        old_password = request.form.get('old_password')
        new_password = request.form.get('new_password')
        confirm_password = request.form.get('confirm_password')
        
        if new_password:
            if new_password != confirm_password:
                flash("Passwords do not match!", "error")
                return redirect(url_for('profile'))
            
            cursor.execute("SELECT password FROM users WHERE id=%s", (session['user_id'],))
            user = cursor.fetchone()
            
            if not check_password_hash(user['password'], old_password):
                flash("Old password is incorrect!", "error")
                return redirect(url_for('profile'))
            
            hashed_password = generate_password_hash(new_password)
            cursor.execute("UPDATE users SET password=%s WHERE id=%s",
                          (hashed_password, session['user_id']))
            mysql.connection.commit()
            flash("Password changed successfully!", "success")
            return redirect(url_for('profile'))
    
    # Get user details
    cursor.execute("SELECT id, name, email FROM users WHERE id=%s", (session['user_id'],))
    user = cursor.fetchone()
    
    # Get user statistics
    cursor.execute("SELECT COUNT(*) as total_expenses, SUM(amount) as total_amount FROM expenses WHERE user_id=%s",
                   (session['user_id'],))
    stats = cursor.fetchone()
    
    return render_template('profile.html', user=user, stats=stats)

# ---------------- RECURRING EXPENSES ----------------
@app.route('/recurring', methods=['GET', 'POST'])
def recurring():
    if 'user_id' not in session:
        return redirect(url_for('login'))
    
    cursor = mysql.connection.cursor(MySQLdb.cursors.DictCursor)
    
    if request.method == 'POST':
        action = request.form.get('action')
        
        if action == 'add':
            amount = request.form['amount']
            category = request.form['category']
            description = request.form['description']
            frequency = request.form['frequency']  # monthly, weekly, yearly
            
            cursor.execute("""INSERT INTO recurring_expenses 
                            (user_id, amount, category, description, frequency) 
                            VALUES (%s, %s, %s, %s, %s)""",
                          (session['user_id'], amount, category, description, frequency))
            mysql.connection.commit()
            flash("Recurring expense added!", "success")
        
        elif action == 'delete':
            recurring_id = request.form['recurring_id']
            cursor.execute("DELETE FROM recurring_expenses WHERE id=%s AND user_id=%s",
                          (recurring_id, session['user_id']))
            mysql.connection.commit()
            flash("Recurring expense deleted!", "success")
        
        return redirect(url_for('recurring'))
    
    # Get user's recurring expenses
    cursor.execute("""SELECT * FROM recurring_expenses WHERE user_id=%s ORDER BY frequency""",
                   (session['user_id'],))
    recurring_expenses = cursor.fetchall()
    
    return render_template('recurring.html', recurring_expenses=recurring_expenses)

# =============== NEW FEATURES ===============

# -------- 1. MONTHLY REPORTS --------
@app.route('/reports')
def reports():
    if 'user_id' not in session:
        return redirect(url_for('login'))
    
    cursor = mysql.connection.cursor(MySQLdb.cursors.DictCursor)
    
    # Get last 6 months of data
    cursor.execute("""SELECT DATE_FORMAT(date, '%%Y-%%m') as month, 
                             SUM(amount) as total, COUNT(*) as count
                      FROM expenses WHERE user_id=%s 
                      GROUP BY DATE_FORMAT(date, '%%Y-%%m')
                      ORDER BY month DESC LIMIT 6""",
                   (session['user_id'],))
    monthly_data = cursor.fetchall()
    
    # Get current month breakdown by category
    cursor.execute("""SELECT category, SUM(amount) as total, COUNT(*) as count
                      FROM expenses WHERE user_id=%s 
                      AND MONTH(date)=MONTH(NOW()) AND YEAR(date)=YEAR(NOW())
                      GROUP BY category ORDER BY total DESC""",
                   (session['user_id'],))
    category_breakdown = cursor.fetchall()
    
    # Get monthly total
    cursor.execute("""SELECT SUM(amount) as total FROM expenses 
                      WHERE user_id=%s AND MONTH(date)=MONTH(NOW()) AND YEAR(date)=YEAR(NOW())""",
                   (session['user_id'],))
    current_month_total = cursor.fetchone()['total'] or 0
    
    return render_template('reports.html', monthly_data=monthly_data, 
                         category_breakdown=category_breakdown,
                         current_month_total=current_month_total)

# -------- 2. EXPENSE GOALS --------
@app.route('/goals', methods=['GET', 'POST'])
def goals():
    if 'user_id' not in session:
        return redirect(url_for('login'))
    
    cursor = mysql.connection.cursor(MySQLdb.cursors.DictCursor)
    
    if request.method == 'POST':
        action = request.form.get('action')
        
        if action == 'add':
            category = request.form['category']
            target_amount = request.form['target_amount']
            
            cursor.execute("""INSERT INTO expense_goals 
                            (user_id, category, target_amount) 
                            VALUES (%s, %s, %s)""",
                          (session['user_id'], category, target_amount))
            mysql.connection.commit()
            flash("Goal added successfully!", "success")
        
        elif action == 'delete':
            goal_id = request.form['goal_id']
            cursor.execute("DELETE FROM expense_goals WHERE id=%s AND user_id=%s",
                          (goal_id, session['user_id']))
            mysql.connection.commit()
            flash("Goal deleted!", "success")
        
        return redirect(url_for('goals'))
    
    # Get user's goals with current spending
    cursor.execute("""SELECT eg.id, eg.category, eg.target_amount,
                             COALESCE(SUM(e.amount), 0) as current_spent,
                             (eg.target_amount - COALESCE(SUM(e.amount), 0)) as remaining
                      FROM expense_goals eg
                      LEFT JOIN expenses e ON eg.user_id=e.user_id AND eg.category=e.category
                      WHERE eg.user_id=%s
                      GROUP BY eg.id, eg.category, eg.target_amount""",
                   (session['user_id'],))
    goals_data = cursor.fetchall()
    
    return render_template('goals.html', goals=goals_data)

# -------- 3. SPENDING INSIGHTS --------
@app.route('/insights')
def insights():
    if 'user_id' not in session:
        return redirect(url_for('login'))
    
    cursor = mysql.connection.cursor(MySQLdb.cursors.DictCursor)
    
    # Top spending categories
    cursor.execute("""SELECT category, SUM(amount) as total, COUNT(*) as count, 
                             AVG(amount) as average
                      FROM expenses WHERE user_id=%s
                      GROUP BY category ORDER BY total DESC LIMIT 5""",
                   (session['user_id'],))
    top_categories = cursor.fetchall()
    
    # Average spending per category
    cursor.execute("""SELECT category, AVG(amount) as avg_amount FROM expenses 
                      WHERE user_id=%s GROUP BY category ORDER BY avg_amount DESC""",
                   (session['user_id'],))
    category_averages = cursor.fetchall()
    
    # Spending trend
    cursor.execute("""SELECT DATE_FORMAT(date, '%%Y-%%m') as month, 
                             SUM(amount) as total, COUNT(*) as count
                      FROM expenses WHERE user_id=%s 
                      GROUP BY DATE_FORMAT(date, '%%Y-%%m')
                      ORDER BY month DESC LIMIT 6""",
                   (session['user_id'],))
    trend_data = cursor.fetchall()
    
    # Total stats
    cursor.execute("""SELECT COUNT(*) as total_expenses, SUM(amount) as total_spent, 
                             AVG(amount) as avg_expense, MAX(amount) as max_expense
                      FROM expenses WHERE user_id=%s""",
                   (session['user_id'],))
    stats = cursor.fetchone()
    
    return render_template('insights.html', top_categories=top_categories,
                         category_averages=category_averages, trend_data=trend_data, stats=stats)

# -------- 4. BILL REMINDERS --------
@app.route('/reminders', methods=['GET', 'POST'])
def reminders():
    if 'user_id' not in session:
        return redirect(url_for('login'))
    
    cursor = mysql.connection.cursor(MySQLdb.cursors.DictCursor)
    
    if request.method == 'POST':
        action = request.form.get('action')
        
        if action == 'add':
            bill_name = request.form['bill_name']
            amount = request.form['amount']
            due_date = request.form['due_date']
            frequency = request.form['frequency']
            
            cursor.execute("""INSERT INTO bill_reminders 
                            (user_id, bill_name, amount, due_date, frequency) 
                            VALUES (%s, %s, %s, %s, %s)""",
                          (session['user_id'], bill_name, amount, due_date, frequency))
            mysql.connection.commit()
            
            # Send bill reminder email if enabled
            try:
                cursor.execute("SELECT alert_preferences.* FROM alert_preferences WHERE user_id=%s", 
                              (session['user_id'],))
                prefs = cursor.fetchone()
                
                if prefs and prefs['bill_reminder_enabled'] and prefs['email_notifications_enabled']:
                    cursor.execute("SELECT email, name FROM users WHERE id=%s", (session['user_id'],))
                    user = cursor.fetchone()
                    send_bill_reminder(user['email'], user['name'], bill_name, amount, due_date)
            except Exception as e:
                print(f"Error sending bill reminder email: {e}")
            
            flash("Bill reminder added!", "success")
        
        elif action == 'mark_paid':
            reminder_id = request.form['reminder_id']
            cursor.execute("""UPDATE bill_reminders SET last_paid=NOW() 
                            WHERE id=%s AND user_id=%s""",
                          (reminder_id, session['user_id']))
            mysql.connection.commit()
            flash("Bill marked as paid!", "success")
        
        elif action == 'delete':
            reminder_id = request.form['reminder_id']
            cursor.execute("DELETE FROM bill_reminders WHERE id=%s AND user_id=%s",
                          (reminder_id, session['user_id']))
            mysql.connection.commit()
            flash("Reminder deleted!", "success")
        
        return redirect(url_for('reminders'))
    
    # Get user's reminders
    cursor.execute("""SELECT * FROM bill_reminders WHERE user_id=%s 
                      ORDER BY due_date ASC""",
                   (session['user_id'],))
    bill_reminders = cursor.fetchall()
    
    return render_template('reminders.html', reminders=bill_reminders)

# -------- 5. EXPENSE TAGS --------
@app.route('/tags', methods=['GET', 'POST'])
def tags():
    if 'user_id' not in session:
        return redirect(url_for('login'))
    
    cursor = mysql.connection.cursor(MySQLdb.cursors.DictCursor)
    
    if request.method == 'POST':
        action = request.form.get('action')
        
        if action == 'add':
            tag_name = request.form['tag_name']
            cursor.execute("INSERT INTO expense_tags (user_id, tag_name) VALUES (%s, %s)",
                          (session['user_id'], tag_name))
            mysql.connection.commit()
            flash("Tag created!", "success")
        
        elif action == 'delete':
            tag_id = request.form['tag_id']
            cursor.execute("DELETE FROM expense_tags WHERE id=%s AND user_id=%s",
                          (tag_id, session['user_id']))
            mysql.connection.commit()
            flash("Tag deleted!", "success")
        
        return redirect(url_for('tags'))
    
    # Get user's tags
    cursor.execute("""SELECT et.id, et.tag_name, COUNT(e.id) as usage_count
                      FROM expense_tags et
                      LEFT JOIN expenses e ON et.id=e.tag_id
                      WHERE et.user_id=%s
                      GROUP BY et.id, et.tag_name
                      ORDER BY usage_count DESC""",
                   (session['user_id'],))
    user_tags = cursor.fetchall()
    
    return render_template('tags.html', tags=user_tags)

# -------- TAG SEARCH --------
@app.route('/tag/<int:tag_id>')
def view_tag_expenses(tag_id):
    if 'user_id' not in session:
        return redirect(url_for('login'))
    
    cursor = mysql.connection.cursor(MySQLdb.cursors.DictCursor)
    
    # Verify tag belongs to user
    cursor.execute("SELECT tag_name FROM expense_tags WHERE id=%s AND user_id=%s",
                   (tag_id, session['user_id']))
    tag = cursor.fetchone()
    
    if not tag:
        flash("Tag not found!", "error")
        return redirect(url_for('tags'))
    
    # Get expenses with this tag
    cursor.execute("""SELECT * FROM expenses WHERE user_id=%s AND tag_id=%s 
                      ORDER BY date DESC""",
                   (session['user_id'], tag_id))
    expenses = cursor.fetchall()
    
    total = sum(float(e['amount']) for e in expenses) if expenses else 0
    
    return render_template('tag_expenses.html', tag_name=tag['tag_name'], 
                         expenses=expenses, total=total)

# -------- 6. ALERT PREFERENCES --------
@app.route('/alert-preferences', methods=['GET', 'POST'])
def alert_preferences():
    if 'user_id' not in session:
        return redirect(url_for('login'))
    
    cursor = mysql.connection.cursor(MySQLdb.cursors.DictCursor)
    
    if request.method == 'POST':
        budget_alert_enabled = request.form.get('budget_alert_enabled') == 'on'
        budget_alert_percentage = int(request.form.get('budget_alert_percentage', 80))
        bill_reminder_enabled = request.form.get('bill_reminder_enabled') == 'on'
        email_notifications_enabled = request.form.get('email_notifications_enabled') == 'on'
        
        # Check if preferences exist
        cursor.execute("SELECT * FROM alert_preferences WHERE user_id=%s", (session['user_id'],))
        existing = cursor.fetchone()
        
        if existing:
            cursor.execute("""UPDATE alert_preferences 
                            SET budget_alert_enabled=%s, budget_alert_percentage=%s,
                                bill_reminder_enabled=%s, email_notifications_enabled=%s
                            WHERE user_id=%s""",
                          (budget_alert_enabled, budget_alert_percentage, bill_reminder_enabled,
                           email_notifications_enabled, session['user_id']))
        else:
            cursor.execute("""INSERT INTO alert_preferences 
                            (user_id, budget_alert_enabled, budget_alert_percentage,
                             bill_reminder_enabled, email_notifications_enabled)
                            VALUES (%s, %s, %s, %s, %s)""",
                          (session['user_id'], budget_alert_enabled, budget_alert_percentage,
                           bill_reminder_enabled, email_notifications_enabled))
        
        mysql.connection.commit()
        flash("Alert preferences updated successfully!", "success")
        return redirect(url_for('alert_preferences'))
    
    # Get current preferences
    cursor.execute("SELECT * FROM alert_preferences WHERE user_id=%s", (session['user_id'],))
    preferences = cursor.fetchone()
    
    # Create default preferences if they don't exist
    if not preferences:
        preferences = {
            'budget_alert_enabled': True,
            'budget_alert_percentage': 80,
            'bill_reminder_enabled': True,
            'email_notifications_enabled': True
        }
    
    # Get user email for display
    cursor.execute("SELECT email FROM users WHERE id=%s", (session['user_id'],))
    user = cursor.fetchone()
    
    return render_template('alert_preferences.html', preferences=preferences, user_email=user['email'])

# -------- 7. LOGOUT --------
@app.route('/logout')
def logout():
    session.clear()
    return redirect(url_for('login'))

if __name__ == '__main__':
    app.run(debug=False, use_reloader=False)
