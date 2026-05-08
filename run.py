#!/usr/bin/env python
"""
Production server for Smart Expense Tracker using Waitress
No warnings, production-ready
"""

from app import app
from waitress import serve
import socket

if __name__ == '__main__':
    # Get local IP address
    hostname = socket.gethostname()
    local_ip = socket.gethostbyname(hostname)
    
    print('💰 Smart Expense Tracker')
    print('=' * 50)
    print('Starting server...')
    print(f'🚀 Running on http://{local_ip}:5000')
    print(f'📱 Mobile Access: http://{local_ip}:5000')
    print('🔗 Local: http://127.0.0.1:5000')
    print('Press CTRL+C to quit')
    print('=' * 50)
    
    # Serve with Waitress on all interfaces (0.0.0.0)
    serve(app, host='0.0.0.0', port=5000)
