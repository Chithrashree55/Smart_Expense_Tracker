#!/usr/bin/env python3
"""
Database initialization script for Smart Expense Tracker
Run this once to create all required tables
"""

import MySQLdb
from config import MYSQL_HOST, MYSQL_USER, MYSQL_PASSWORD, MYSQL_DB

def create_tables():
    try:
        # Connect to MySQL
        connection = MySQLdb.connect(
            host=MYSQL_HOST,
            user=MYSQL_USER,
            passwd=MYSQL_PASSWORD,
            database=MYSQL_DB
        )
        cursor = connection.cursor()
        
        # Create users table
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS users (
                id INT AUTO_INCREMENT PRIMARY KEY,
                name VARCHAR(100) NOT NULL,
                email VARCHAR(100) UNIQUE NOT NULL,
                password VARCHAR(255) NOT NULL,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            )
        """)
        print("✓ Users table created")
        
        # Create expenses table
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS expenses (
                id INT AUTO_INCREMENT PRIMARY KEY,
                user_id INT NOT NULL,
                amount DECIMAL(10, 2) NOT NULL,
                category VARCHAR(50) NOT NULL,
                description VARCHAR(255),
                date DATE NOT NULL,
                tag_id INT,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE CASCADE
            )
        """)
        print("✓ Expenses table created")
        
        # Create budget table
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS budget (
                id INT AUTO_INCREMENT PRIMARY KEY,
                user_id INT UNIQUE NOT NULL,
                monthly_limit DECIMAL(10, 2) NOT NULL DEFAULT 0,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
                FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE CASCADE
            )
        """)
        print("✓ Budget table created")
        
        # Create recurring_expenses table
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS recurring_expenses (
                id INT AUTO_INCREMENT PRIMARY KEY,
                user_id INT NOT NULL,
                amount DECIMAL(10, 2) NOT NULL,
                category VARCHAR(50) NOT NULL,
                description VARCHAR(255),
                frequency VARCHAR(50) NOT NULL,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
                FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE CASCADE
            )
        """)
        print("✓ Recurring expenses table created")
        
        # Create expense_goals table (NEW FEATURE)
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS expense_goals (
                id INT AUTO_INCREMENT PRIMARY KEY,
                user_id INT NOT NULL,
                category VARCHAR(50) NOT NULL,
                target_amount DECIMAL(10, 2) NOT NULL,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE CASCADE
            )
        """)
        print("✓ Expense goals table created")
        
        # Create bill_reminders table (NEW FEATURE)
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS bill_reminders (
                id INT AUTO_INCREMENT PRIMARY KEY,
                user_id INT NOT NULL,
                bill_name VARCHAR(100) NOT NULL,
                amount DECIMAL(10, 2) NOT NULL,
                due_date INT NOT NULL,
                frequency VARCHAR(50),
                last_paid DATETIME,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE CASCADE
            )
        """)
        print("✓ Bill reminders table created")
        
        # Create expense_tags table (NEW FEATURE)
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS expense_tags (
                id INT AUTO_INCREMENT PRIMARY KEY,
                user_id INT NOT NULL,
                tag_name VARCHAR(50) NOT NULL,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE CASCADE,
                UNIQUE KEY unique_tag (user_id, tag_name)
            )
        """)
        print("✓ Expense tags table created")
        
        # Create alert_preferences table (NEW FEATURE)
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS alert_preferences (
                id INT AUTO_INCREMENT PRIMARY KEY,
                user_id INT UNIQUE NOT NULL,
                budget_alert_enabled BOOLEAN DEFAULT 1,
                budget_alert_percentage INT DEFAULT 80,
                bill_reminder_enabled BOOLEAN DEFAULT 1,
                email_notifications_enabled BOOLEAN DEFAULT 1,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
                FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE CASCADE
            )
        """)
        print("✓ Alert preferences table created")
        
        # Create indexes
        try:
            cursor.execute("CREATE INDEX idx_user_expenses ON expenses(user_id)")
        except:
            pass
        try:
            cursor.execute("CREATE INDEX idx_user_budget ON budget(user_id)")
        except:
            pass
        try:
            cursor.execute("CREATE INDEX idx_user_recurring ON recurring_expenses(user_id)")
        except:
            pass
        try:
            cursor.execute("CREATE INDEX idx_expense_date ON expenses(date)")
        except:
            pass
        try:
            cursor.execute("CREATE INDEX idx_expense_category ON expenses(category)")
        except:
            pass
        try:
            cursor.execute("CREATE INDEX idx_user_goals ON expense_goals(user_id)")
        except:
            pass
        try:
            cursor.execute("CREATE INDEX idx_user_reminders ON bill_reminders(user_id)")
        except:
            pass
        try:
            cursor.execute("CREATE INDEX idx_user_tags ON expense_tags(user_id)")
        except:
            pass
        try:
            cursor.execute("CREATE INDEX idx_expense_tag ON expenses(tag_id)")
        except:
            pass
        try:
            cursor.execute("CREATE INDEX idx_user_preferences ON alert_preferences(user_id)")
        except:
            pass
        print("✓ Indexes created")
        
        connection.commit()
        cursor.close()
        connection.close()
        
        print("\n✅ Database setup completed successfully!")
        print("You can now run: python app.py")
        
    except Exception as e:
        print(f"❌ Error: {e}")
        print("\nMake sure:")
        print("1. MySQL is running")
        print("2. Database 'expense_tracker' exists")
        print("3. Credentials in config.py are correct")

if __name__ == "__main__":
    create_tables()
