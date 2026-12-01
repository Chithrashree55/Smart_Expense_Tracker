# 💰 Smart Expense Tracker

A full-featured expense tracking application built with Flask and MySQL. Track your expenses, set budgets, view analytics, and manage recurring payments.

## ✨ Features

### Core Features
- ✅ **User Authentication** — Secure registration and login
- ✅ **Add/Edit/Delete Expenses** — Full CRUD operations
- ✅ **Search & Filter** — Find expenses by description, category, or date
- ✅ **Sorting** — Sort by date or amount
- ✅ **CSV Export** — Export expenses for external analysis

### Advanced Features
- 📊 **Analytics Dashboard** — Visual insights with Chart.js
  - Pie chart by spending category
  - Line chart for monthly trends
  - Category breakdown with totals
- 💵 **Budget Management** — Set monthly spending limits
  - Track current spending vs budget
  - Visual progress indicator
  - Alerts for over-budget
- 🔄 **Recurring Expenses** — Manage recurring payments
  - Weekly, monthly, yearly frequencies
  - Quick add/remove
- 👤 **User Profile** — Account management
  - Change password
  - View account statistics
  - Quick action links

### UI/UX
- 🎨 Modern gradient design with Bootstrap 5
- 📱 Fully responsive layout
- 🔐 Session management
- 💬 Flash messages for user feedback
- 🎯 Intuitive navigation menu

---

## 📋 Prerequisites

- Python 3.7+
- MySQL 5.7+
- pip (Python package manager)
- Virtual Environment (recommended)

---

## 🚀 Installation & Setup

### 1. Clone/Download the Project
```bash
cd smart_expense_tracker
```

### 2. Create Virtual Environment
```bash
python -m venv venv
```

### 3. Activate Virtual Environment
**Windows:**
```bash
venv\Scripts\activate
```
**macOS/Linux:**
```bash
source venv/bin/activate
```

### 4. Install Dependencies
```bash
pip install -r requirements.txt
```

### 5. Set Up Database

**Step A:** Log into MySQL
```bash
mysql -u root -p
```

**Step B:** Create Database
```sql
CREATE DATABASE expense_tracker;
USE expense_tracker;
```

**Step C:** Create Tables
Run the SQL from `database.sql`:
```bash
mysql -u root -p expense_tracker < database.sql
```

Or copy-paste the contents of `database.sql` into your MySQL client.

### 6. Configure Database Credentials
Create a `.env` file in the project root or copy `.env.example`:
```env
MYSQL_HOST=localhost
MYSQL_USER=your_mysql_user
MYSQL_PASSWORD=your_mysql_password
MYSQL_DB=expense_tracker
SECRET_KEY=your_secret_key_here
```

> Important: If your MySQL root account has a password (for example `2006`), set it in `MYSQL_PASSWORD`.

The app loads these values automatically from environment variables.
Password reset links are emailed, so configure SMTP in `.env` for this feature:
```env
MAIL_SERVER=smtp.gmail.com
MAIL_PORT=587
MAIL_USE_TLS=True
MAIL_USERNAME=your_email@example.com
MAIL_PASSWORD=your_email_app_password
MAIL_DEFAULT_SENDER=your_email@example.com
```
Reset links expire after one hour and stop working once the password is changed.

### 7. Run the Application
For development:
```bash
python app.py
```

For production / waitress:
```bash
python run.py
```

The app will run at **http://127.0.0.1:5000/**

---

## 📖 Usage Guide

### Register & Login
1. Click **Register** to create a new account
2. Enter name, email, and password
3. Login with your credentials

### Add Expense
1. Click **+ Add Expense** button
2. Enter amount, category, description, and date
3. Click **Save Expense**

### View Dashboard
- See total expenses
- Search and filter expenses
- Sort by date or amount
- Quick action buttons

### Analytics
1. Click **📊 Analytics** button
2. View:
   - Pie chart (spending by category)
   - Line chart (monthly trends)
   - Category breakdown table

### Budget Management
1. Go to **💵 Budget**
2. Set your monthly limit
3. Track spending vs budget
4. Get alerts if running over

### Recurring Expenses
1. Go to **🔄 Recurring**
2. Add recurring expenses (weekly/monthly/yearly)
3. View estimated monthly impact
4. Edit or delete as needed

### User Profile
1. Click **Menu → 👤 Profile**
2. View account stats
3. Change password
4. Access quick action links

### Export Data
1. Click **📥 Export CSV** button
2. Download expense data for analysis

---

## 🗂️ Project Structure

```
smart_expense_tracker/
├── app.py                      # Main Flask application
├── config.py                   # Database configuration
├── requirements.txt            # Python dependencies
├── database.sql               # Database schema
├── README.md                  # This file
│
├── templates/                 # HTML templates
│   ├── base.html             # Base layout with navbar
│   ├── register.html         # Registration page
│   ├── login.html            # Login page
│   ├── dashboard.html        # Main dashboard
│   ├── add_expense.html      # Add expense form
│   ├── edit_expense.html     # Edit expense form
│   ├── budget.html           # Budget management
│   ├── analytics.html        # Analytics charts
│   ├── profile.html          # User profile
│   └── recurring.html        # Recurring expenses
│
└── venv/                      # Virtual environment
```

---

## 🔐 Security Features

- Password hashing with Werkzeug
- Session management
- User authentication on protected routes
- Input validation
- SQL injection prevention with parameterized queries

---

## 🛠️ Troubleshooting

### Database Connection Error
- Verify MySQL is running
- Check credentials in `config.py`
- Ensure database `expense_tracker` exists

### Table Not Found Error
- Run `database.sql` to create tables
- Check database name matches

### Import Errors
- Ensure all dependencies installed: `pip install -r requirements.txt`
- Check virtual environment is activated

### Port Already in Use
- Change port in app.py: `app.run(debug=False, port=5001)`

---

## 📊 Technology Stack

- **Backend:** Flask (Python web framework)
- **Database:** MySQL
- **Frontend:** HTML5, Bootstrap 5, Jinja2 templates
- **Charts:** Chart.js
- **Security:** Werkzeug security utilities

---

## 🔮 Future Enhancements

- [ ] Email notifications for budget alerts
- [ ] Multi-user household/family budgeting
- [ ] Expense tags for advanced filtering
- [ ] Mobile app
- [ ] PDF report generation
- [ ] Bill reminders
- [ ] Expense forecasting
- [ ] Dark mode
- [ ] Multi-language support
- [ ] Data backup/export to cloud

---

## 📝 License

This project is open source and available for personal use.

---

## 🤝 Support

For issues or feature requests, please create an issue in the project repository.

---

**Happy Tracking! 💰📊**
