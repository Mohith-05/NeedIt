# 🛍️ EasyBuy — Make It Happen
Full Python/Flask e-commerce with SQLite, Auth, Razorpay, Image Upload & AI Commands.

## ⚡ Quick Start

### 1. Install
```bash
pip install flask flask-login razorpay groq werkzeug
```

### 2. Set your keys in app.py
```python
GROQ_API_KEY        = "your-groq-key"         # console.groq.com (free)
RAZORPAY_KEY_ID     = "your-razorpay-key"     # razorpay.com (optional)
RAZORPAY_KEY_SECRET = "your-razorpay-secret"  # razorpay.com (optional)
```

### 3. Run
```bash
python app.py
# Open: http://localhost:8080
```

### 4. Login
- **Admin:** admin@easybuy.com / admin123
- Or register a new account

---

## ✨ Features

| Feature | Details |
|---|---|
| **SQLite Database** | Products, users, cart, orders, wishlist, reviews — all persistent |
| **User Auth** | Register, login, logout with Flask-Login |
| **Admin Panel** | Add/edit/delete products, view stats, upload images |
| **Product Images** | Upload real images per product (replaces emoji) |
| **Cart** | Persistent per user, qty management |
| **Wishlist** | Save products, login required |
| **Orders** | Full order history with items |
| **Reviews** | Star rating + comment per product |
| **Razorpay** | Real payment integration (demo mode if no key) |
| **AI Chat Commands** | Nova can search, add to cart, navigate, filter — all by chat |
| **Price Filter** | Min/max price filter + sort |
| **Search Autocomplete** | Live suggestions |

---

## 🤖 AI Command Examples
Tell Nova:
- "Show me headphones" → searches & filters
- "Add Sony headphones to cart" → adds product #1
- "Show my cart" → opens cart
- "Filter laptops under ₹50000" → price filter
- "Show my orders" → opens orders
- "Go to wishlist" → navigates there

---

## 📁 Structure
```
easybuy/
├── app.py                  # All backend logic
├── requirements.txt
├── database/
│   └── easybuy.db          # Auto-created SQLite DB
├── templates/
│   ├── index.html          # Main shop page
│   └── auth.html           # Login/Register
└── static/
    ├── css/style.css
    ├── js/app.js
    └── images/products/    # Uploaded product images
```
