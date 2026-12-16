
import streamlit as st
import sqlite3
import pandas as pd
import uuid
import re
import io
import base64
import html
import os
from google import genai
from google.genai import types
from pathlib import Path
from datetime import datetime, date
from PIL import Image

# =====================================================
# 1. CONFIGURATION
# =====================================================

st.set_page_config(
    page_title="Ăn Vặt Nhà Mình",
    page_icon="🍟",
    layout="wide",
    initial_sidebar_state="expanded"
)

SHOP_NAME = "ĂN VẶT NHÀ MÌNH"
ADMIN_PASSWORD = "1234567899"
GEMINI_MODEL = "gemini-3.8-flash"  # Model chatbot Gemini

BASE_DIR = Path(__file__).resolve().parent
ASSET_FOLDER = BASE_DIR / "assets"
IMAGE_FOLDER = ASSET_FOLDER / "images"
DB_PATH = BASE_DIR / "snack_shop.db"

IMAGE_FOLDER.mkdir(parents=True, exist_ok=True)
ASSET_FOLDER.mkdir(parents=True, exist_ok=True)

# =====================================================
# 2. DATABASE
# =====================================================

def get_connection():
    return sqlite3.connect(DB_PATH, timeout=20)

def init_database():
    conn = get_connection()
    cur = conn.cursor()

    cur.execute("""
        CREATE TABLE IF NOT EXISTS menu (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT NOT NULL,
            category TEXT DEFAULT 'Khác',
            price INTEGER NOT NULL,
            cost INTEGER DEFAULT 0,
            stock INTEGER DEFAULT 0,
            image TEXT DEFAULT '',
            description TEXT DEFAULT '',
            active INTEGER DEFAULT 1
        )
    """)

    cur.execute("""
        CREATE TABLE IF NOT EXISTS bills (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            customer TEXT DEFAULT 'Khách lẻ',
            total INTEGER NOT NULL,
            created_at TEXT NOT NULL
        )
    """)

    cur.execute("""
        CREATE TABLE IF NOT EXISTS bill_items (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            bill_id INTEGER NOT NULL,
            product_id INTEGER,
            product_name TEXT NOT NULL,
            quantity INTEGER NOT NULL,
            price INTEGER NOT NULL,
            cost INTEGER DEFAULT 0,
            subtotal INTEGER NOT NULL
        )
    """)

    cur.execute("""
        CREATE TABLE IF NOT EXISTS expenses (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT NOT NULL,
            amount INTEGER NOT NULL,
            note TEXT DEFAULT '',
            created_at TEXT NOT NULL
        )
    """)
