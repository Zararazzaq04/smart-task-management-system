#!/usr/bin/env python3
"""
Run once to initialise the database tables.
Usage: python init_db.py
"""
from app import app
from models.database import db

with app.app_context():
    db.create_all()
    print("✅ Database tables created successfully.")
