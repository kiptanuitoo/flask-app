#!/usr/bin/python3
# passenger_wsgi.py
import sys
import os

# Set production environment
os.environ['FLASK_ENV'] = 'production'

# Add the backend directory to Python path
sys.path.insert(0, os.path.dirname(__file__))

# Import your Flask app from app.py
from app import application

# For debugging
if __name__ == '__main__':
    application.run()
