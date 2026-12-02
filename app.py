import streamlit as st
import sqlite3
from datetime import datetime
from pathlib import Path
import pandas as pd

# ============================================================
# 1. CAU HINH UNG DUNG
# ============================================================
st.set_page_config(
    page_title="Măm Măm Snack House",
    page_icon="🍟",
    layout="wide"
)

SHOP_NAME = "MĂM MĂM SNACK HOUSE"
SHOP_SLOGAN = "Ăn vặt vui vẻ - Giá cả dễ thương"
DB_PATH = Path(__file__).with_name("snack_shop.db")

# Thay doi ten mon, gia va link anh tai day.
# Neu link anh khong tai duoc, ung dung van chay binh thuong.
MENU = [
    {
        "id": 1,
        "name": "Khoai tây chiên",
        "category": "Món chiên",
        "price": 25000,
        "emoji": "🍟",
        "image": "https://images.unsplash.com/photo-1573080496219-bb080dd4f877?w=700"
    },
    {
        "id": 2,
        "name": "Gà viên chiên",
        "category": "Món chiên",
        "price": 30000,
        "emoji": "🍗",
        "image": "https://images.unsplash.com/photo-1562967914-608f82629710?w=700"
    },
    {
        "id": 3,
        "name": "Xúc xích chiên",
        "category": "Món chiên",
        "price": 20000,
        "emoji": "🌭",
        "image": "https://images.unsplash.com/photo-1612392062126-2f1f3f7f8b3b?w=700"
    },
    {
        "id": 4,
        "name": "Cá viên chiên",
        "category": "Món chiên",
        "price": 25000,
        "emoji": "🍡",
        "image": "https://images.unsplash.com/photo-1601050690597-df0568f70950?w=700"
    },
    {
        "id": 5,
        "name": "Tokbokki",
        "category": "Món Hàn",
        "price": 35000,
        "emoji": "🍢",
        "image": "https://images.unsplash.com/photo-1635363638580-c2809d049eee?w=700"
    },
    {
        "id": 6,
        "name": "Mì trộn",
        "category": "Món no",
        "price": 30000,
        "emoji": "🍜",
        "image": "https://images.unsplash.com/photo-1569718212165-3a8278d5f624?w=700"
    },
    {
        "id": 7,
        "name": "Bánh tráng trộn",
        "category": "Ăn vặt",
        "price": 20000,
        "emoji": "🥗",
        "image": "https://images.unsplash.com/photo-1604908176997-125f25cc6f3d?w=700"
    },
    {
        "id": 8,
        "name": "Phô mai que",
        "category": "Món chiên",
        "price": 25000,
        "emoji": "🧀",
        "image": "https://images.unsplash.com/photo-1639744091985-4b7b4b7b7b7b?w=700"
    },
    {
        "id": 9,
        "name": "Trà đào",
        "category": "Đồ uống",
        "price": 25000,
        "emoji": "🍑",
        "image": "https://images.unsplash.com/photo-1556679343-c7306c1976bc?w=700"
    },
    {
        "id": 10,
