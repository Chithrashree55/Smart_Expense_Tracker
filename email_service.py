"""
Email Service Module for Smart Expense Tracker
Handles all email notifications for budgets, bills, and alerts
"""

from flask_mail import Mail, Message
from flask import render_template_string
from config import (
    MAIL_SERVER, MAIL_PORT, MAIL_USE_TLS, 
    MAIL_USERNAME, MAIL_PASSWORD, MAIL_DEFAULT_SENDER
)
import logging

# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

mail = Mail()

def init_mail(app):
    """Initialize Mail extension with Flask app"""
    app.config['MAIL_SERVER'] = MAIL_SERVER
    app.config['MAIL_PORT'] = MAIL_PORT
    app.config['MAIL_USE_TLS'] = MAIL_USE_TLS
    app.config['MAIL_USERNAME'] = MAIL_USERNAME
    app.config['MAIL_PASSWORD'] = MAIL_PASSWORD
    app.config['MAIL_DEFAULT_SENDER'] = MAIL_DEFAULT_SENDER
    mail.init_app(app)


def send_budget_alert(user_email, user_name, current_spending, budget_limit, percentage):
    """
    Send email alert when budget is exceeded or at high percentage
    """
    try:
        if not MAIL_USERNAME:
            logger.warning("Email not configured. Skipping budget alert.")
            return False
        
        subject = f"⚠️ Budget Alert: You've spent {percentage:.1f}% of your budget!"
        
        html_body = f"""
        <html>
            <body style="font-family: Arial, sans-serif; background-color: #f5f5f5;">
                <div style="max-width: 600px; margin: 0 auto; background-color: white; padding: 20px; border-radius: 8px; box-shadow: 0 2px 4px rgba(0,0,0,0.1);">
                    <h2 style="color: #333;">Hello {user_name}! 👋</h2>
                    <p style="color: #666; font-size: 16px;">
                        We wanted to let you know about your spending this month:
                    </p>
                    
                    <div style="background-color: #fff3cd; border-left: 4px solid #ffc107; padding: 15px; margin: 20px 0; border-radius: 4px;">
                        <p style="margin: 0; color: #856404;"><strong>Current Spending:</strong> ₹{current_spending:.2f}</p>
                        <p style="margin: 10px 0 0 0; color: #856404;"><strong>Budget Limit:</strong> ₹{budget_limit:.2f}</p>
                        <p style="margin: 10px 0 0 0; color: #856404;"><strong>Spending Percentage:</strong> {percentage:.1f}%</p>
                    </div>
                    
                    {f'<div style="background-color: #f8d7da; border-left: 4px solid #dc3545; padding: 15px; margin: 20px 0; border-radius: 4px;"><p style="margin: 0; color: #721c24;">🚨 <strong>Alert:</strong> You have exceeded your monthly budget! Please review your spending.</p></div>' if percentage >= 100 else f'<div style="background-color: #d1ecf1; border-left: 4px solid #17a2b8; padding: 15px; margin: 20px 0; border-radius: 4px;"><p style="margin: 0; color: #0c5460;">💡 <strong>Tip:</strong> You\'re getting close to your budget limit. Try to limit your spending for the rest of the month.</p></div>' if percentage >= 80 else ''}
                    
                    <p style="color: #666; margin-top: 20px;">
                        <a href="http://127.0.0.1:5000/budget" style="background-color: #007bff; color: white; padding: 10px 20px; text-decoration: none; border-radius: 4px; display: inline-block;">View Budget Details</a>
                    </p>
                    
                    <hr style="border: none; border-top: 1px solid #ddd; margin: 20px 0;">
                    <p style="color: #999; font-size: 12px; text-align: center;">
                        © 2026 Smart Expense Tracker | This is an automated message
                    </p>
                </div>
            </body>
        </html>
        """
        
        msg = Message(
            subject=subject,
            recipients=[user_email],
            html=html_body
        )
        
        mail.send(msg)
        logger.info(f"Budget alert email sent to {user_email}")
        return True
        
    except Exception as e:
        logger.error(f"Failed to send budget alert email: {str(e)}")
        return False


def send_bill_reminder(user_email, user_name, bill_name, amount, due_date):
    """
    Send email reminder for upcoming bill payment
    """
    try:
        if not MAIL_USERNAME:
            logger.warning("Email not configured. Skipping bill reminder.")
            return False
        
        subject = f"📅 Bill Reminder: {bill_name} due on {due_date}"
        
        html_body = f"""
        <html>
            <body style="font-family: Arial, sans-serif; background-color: #f5f5f5;">
                <div style="max-width: 600px; margin: 0 auto; background-color: white; padding: 20px; border-radius: 8px; box-shadow: 0 2px 4px rgba(0,0,0,0.1);">
                    <h2 style="color: #333;">Hi {user_name}! 📧</h2>
                    <p style="color: #666; font-size: 16px;">
                        You have an upcoming bill payment:
                    </p>
                    
                    <div style="background-color: #e7f3ff; border-left: 4px solid #2196F3; padding: 15px; margin: 20px 0; border-radius: 4px;">
                        <p style="margin: 0; color: #0c3d6a;"><strong>Bill Name:</strong> {bill_name}</p>
                        <p style="margin: 10px 0 0 0; color: #0c3d6a;"><strong>Amount:</strong> ₹{amount:.2f}</p>
                        <p style="margin: 10px 0 0 0; color: #0c3d6a;"><strong>Due Date:</strong> {due_date}</p>
                    </div>
                    
                    <p style="color: #666; margin-top: 20px;">
                        <a href="http://127.0.0.1:5000/reminders" style="background-color: #28a745; color: white; padding: 10px 20px; text-decoration: none; border-radius: 4px; display: inline-block;">Mark as Paid</a>
                    </p>
                    
                    <hr style="border: none; border-top: 1px solid #ddd; margin: 20px 0;">
                    <p style="color: #999; font-size: 12px; text-align: center;">
                        © 2026 Smart Expense Tracker | This is an automated message
                    </p>
                </div>
            </body>
        </html>
        """
        
        msg = Message(
            subject=subject,
            recipients=[user_email],
            html=html_body
        )
        
        mail.send(msg)
        logger.info(f"Bill reminder email sent to {user_email}")
        return True
        
    except Exception as e:
        logger.error(f"Failed to send bill reminder email: {str(e)}")
        return False


def send_alert_preferences_confirmation(user_email, user_name):
    """
    Send confirmation email when alert preferences are updated
    """
    try:
        if not MAIL_USERNAME:
            logger.warning("Email not configured. Skipping preference confirmation.")
            return False
        
        subject = "✅ Alert Preferences Updated"
        
        html_body = f"""
        <html>
            <body style="font-family: Arial, sans-serif; background-color: #f5f5f5;">
                <div style="max-width: 600px; margin: 0 auto; background-color: white; padding: 20px; border-radius: 8px; box-shadow: 0 2px 4px rgba(0,0,0,0.1);">
                    <h2 style="color: #333;">Settings Updated! ✅</h2>
                    <p style="color: #666; font-size: 16px;">
                        Hi {user_name},
                    </p>
                    <p style="color: #666;">
                        Your alert preferences have been successfully updated. You will now receive notifications according to your new settings.
                    </p>
                    
                    <div style="background-color: #d4edda; border-left: 4px solid #28a745; padding: 15px; margin: 20px 0; border-radius: 4px;">
                        <p style="margin: 0; color: #155724;">Your preferences are active and we'll keep you informed!</p>
                    </div>
                    
                    <hr style="border: none; border-top: 1px solid #ddd; margin: 20px 0;">
                    <p style="color: #999; font-size: 12px; text-align: center;">
                        © 2026 Smart Expense Tracker | This is an automated message
                    </p>
                </div>
            </body>
        </html>
        """
        
        msg = Message(
            subject=subject,
            recipients=[user_email],
            html=html_body
        )
        
        mail.send(msg)
        logger.info(f"Preference confirmation email sent to {user_email}")
        return True
        
    except Exception as e:
        logger.error(f"Failed to send preference confirmation email: {str(e)}")
        return False
