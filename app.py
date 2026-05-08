"""
NeedIt - Full E-commerce App
Features: SQLite DB, Flask-Login, Razorpay, Real Images, Command AI
pip install flask flask-login razorpay groq werkzeug
python app.py
"""
from dotenv import load_dotenv
load_dotenv()
from flask import Flask, render_template, request, jsonify, session
from flask_login import LoginManager, UserMixin, login_user, logout_user, current_user
from werkzeug.security import generate_password_hash, check_password_hash
from groq import Groq
import sqlite3, os, json, re, razorpay
from datetime import datetime

app = Flask(__name__)
app.secret_key = "needit-secret-2024"

# ── Config ─────────────────────────────────────────────────────────────
GROQ_API_KEY = os.environ.get("GROQ_API_KEY", "")  
RAZORPAY_KEY_ID     = os.environ.get("RAZORPAY_KEY_ID", "")
RAZORPAY_KEY_SECRET = os.environ.get("RAZORPAY_KEY_SECRET", "")  
UPLOAD_FOLDER       = "static/images"
ALLOWED_EXTENSIONS  = {"png","jpg","jpeg","webp"}

app.config["UPLOAD_FOLDER"]      = UPLOAD_FOLDER
app.config["MAX_CONTENT_LENGTH"] = 5 * 1024 * 1024

groq_client = Groq(api_key=GROQ_API_KEY)

try:
    rzp_client = razorpay.Client(auth=(RAZORPAY_KEY_ID, RAZORPAY_KEY_SECRET))
except:
    rzp_client = None

# ── Flask-Login ────────────────────────────────────────────────────────
login_manager = LoginManager()
login_manager.init_app(app)

class User(UserMixin):
    def __init__(self, id, name, email, role="user"):
        self.id    = id
        self.name  = name
        self.email = email
        self.role  = role

@login_manager.user_loader
def load_user(user_id):
    db  = get_db()
    row = db.execute("SELECT * FROM users WHERE id=?", (user_id,)).fetchone()
    db.close()
    if row:
        return User(row["id"], row["name"], row["email"], row["role"])
    return None

# ── Database ───────────────────────────────────────────────────────────
DB_PATH = "instance/needit.db"

def get_db():
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    return conn

def init_db():
    os.makedirs("instance", exist_ok=True)
    os.makedirs(UPLOAD_FOLDER, exist_ok=True)
    db = get_db()
    db.executescript("""
    CREATE TABLE IF NOT EXISTS users (
        id       INTEGER PRIMARY KEY AUTOINCREMENT,
        name     TEXT NOT NULL,
        email    TEXT UNIQUE NOT NULL,
        password TEXT NOT NULL,
        role     TEXT DEFAULT 'user',
        created  TEXT DEFAULT (datetime('now'))
    );
    CREATE TABLE IF NOT EXISTS products (
        id          INTEGER PRIMARY KEY AUTOINCREMENT,
        name        TEXT NOT NULL,
        brand       TEXT,
        category    TEXT,
        price       REAL NOT NULL,
        old_price   REAL,
        stock       INTEGER DEFAULT 0,
        image       TEXT DEFAULT 'default.png',
        badge       TEXT,
        prime       INTEGER DEFAULT 0,
        rating      REAL DEFAULT 4.5,
        reviews     INTEGER DEFAULT 0,
        description TEXT,
        created     TEXT DEFAULT (datetime('now'))
    );
    CREATE TABLE IF NOT EXISTS cart (
        id         INTEGER PRIMARY KEY AUTOINCREMENT,
        user_id    INTEGER,
        product_id INTEGER,
        qty        INTEGER DEFAULT 1,
        FOREIGN KEY(user_id)    REFERENCES users(id),
        FOREIGN KEY(product_id) REFERENCES products(id)
    );
    CREATE TABLE IF NOT EXISTS wishlist (
        id         INTEGER PRIMARY KEY AUTOINCREMENT,
        user_id    INTEGER,
        product_id INTEGER,
        FOREIGN KEY(user_id)    REFERENCES users(id),
        FOREIGN KEY(product_id) REFERENCES products(id)
    );
    CREATE TABLE IF NOT EXISTS orders (
        id         INTEGER PRIMARY KEY AUTOINCREMENT,
        user_id    INTEGER,
        items      TEXT,
        total      REAL,
        status     TEXT DEFAULT 'Confirmed',
        payment_id TEXT,
        address    TEXT,
        created    TEXT DEFAULT (datetime('now')),
        FOREIGN KEY(user_id) REFERENCES users(id)
    );
    """)
    db.commit()

    count = db.execute("SELECT COUNT(*) FROM products").fetchone()[0]
    if count == 0:

        products = [
            # ── Electronics ───────────────────────────────────────────────────────
            ("Sony WH-1000XM5 Headphones",       "Sony",      "Electronics",  24999,  35000,  45,  "https://images.unsplash.com/photo-1505740420928-5e560c06d30e?w=400", "Deal", 1, 4.8, 12430, "Industry-leading noise cancelling headphones with 30hr battery."),
            ("Apple MacBook Air M3",              "Apple",     "Electronics", 114990, 129990,  12,  "https://images.unsplash.com/photo-1517336714731-489689fd1ca8?w=400", "New",  1, 4.9,  8760, "Supercharged by M3 chip. Up to 18hr battery life."),
            ("Samsung 55\" 4K QLED TV",           "Samsung",   "Electronics",  54990,  79990,  30,  "https://images.unsplash.com/photo-1593359677879-a4bb92f4834c?w=400", "Deal", 1, 4.5,  9870, "Quantum Dot technology for brilliant color and contrast."),
            ("Canon EOS R50 Mirrorless Camera",   "Canon",     "Electronics",  69990,  84990,   9,  "https://images.unsplash.com/photo-1516035069371-29a1b244cc32?w=400", "New",  0, 4.8,  3240, "24.2MP mirrorless camera with Dual Pixel CMOS AF II."),
            ("Kindle Paperwhite 11th Gen",        "Amazon",    "Electronics",  13999,  17999, 100,  "https://images.unsplash.com/photo-1594466193399-36e19ad91481?w=400", "Deal", 1, 4.8, 67000, "Now with 6.8 inch display and adjustable warm light."),
            ("boAt Airdopes 141 TWS Earbuds",     "boAt",      "Electronics",   1299,   2990, 500,  "https://images.unsplash.com/photo-1590658268037-6bf12165a8df?w=400", "Deal", 1, 4.2, 89300, "42H playtime, ENx tech for clear calls, IPX4 water resistant."),
            ("Apple iPhone 15 Pro 256GB",         "Apple",     "Electronics", 134900, 149900,  25,  "https://images.unsplash.com/photo-1695048133142-1a20484d2569?w=400", "New",  1, 4.9, 15600, "Titanium design, A17 Pro chip, 48MP camera system."),
            ("Samsung Galaxy S24 Ultra",          "Samsung",   "Electronics", 129999, 149999,  18,  "https://images.unsplash.com/photo-1610945265064-0e34e5519bbf?w=400", "New",  1, 4.8, 12000, "200MP camera, S Pen included, AI-powered features."),
            ("Apple iPad Pro M2 11-inch",         "Apple",     "Electronics",  89900, 109900,  22,  "https://images.unsplash.com/photo-1544244015-0df4b3ffc6b0?w=400", "New",  1, 4.8,  7800, "M2 chip with Liquid Retina display and ProMotion."),
            ("Dell XPS 15 Laptop",                "Dell",      "Electronics",  95000, 115000,  15,  "https://images.unsplash.com/photo-1593642632559-0c6d3fc62b89?w=400", "Deal", 1, 4.6,  4500, "15.6 inch OLED display, Intel i7, 16GB RAM, 512GB SSD."),
            ("Sony PlayStation 5 Console",        "Sony",      "Electronics",  54990,  59990,  20,  "https://images.unsplash.com/photo-1606813907291-d86efa9b94db?w=400", None,   1, 4.9, 32000, "Next-gen gaming with ultra-high speed SSD and ray tracing."),
            ("LG 27\" 4K Monitor",               "LG",        "Electronics",  28999,  39999,  35,  "https://images.unsplash.com/photo-1527443224154-c4a573d5f6a7?w=400", "Deal", 0, 4.6,  5600, "27 inch 4K UHD IPS display with USB-C connectivity."),
            ("Apple Watch Series 9 GPS",          "Apple",     "Electronics",  41900,  49900,  40,  "https://images.unsplash.com/photo-1551816230-ef5deaed4a26?w=400", "New",  1, 4.8,  9800, "Advanced health sensors, always-on Retina display."),
            ("GoPro Hero 12 Black",              "GoPro",     "Electronics",  36000,  45000,  28,  "https://images.unsplash.com/photo-1502920917128-1aa500764b57?w=400", "Deal", 0, 4.7,  4200, "5.3K video, HyperSmooth 6.0, waterproof to 10m."),
            ("JBL Charge 5 Bluetooth Speaker",   "JBL",       "Electronics",   8999,  12999,  80,  "https://images.unsplash.com/photo-1608043152269-423dbba4e7e1?w=400", "Deal", 1, 4.7, 22000, "Powerful portable speaker with 20hr battery and IP67."),
            ("Bose QuietComfort 45",             "Bose",      "Electronics",  24999,  32000,  30,  "https://images.unsplash.com/photo-1546435770-a3e426bf472b?w=400", "Deal", 1, 4.7,  8900, "World-class noise cancellation with 24hr battery."),
            ("Logitech MX Master 3 Mouse",       "Logitech",  "Electronics",   7499,   9999,  60,  "https://images.unsplash.com/photo-1527864550417-7519d4c8f100?w=400", None,   0, 4.8,  6700, "Advanced wireless mouse with MagSpeed scroll wheel."),
            ("Samsung 65\" OLED 4K TV",          "Samsung",   "Electronics",  99990, 139990,  10,  "https://images.unsplash.com/photo-1571415060716-baff5f717c37?w=400", "New",  1, 4.9,  3400, "OLED display with AI Picture and Dolby Atmos sound."),
            ("Nikon Z6 III Mirrorless Camera",   "Nikon",     "Electronics",  89990, 109990,   8,  "https://images.unsplash.com/photo-1617005082133-548c4dd27f35?w=400", "New",  0, 4.7,  2100, "24.5MP full-frame sensor with 5-axis image stabilization."),
            ("OnePlus 12 5G 256GB",              "OnePlus",   "Electronics",  64999,  74999,  35,  "https://images.unsplash.com/photo-1598327105666-5b89351aff97?w=400", "New",  1, 4.7,  8900, "Snapdragon 8 Gen 3, 50MP Hasselblad camera, 100W charging."),
            ("Xiaomi Smart TV 5X 43\"",          "Xiaomi",    "Electronics",  28999,  35999,  45,  "https://images.unsplash.com/photo-1593359677879-a4bb92f4834c?w=400", "Deal", 1, 4.4, 15600, "43 inch 4K UHD smart TV with Dolby Vision and MEMC."),
            ("Realme GT 6T 5G",                  "Realme",    "Electronics",  34999,  39999,  55,  "https://images.unsplash.com/photo-1592750475338-74b7b21085ab?w=400", None,   1, 4.5,  6700, "Snapdragon 7s Gen 3, 50MP Sony camera, 5500mAh battery."),
            ("Google Pixel 8 Pro",               "Google",    "Electronics",  84999,  99999,  20,  "https://images.unsplash.com/photo-1598327105666-5b89351aff97?w=400", "Deal", 1, 4.7,  7800, "Google AI features, 50MP camera with telephoto lens."),
            ("Asus ROG Gaming Laptop",           "Asus",      "Electronics",  89999, 109999,  12,  "https://images.unsplash.com/photo-1603302576837-37561b2e2302?w=400", "New",  0, 4.6,  3400, "RTX 4060, Intel i7, 16GB RAM, 144Hz display."),
            ("HP Sprocket Photo Printer",        "HP",        "Electronics",   5999,   7999,  40,  "https://images.unsplash.com/photo-1612815154858-60aa4c59eaa6?w=400", None,   0, 4.3,  3200, "Portable Bluetooth photo printer for 2x3 inch prints."),

            # ── Fashion — Men ─────────────────────────────────────────────────────
            ("Levi's 511 Slim Fit Jeans",        "Levi's",    "Fashion",       2999,   3999, 350,  "https://images.unsplash.com/photo-1542272604-787c3835535d?w=400", None,   0, 4.4, 28900, "Classic slim fit jeans in stretch denim for comfort."),
            ("Nike Air Max 270 Running Shoes",   "Nike",      "Fashion",       7995,  12995, 200,  "https://images.unsplash.com/photo-1542291026-7eec264c27ff?w=400", "Deal", 0, 4.6, 34200, "Lifestyle shoe with large Air unit for all-day comfort."),
            ("Allen Solly Regular Fit Shirt",    "Allen Solly","Fashion",      1499,   2199, 200,  "https://images.unsplash.com/photo-1596755094514-f87e34085b2c?w=400", None,   0, 4.3, 12000, "Premium cotton regular fit formal shirt."),
            ("Arrow Formal Trousers",            "Arrow",     "Fashion",       1999,   2999, 150,  "https://images.unsplash.com/photo-1594938298603-c8148c4dae35?w=400", None,   0, 4.2,  8900, "Slim fit formal trousers in premium fabric."),
            ("Puma Men's Polo T-Shirt",          "Puma",      "Fashion",        999,   1499, 300,  "https://images.unsplash.com/photo-1521572163474-6864f9cf17ab?w=400", None,   0, 4.3, 15600, "Dry Cell technology polo t-shirt for active wear."),
            ("Adidas Ultraboost 22",             "Adidas",    "Fashion",      12999,  16999, 100,  "https://images.unsplash.com/photo-1608231387042-66d1773d3028?w=400", "Deal", 0, 4.7, 18900, "Boost midsole technology for incredible energy return."),
            ("Raymond Wool Blazer",              "Raymond",   "Fashion",       7999,  12999,  50,  "https://images.unsplash.com/photo-1507679799987-c73779587ccf?w=400", "Deal", 0, 4.5,  4500, "Premium wool blend blazer for formal occasions."),
            ("Woodland Leather Boots",           "Woodland",  "Fashion",       3999,   5999,  80,  "https://images.unsplash.com/photo-1542291026-7eec264c27ff?w=400", None,   0, 4.4,  9800, "Genuine leather boots with rubber sole for durability."),
            ("US Polo Assn Chino Pants",         "US Polo",   "Fashion",       1799,   2499, 180,  "https://images.unsplash.com/photo-1473966968600-fa801b869a1a?w=400", None,   0, 4.3, 11200, "Slim fit chino pants in cotton stretch fabric."),
            ("Nike Dri-FIT Training T-Shirt",    "Nike",      "Fashion",       1499,   1999, 250,  "https://images.unsplash.com/photo-1521572163474-6864f9cf17ab?w=400", None,   0, 4.5, 22000, "Sweat-wicking Dri-FIT fabric for intense training."),

            # ── Fashion — Women ───────────────────────────────────────────────────
            ("W Women's Kurta Set",              "W",         "Fashion",       1299,   1999, 200,  "https://images.unsplash.com/photo-1583391733956-6c78276477e2?w=400", None,   0, 4.4, 18900, "Elegant cotton kurta with palazzo pants, block print."),
            ("Biba Anarkali Suit",               "Biba",      "Fashion",       2499,   3999, 120,  "https://images.unsplash.com/photo-1610030469983-98e550d6193c?w=400", "Deal", 0, 4.5,  9800, "Beautiful anarkali suit with dupatta, festive collection."),
            ("Zara Women's Blazer",              "Zara",      "Fashion",       3999,   5999,  80,  "https://images.unsplash.com/photo-1594938298603-c8148c4dae35?w=400", None,   0, 4.4,  6700, "Structured blazer in premium fabric for office wear."),
            ("H&M Floral Midi Dress",            "H&M",       "Fashion",       1999,   2999, 150,  "https://images.unsplash.com/photo-1515372039744-b8f02a3ae446?w=400", None,   0, 4.3, 12000, "Floral print midi dress perfect for casual occasions."),
            ("Nike Women's Running Shoes",       "Nike",      "Fashion",       5999,   8999, 120,  "https://images.unsplash.com/photo-1542291026-7eec264c27ff?w=400", "Deal", 0, 4.6, 15600, "Lightweight and responsive running shoes for women."),
            ("Global Desi Ethnic Wear",          "Global Desi","Fashion",      1799,   2799, 180,  "https://images.unsplash.com/photo-1583391733956-6c78276477e2?w=400", None,   0, 4.4, 14500, "Vibrant ethnic wear with traditional embroidery."),
            ("Libas Women's Saree",              "Libas",     "Fashion",       1499,   2499, 200,  "https://images.unsplash.com/photo-1610030469983-98e550d6193c?w=400", None,   0, 4.3, 22000, "Beautiful printed saree with blouse piece included."),
            ("Vero Moda Jeans",                  "Vero Moda", "Fashion",       2199,   3199, 140,  "https://images.unsplash.com/photo-1542272604-787c3835535d?w=400", None,   0, 4.4,  9800, "Slim fit ankle-length jeans in stretch denim."),

            # ── Kitchen & Appliances ─────────────────────────────────────────────
            ("Instant Pot Duo 7-in-1 Cooker",   "Instant Pot","Kitchen",       5499,   8999,  78,  "https://images.unsplash.com/photo-1585515320310-259814833e62?w=400", None,   1, 4.7, 52100, "7-in-1 multi-use pressure cooker, slow cooker, rice cooker."),
            ("Philips Air Fryer HD9200",         "Philips",   "Kitchen",        6499,   8999,  65,  "https://images.unsplash.com/photo-1648170879462-0c95f28e745f?w=400", None,   1, 4.5, 18700, "Rapid Air technology, up to 90% less fat, 4.1L capacity."),
            ("Prestige Induction Cooktop",       "Prestige",  "Kitchen",        2499,   3999, 100,  "https://images.unsplash.com/photo-1556909114-f6e7ad7d3136?w=400", None,   1, 4.4, 22000, "2000W induction cooktop with 8 preset cooking menus."),
            ("Morphy Richards Mixer Grinder",    "Morphy Richards","Kitchen",   3499,   4999,  80,  "https://images.unsplash.com/photo-1585515320310-259814833e62?w=400", None,   1, 4.5, 15600, "750W mixer grinder with 3 jars and stainless steel blades."),
            ("Bosch Fully Automatic Washing Machine","Bosch", "Kitchen",       28999,  39999,  20,  "https://images.unsplash.com/photo-1558618666-fcd25c85cd64?w=400", "Deal", 1, 4.6,  8900, "8kg front load with ActiveWater technology."),
            ("LG Refrigerator 260L",             "LG",        "Kitchen",       24999,  32999,  25,  "https://images.unsplash.com/photo-1584568694244-14fbdf83bd30?w=400", "Deal", 1, 4.5,  6700, "Double door refrigerator with smart inverter compressor."),
            ("Havells Geyser 25L",               "Havells",   "Kitchen",        8999,  11999,  40,  "https://images.unsplash.com/photo-1585515320310-259814833e62?w=400", None,   1, 4.4,  9800, "25L storage water heater with anti-siphon safety valve."),
            ("Pigeon Non-Stick Cookware Set",    "Pigeon",    "Kitchen",        1999,   2999, 120,  "https://images.unsplash.com/photo-1556909114-f6e7ad7d3136?w=400", None,   1, 4.3, 28000, "5-piece non-stick cookware set with induction base."),
            ("Eureka Forbes Vacuum Cleaner",     "Eureka Forbes","Kitchen",     4999,   6999,  50,  "https://images.unsplash.com/photo-1558618666-fcd25c85cd64?w=400", None,   1, 4.4,  7800, "1600W dry vacuum cleaner with HEPA filtration system."),
            ("Milton Thermosteel Flask 1L",      "Milton",    "Kitchen",        1299,   1799, 200,  "https://images.unsplash.com/photo-1585515320310-259814833e62?w=400", None,   1, 4.6, 45000, "Keeps beverages hot/cold for 24 hours, leak-proof lid."),
            ("Butterfly Handy Plus Mixer",       "Butterfly", "Kitchen",        2199,   2999, 150,  "https://images.unsplash.com/photo-1556909114-f6e7ad7d3136?w=400", None,   1, 4.3, 18000, "500W mixer grinder with 3 stainless steel jars."),
            ("Prestige Pressure Cooker 5L",      "Prestige",  "Kitchen",        1599,   2299, 180,  "https://images.unsplash.com/photo-1585515320310-259814833e62?w=400", None,   1, 4.5, 32000, "Aluminium pressure cooker with safety valve and lid."),
            ("Whirlpool Microwave 25L",          "Whirlpool", "Kitchen",       10999,  14999,  35,  "https://images.unsplash.com/photo-1584568694244-14fbdf83bd30?w=400", "Deal", 1, 4.4,  8900, "25L convection microwave with 11 power levels."),
            ("Wonderchef Nutri-Blend",           "Wonderchef","Kitchen",        2499,   3499,  90,  "https://images.unsplash.com/photo-1585515320310-259814833e62?w=400", None,   1, 4.5, 22000, "400W personal blender with 2 unbreakable jars."),
            ("Bajaj DX7 Dry Iron",               "Bajaj",     "Kitchen",         799,   1199, 300,  "https://images.unsplash.com/photo-1558618666-fcd25c85cd64?w=400", None,   1, 4.3, 35000, "1000W dry iron with non-stick coated sole plate."),

            # ── Home & Furniture ─────────────────────────────────────────────────
            ("Dyson V15 Detect Cordless Vacuum", "Dyson",     "Home",          49900,  62000,  22,  "https://images.unsplash.com/photo-1558618666-fcd25c85cd64?w=400", "Deal", 1, 4.7,  7650, "Laser detects invisible dust, automatically adapts suction."),
            ("Philips Smart LED Bulb Pack of 4", "Philips",   "Home",          1299,   1999, 200,  "https://images.unsplash.com/photo-1558618666-fcd25c85cd64?w=400", None,   1, 4.5, 45000, "9W LED smart bulb compatible with Alexa and Google Home."),
            ("Godrej Interio Study Table",       "Godrej",    "Home",          7999,  11999,  30,  "https://images.unsplash.com/photo-1518455027359-f3f8164ba6bd?w=400", None,   0, 4.4,  3200, "Engineered wood study table with storage drawer."),
            ("Wakefit Orthopedic Mattress Queen","Wakefit",   "Home",         12999,  19999,  25,  "https://images.unsplash.com/photo-1555041469-a586c61ea9bc?w=400", "Deal", 0, 4.6,  8900, "7-inch orthopedic memory foam mattress with 10yr warranty."),
            ("Pepperfry Wooden Bookshelf",       "Pepperfry", "Home",          5999,   8999,  20,  "https://images.unsplash.com/photo-1558618666-fcd25c85cd64?w=400", None,   0, 4.3,  2100, "5-tier wooden bookshelf with metal frame support."),
            ("Cortina Room Darkening Curtains",  "Cortina",   "Home",          1999,   2999, 150,  "https://images.unsplash.com/photo-1558618666-fcd25c85cd64?w=400", None,   0, 4.4, 12000, "Blackout curtains for bedroom, set of 2 panels."),
            ("Story@Home Bedsheet Set",          "Story@Home","Home",           799,   1299, 300,  "https://images.unsplash.com/photo-1555041469-a586c61ea9bc?w=400", None,   0, 4.3, 28000, "Double bedsheet with 2 pillow covers, 220 thread count."),
            ("Hometown Fabric Sofa 3-Seater",    "Hometown",  "Home",         18999,  27999,  15,  "https://images.unsplash.com/photo-1555041469-a586c61ea9bc?w=400", "Deal", 0, 4.4,  2800, "Premium fabric 3-seater sofa with wooden legs."),
            ("IKEA KALLAX Shelf Unit",           "IKEA",      "Home",          7999,  10999,  25,  "https://images.unsplash.com/photo-1518455027359-f3f8164ba6bd?w=400", None,   0, 4.5,  5600, "Versatile shelf unit, great as room divider or bookcase."),
            ("Solimo Bath Towel Set of 2",       "Amazon",    "Home",           699,    999, 400,  "https://images.unsplash.com/photo-1558618666-fcd25c85cd64?w=400", None,   1, 4.3, 35000, "100% cotton bath towel, 500 GSM, highly absorbent."),
            ("Hindware Smart Architecture Faucet","Hindware", "Home",          2999,   4499,  60,  "https://images.unsplash.com/photo-1558618666-fcd25c85cd64?w=400", None,   0, 4.4,  4500, "Single lever basin mixer with ceramic cartridge."),

            # ── Health & Fitness ─────────────────────────────────────────────────
            ("ON Whey Gold Standard 2.27kg",     "ON",        "Health",         5399,   6999,  55,  "https://images.unsplash.com/photo-1593095948071-474c5cc2989d?w=400", None,   1, 4.7, 41200, "24g of protein per serving, Informed Sport certified."),
            ("Boldfit Resistance Bands Set",     "Boldfit",   "Health",          799,   1499, 300,  "https://images.unsplash.com/photo-1571019613454-1cb2f99b2d8b?w=400", None,   1, 4.4, 22000, "Set of 5 resistance bands with different tension levels."),
            ("Fitbit Charge 6 Fitness Tracker",  "Fitbit",    "Health",        14999,  19999,  40,  "https://images.unsplash.com/photo-1575311373937-040b8e1fd5b6?w=400", "New",  1, 4.6,  8900, "Built-in GPS, heart rate monitor, sleep tracking."),
            ("Omron Digital Blood Pressure Monitor","Omron",  "Health",         2999,   4499,  80,  "https://images.unsplash.com/photo-1559757148-5c350d0d3c56?w=400", None,   1, 4.6, 15600, "Upper arm blood pressure monitor with irregular heartbeat."),
            ("Boldfit Yoga Mat 6mm",             "Boldfit",   "Health",          899,   1499, 250,  "https://images.unsplash.com/photo-1571019613454-1cb2f99b2d8b?w=400", None,   1, 4.4, 18900, "Non-slip EVA foam yoga mat with carry strap."),
            ("MuscleBlaze Mass Gainer 3kg",      "MuscleBlaze","Health",        2499,   3499, 100,  "https://images.unsplash.com/photo-1593095948071-474c5cc2989d?w=400", None,   1, 4.3, 28000, "60g protein per serving with complex carbs for mass gain."),
            ("Beurer Thermometer Digital",       "Beurer",    "Health",         1299,   1799, 150,  "https://images.unsplash.com/photo-1559757148-5c350d0d3c56?w=400", None,   1, 4.5, 12000, "Infrared non-contact thermometer with fever alert."),
            ("Garmin Forerunner 255 GPS Watch",  "Garmin",    "Health",        24999,  31999,  25,  "https://images.unsplash.com/photo-1575311373937-040b8e1fd5b6?w=400", "Deal", 1, 4.7,  4500, "GPS running watch with advanced training metrics."),
            ("Skechers Go Walk Shoes",           "Skechers",  "Health",         3499,   4999, 200,  "https://images.unsplash.com/photo-1542291026-7eec264c27ff?w=400", None,   0, 4.5, 22000, "Lightweight walking shoes with cushioned insole."),
            ("HealthKart Multivitamin 60 tabs",  "HealthKart","Health",          599,    999, 500,  "https://images.unsplash.com/photo-1559757148-5c350d0d3c56?w=400", None,   1, 4.3, 45000, "Daily multivitamin with 25 essential nutrients."),

            # ── Beauty & Personal Care ────────────────────────────────────────────
            ("Lakme 9to5 Weightless Foundation", "Lakme",     "Beauty",          599,    799, 300,  "https://images.unsplash.com/photo-1522335789203-aabd1fc54bc9?w=400", None,   0, 4.3, 28000, "Lightweight foundation with SPF 30 for all skin types."),
            ("Maybelline Fit Me Compact",        "Maybelline","Beauty",          399,    549, 400,  "https://images.unsplash.com/photo-1522335789203-aabd1fc54bc9?w=400", None,   0, 4.4, 35000, "Compact powder with SPF 32 for a matte finish."),
            ("L'Oreal Paris Hair Colour",        "L'Oreal",   "Beauty",          349,    499, 500,  "https://images.unsplash.com/photo-1522338242992-e1a54906a8da?w=400", None,   0, 4.3, 42000, "Permanent hair colour with 100% grey coverage."),
            ("Philips Hair Dryer HP8100",        "Philips",   "Beauty",         1499,   1999, 150,  "https://images.unsplash.com/photo-1522338242992-e1a54906a8da?w=400", None,   0, 4.4, 15600, "1000W hair dryer with 2 heat and 2 speed settings."),
            ("Biotique Bio Honey Gel Face Wash", "Biotique",  "Beauty",          199,    299, 600,  "https://images.unsplash.com/photo-1556228578-8c89e6adf883?w=400", None,   1, 4.3, 52000, "Natural honey gel face wash for all skin types."),
            ("Mamaearth Ubtan Face Mask",        "Mamaearth", "Beauty",          349,    499, 400,  "https://images.unsplash.com/photo-1556228578-8c89e6adf883?w=400", None,   1, 4.4, 32000, "Natural ubtan face mask with turmeric and saffron."),
            ("Dyson Airwrap Styler",             "Dyson",     "Beauty",         37900,  45000,  15,  "https://images.unsplash.com/photo-1522338242992-e1a54906a8da?w=400", "New",  0, 4.8,  6700, "Multi-styler that curls, waves, smooths and dries hair."),
            ("Forest Essentials Face Serum",     "Forest Essentials","Beauty",  2499,   3299,  40,  "https://images.unsplash.com/photo-1556228578-8c89e6adf883?w=400", None,   0, 4.6,  4500, "Luxury Ayurvedic face serum with 24K gold and rose."),
            ("Gillette Fusion5 ProShield",       "Gillette",  "Beauty",         1299,   1799, 200,  "https://images.unsplash.com/photo-1585747860715-2ba37e788b70?w=400", None,   0, 4.5, 22000, "5-blade razor with lubrastrip and precision trimmer."),
            ("WOW Skin Science Vitamin C Serum", "WOW",       "Beauty",          699,    999, 350,  "https://images.unsplash.com/photo-1556228578-8c89e6adf883?w=400", None,   1, 4.5, 28000, "20% Vitamin C serum for brightening and anti-aging."),

            # ── Sports & Outdoors ─────────────────────────────────────────────────
            ("Yonex Badminton Racket",           "Yonex",     "Sports",         2999,   4499, 100,  "https://images.unsplash.com/photo-1622279457486-62dcc4a431d6?w=400", None,   0, 4.6, 12000, "Lightweight graphite badminton racket for intermediate players."),
            ("Nivia Football Size 5",            "Nivia",     "Sports",          899,   1299, 200,  "https://images.unsplash.com/photo-1575361204480-aadea25e6e68?w=400", None,   0, 4.4, 18000, "PVC football with 32 panel hand-stitched design."),
            ("Cosco Cricket Bat Kashmir Willow", "Cosco",     "Sports",         1299,   1999, 150,  "https://images.unsplash.com/photo-1540747913346-19e32dc3e97e?w=400", None,   0, 4.3, 15000, "Kashmir willow cricket bat with cane handle."),
            ("Decathlon Hiking Backpack 40L",    "Decathlon", "Sports",         2999,   4499,  80,  "https://images.unsplash.com/photo-1622279457486-62dcc4a431d6?w=400", None,   0, 4.5,  9800, "40L hiking backpack with rain cover and hip belt."),
            ("Speedo Swimsuit",                  "Speedo",    "Sports",         2499,   3499,  60,  "https://images.unsplash.com/photo-1575361204480-aadea25e6e68?w=400", None,   0, 4.5,  6700, "Competitive swimsuit with EndurancePlus fabric."),
            ("SG Cricket Helmet",                "SG",        "Sports",         1999,   2999, 100,  "https://images.unsplash.com/photo-1540747913346-19e32dc3e97e?w=400", None,   0, 4.4,  8900, "ABS shell cricket helmet with steel grill visor."),
            ("Strauss Yoga Block Set of 2",      "Strauss",   "Sports",          599,    999, 300,  "https://images.unsplash.com/photo-1571019613454-1cb2f99b2d8b?w=400", None,   0, 4.3, 22000, "EVA foam yoga blocks for support and alignment."),
            ("Nike Basketball",                  "Nike",      "Sports",         2499,   3499,  80,  "https://images.unsplash.com/photo-1575361204480-aadea25e6e68?w=400", None,   0, 4.5,  7800, "Rubber outdoor basketball with deep channel design."),

            # ── Books ─────────────────────────────────────────────────────────────
            ("Atomic Habits by James Clear",     "Penguin",   "Books",           499,    799, 500,  "https://images.unsplash.com/photo-1512820790803-83ca734da794?w=400", "Deal", 0, 4.8, 89000, "Life-changing framework for building good habits."),
            ("The Psychology of Money",          "Jaico",     "Books",           399,    599, 400,  "https://images.unsplash.com/photo-1512820790803-83ca734da794?w=400", None,   0, 4.7, 62000, "Timeless lessons on wealth, greed and happiness."),
            ("Rich Dad Poor Dad",                "Manjul",    "Books",           299,    499, 600,  "https://images.unsplash.com/photo-1512820790803-83ca734da794?w=400", None,   0, 4.6, 95000, "What the rich teach their kids about money."),
            ("The Alchemist by Paulo Coelho",    "HarperCollins","Books",         299,    399, 700,  "https://images.unsplash.com/photo-1512820790803-83ca734da794?w=400", None,   0, 4.7, 120000, "A magical story about following your dreams."),
            ("Wings of Fire by APJ Abdul Kalam", "Universities Press","Books",   199,    299, 800,  "https://images.unsplash.com/photo-1512820790803-83ca734da794?w=400", None,   0, 4.8, 150000, "Autobiography of India's missile man and former president."),
            ("Think and Grow Rich",              "Fingerprint","Books",          249,    399, 600,  "https://images.unsplash.com/photo-1512820790803-83ca734da794?w=400", None,   0, 4.6, 75000, "Napoleon Hill's classic on achieving success and wealth."),
            ("The 5AM Club by Robin Sharma",     "Jaico",     "Books",           399,    599, 400,  "https://images.unsplash.com/photo-1512820790803-83ca734da794?w=400", None,   0, 4.5, 45000, "Own your morning, elevate your life."),
            ("Zero to One by Peter Thiel",       "Crown Business","Books",       499,    699, 300,  "https://images.unsplash.com/photo-1512820790803-83ca734da794?w=400", None,   0, 4.7, 38000, "Notes on startups, or how to build the future."),

            # ── Gaming ────────────────────────────────────────────────────────────
            ("Sony PlayStation 5 DualSense",     "Sony",      "Gaming",         5990,   7490,  60,  "https://images.unsplash.com/photo-1606813907291-d86efa9b94db?w=400", None,   1, 4.8, 28000, "Wireless controller with haptic feedback and adaptive triggers."),
            ("Xbox Series X Console",            "Microsoft", "Gaming",         49990,  54990,  18,  "https://images.unsplash.com/photo-1606813907291-d86efa9b94db?w=400", "Deal", 1, 4.8, 12000, "Most powerful Xbox ever with 12 teraflops of GPU performance."),
            ("Nintendo Switch OLED",             "Nintendo",  "Gaming",         32999,  39999,  25,  "https://images.unsplash.com/photo-1606813907291-d86efa9b94db?w=400", None,   1, 4.7, 18000, "OLED model with vibrant 7-inch screen and wide kickstand."),
            ("Razer Kraken Gaming Headset",      "Razer",     "Gaming",          4999,   7499,  50,  "https://images.unsplash.com/photo-1616588589676-62b3bd4ff6d2?w=400", "Deal", 0, 4.5, 15600, "7.1 surround sound gaming headset with cooling gel cushions."),
            ("Logitech G502 Gaming Mouse",       "Logitech",  "Gaming",          4999,   6999,  45,  "https://images.unsplash.com/photo-1527864550417-7519d4c8f100?w=400", None,   0, 4.7, 22000, "Hero 25K sensor gaming mouse with 11 programmable buttons."),
            ("Corsair K70 RGB Keyboard",         "Corsair",   "Gaming",          9999,  13999,  30,  "https://images.unsplash.com/photo-1616588589676-62b3bd4ff6d2?w=400", "Deal", 0, 4.6,  8900, "Mechanical gaming keyboard with Cherry MX switches."),
            ("Spider-Man 2 PS5 Game",            "Sony",      "Gaming",          4999,   5999,  40,  "https://images.unsplash.com/photo-1606813907291-d86efa9b94db?w=400", "New",  0, 4.9, 12000, "Marvel's Spider-Man 2 for PlayStation 5."),
            ("Asus 27\" Gaming Monitor 165Hz",   "Asus",      "Gaming",         19999,  27999,  20,  "https://images.unsplash.com/photo-1527443224154-c4a573d5f6a7?w=400", "Deal", 0, 4.6,  6700, "27 inch IPS gaming monitor with 165Hz and G-Sync."),

            # ── Toys & Baby ───────────────────────────────────────────────────────
            ("LEGO Classic Creative Set",        "LEGO",      "Toys",           2999,   3999, 100,  "https://images.unsplash.com/photo-1587654780291-39c9404d746b?w=400", None,   0, 4.8, 12000, "484 pieces classic brick set for unlimited creativity."),
            ("Fisher-Price Baby Gym",            "Fisher-Price","Toys",         2499,   3499,  80,  "https://images.unsplash.com/photo-1516981442399-a91139e20ff8?w=400", None,   0, 4.6,  8900, "Baby activity gym with sensory toys and music."),
            ("Hot Wheels 20-Car Pack",           "Hot Wheels","Toys",            999,   1499, 200,  "https://images.unsplash.com/photo-1587654780291-39c9404d746b?w=400", None,   0, 4.7, 22000, "20 die-cast 1:64 scale vehicles in collector case."),
            ("Funskool Monopoly Board Game",     "Funskool",  "Toys",           1499,   1999, 150,  "https://images.unsplash.com/photo-1558618666-fcd25c85cd64?w=400", None,   0, 4.5, 18000, "Classic Monopoly board game for 2-6 players."),
            ("Barbie Dreamhouse Playset",        "Mattel",    "Toys",           9999,  12999,  30,  "https://images.unsplash.com/photo-1516981442399-a91139e20ff8?w=400", "Deal", 0, 4.6,  6700, "3-story dreamhouse with 70+ accessories included."),
            ("Nerf N-Strike Elite Blaster",      "Nerf",      "Toys",           1499,   1999, 120,  "https://images.unsplash.com/photo-1587654780291-39c9404d746b?w=400", None,   0, 4.5, 15600, "Fires darts up to 27 meters with slam-fire action."),
            ("Remote Control Car 1:18 Scale",    "Webby",     "Toys",           1999,   2999, 100,  "https://images.unsplash.com/photo-1587654780291-39c9404d746b?w=400", None,   0, 4.3, 12000, "Full function RC car with 2.4GHz remote control."),

            # ── Pets ──────────────────────────────────────────────────────────────
            ("Pedigree Adult Dog Food 10kg",     "Pedigree",  "Pets",           1999,   2499, 100,  "https://images.unsplash.com/photo-1601758228041-f3b2795255f1?w=400", None,   1, 4.5, 22000, "Complete nutrition dry dog food for adult dogs."),
            ("Royal Canin Cat Food 2kg",         "Royal Canin","Pets",          1899,   2399,  80,  "https://images.unsplash.com/photo-1514888286974-6c03e2ca1dba?w=400", None,   1, 4.6, 18000, "Complete cat food for adult indoor cats."),
            ("Trixie Dog Leash 2m",              "Trixie",    "Pets",            599,    999, 200,  "https://images.unsplash.com/photo-1601758228041-f3b2795255f1?w=400", None,   0, 4.4, 12000, "Reflective dog leash with comfortable grip handle."),
            ("Catit Cat Scratcher",              "Catit",     "Pets",           1299,   1799,  80,  "https://images.unsplash.com/photo-1514888286974-6c03e2ca1dba?w=400", None,   0, 4.5,  8900, "Cardboard cat scratcher with catnip included."),
            ("Himalaya Erina Dog Shampoo",       "Himalaya",  "Pets",            349,    499, 300,  "https://images.unsplash.com/photo-1601758228041-f3b2795255f1?w=400", None,   1, 4.4, 22000, "Anti-dandruff dog shampoo with natural ingredients."),

            # ── Automotive ────────────────────────────────────────────────────────
            ("Michelin Tyre 185/65 R15",         "Michelin",  "Automotive",    4999,   6499,  40,  "https://images.unsplash.com/photo-1558618666-fcd25c85cd64?w=400", None,   0, 4.6,  8900, "Premium passenger car tyre with excellent wet grip."),
            ("Bosch Car Battery 45Ah",           "Bosch",     "Automotive",    3999,   5499,  30,  "https://images.unsplash.com/photo-1558618666-fcd25c85cd64?w=400", None,   0, 4.5,  6700, "Maintenance-free car battery with 2 year warranty."),
            ("3M Car Polish & Wax",              "3M",        "Automotive",    1299,   1799, 150,  "https://images.unsplash.com/photo-1558618666-fcd25c85cd64?w=400", None,   0, 4.4, 12000, "Scratch remover and polish for all paint types."),
            ("Varta Car Dash Camera",            "Varta",     "Automotive",    2999,   4499,  60,  "https://images.unsplash.com/photo-1558618666-fcd25c85cd64?w=400", None,   0, 4.3,  8900, "Full HD 1080P dash camera with night vision and loop recording."),
            ("Amaron Car Battery 55Ah",          "Amaron",    "Automotive",    4499,   5999,  25,  "https://images.unsplash.com/photo-1558618666-fcd25c85cd64?w=400", None,   0, 4.6,  9800, "High performance car battery with 42 month warranty."),

            # ── Stationery & Office ───────────────────────────────────────────────
            ("Parker Jotter Ballpoint Pen",      "Parker",    "Stationery",     899,   1299, 300,  "https://images.unsplash.com/photo-1583485088034-697b5bc54ccd?w=400", None,   0, 4.6, 22000, "Classic ballpoint pen with stainless steel body."),
            ("Casio Scientific Calculator FX-991","Casio",    "Stationery",    1299,   1799, 200,  "https://images.unsplash.com/photo-1583485088034-697b5bc54ccd?w=400", None,   0, 4.7, 35000, "417 functions scientific calculator for students."),
            ("Moleskine Classic Notebook A5",    "Moleskine", "Stationery",    1299,   1699, 150,  "https://images.unsplash.com/photo-1583485088034-697b5bc54ccd?w=400", None,   0, 4.6, 12000, "Classic hardcover notebook with elastic closure band."),
            ("Canon Pixma Printer MG2577",       "Canon",     "Stationery",    3999,   5499,  40,  "https://images.unsplash.com/photo-1612815154858-60aa4c59eaa6?w=400", "Deal", 0, 4.3, 15600, "All-in-one inkjet printer with print, copy and scan."),
            ("Faber-Castell Colour Pencils 48",  "Faber-Castell","Stationery",  799,   1199, 400,  "https://images.unsplash.com/photo-1583485088034-697b5bc54ccd?w=400", None,   0, 4.7, 28000, "48 premium quality colour pencils in metal tin."),

            # ── Travel & Luggage ──────────────────────────────────────────────────
            ("American Tourister Trolley Bag 68cm","American Tourister","Travel",4999,  6999,  60,  "https://images.unsplash.com/photo-1553062407-98eeb64c6a62?w=400", "Deal", 0, 4.5, 18000, "Hard shell trolley bag with TSA lock and spinner wheels."),
            ("Skybags Backpack 30L",             "Skybags",   "Travel",         1999,   2999, 120,  "https://images.unsplash.com/photo-1553062407-98eeb64c6a62?w=400", None,   0, 4.4, 22000, "30L casual backpack with laptop compartment."),
            ("Safari Polycarbonate Trolley 75cm","Safari",    "Travel",         5999,   8999,  40,  "https://images.unsplash.com/photo-1553062407-98eeb64c6a62?w=400", "Deal", 0, 4.4, 12000, "Polycarbonate trolley bag with 4-wheel spinner system."),
            ("Nasher Miles Cabin Bag 55cm",      "Nasher Miles","Travel",       3499,   4999,  80,  "https://images.unsplash.com/photo-1553062407-98eeb64c6a62?w=400", None,   0, 4.5,  9800, "Cabin size trolley bag approved for most airlines."),
            ("Wildcraft Trekking Backpack 65L",  "Wildcraft", "Travel",         4999,   6999,  50,  "https://images.unsplash.com/photo-1553062407-98eeb64c6a62?w=400", None,   0, 4.6,  8900, "65L trekking backpack with rain cover and hydration sleeve."),

            # ── Food & Grocery ────────────────────────────────────────────────────
            ("Tata Salt 1kg",                    "Tata",      "Grocery",          25,     35,2000,  "https://images.unsplash.com/photo-1586201375761-83865001e31c?w=400", None,   1, 4.7,120000, "Vacuum evaporated iodised salt for daily cooking."),
            ("Aashirvaad Atta 10kg",             "Aashirvaad","Grocery",        450,    550, 800,  "https://images.unsplash.com/photo-1586201375761-83865001e31c?w=400", None,   1, 4.6, 85000, "Superior MP whole wheat atta for soft rotis."),
            ("Amul Butter 500g",                 "Amul",      "Grocery",        275,    310, 500,  "https://images.unsplash.com/photo-1586201375761-83865001e31c?w=400", None,   1, 4.7, 95000, "Pasteurised butter made from fresh cream."),
            ("Nescafe Classic Coffee 200g",      "Nescafe",   "Grocery",        549,    649, 400,  "https://images.unsplash.com/photo-1586201375761-83865001e31c?w=400", None,   1, 4.6, 72000, "100% pure soluble coffee for a rich taste."),
            ("Organic India Tulsi Green Tea",    "Organic India","Grocery",     299,    399, 600,  "https://images.unsplash.com/photo-1586201375761-83865001e31c?w=400", None,   1, 4.5, 45000, "Organic tulsi green tea with antioxidant properties."),
            ("Fortune Soya Bean Oil 5L",         "Fortune",   "Grocery",        749,    849, 600,  "https://images.unsplash.com/photo-1586201375761-83865001e31c?w=400", None,   1, 4.4, 62000, "Refined soybean oil fortified with Vitamin A and D."),
            ("Maggi Noodles Pack of 12",         "Nestle",    "Grocery",        144,    180,1000,  "https://images.unsplash.com/photo-1586201375761-83865001e31c?w=400", None,   1, 4.6,150000, "Masala flavour instant noodles, ready in 2 minutes."),
            ("Bournvita Health Drink 1kg",       "Cadbury",   "Grocery",        449,    549, 700,  "https://images.unsplash.com/photo-1586201375761-83865001e31c?w=400", None,   1, 4.5, 88000, "Chocolate health drink with vitamins and minerals."),

            # ── Mobile Accessories ────────────────────────────────────────────────
            ("Anker 65W USB-C Charger",          "Anker",     "Electronics",   2999,   3999, 150,  "https://images.unsplash.com/photo-1583863788434-e58a36330cf0?w=400", None,   1, 4.7, 18000, "Compact 65W GaN charger for laptops and phones."),
            ("Spigen iPhone 15 Case",            "Spigen",    "Electronics",    999,   1499, 300,  "https://images.unsplash.com/photo-1583863788434-e58a36330cf0?w=400", None,   0, 4.6, 32000, "Military grade protection case for iPhone 15."),
            ("Belkin Wireless Charger 15W",      "Belkin",    "Electronics",   2999,   3999, 100,  "https://images.unsplash.com/photo-1583863788434-e58a36330cf0?w=400", None,   1, 4.5, 12000, "15W Qi wireless charging pad for all Qi devices."),
            ("Portronics Bluetooth Selfie Stick","Portronics","Electronics",   1299,   1799, 200,  "https://images.unsplash.com/photo-1583863788434-e58a36330cf0?w=400", None,   0, 4.3, 22000, "Extendable selfie stick with Bluetooth remote shutter."),
            ("Samsung 128GB MicroSD Card",       "Samsung",   "Electronics",   1299,   1799, 250,  "https://images.unsplash.com/photo-1583863788434-e58a36330cf0?w=400", None,   1, 4.7, 45000, "128GB EVO Plus microSD card with 100MB/s read speed."),
            ("Ambrane 20000mAh Power Bank",      "Ambrane",   "Electronics",   1799,   2499, 200,  "https://images.unsplash.com/photo-1583863788434-e58a36330cf0?w=400", "Deal", 1, 4.4, 28000, "20000mAh slim power bank with dual USB output."),
            ("Tempered Glass Screen Protector",  "Spigen",    "Electronics",    499,    799, 500,  "https://images.unsplash.com/photo-1583863788434-e58a36330cf0?w=400", None,   0, 4.5, 65000, "9H hardness tempered glass with easy installation."),
            ("boAt Type-C Cable 1.5m",           "boAt",      "Electronics",    399,    599, 800,  "https://images.unsplash.com/photo-1583863788434-e58a36330cf0?w=400", None,   1, 4.3, 95000, "Braided Type-C cable with 3A fast charging support."),
        ]
        db.executemany("""INSERT INTO products
            (name,brand,category,price,old_price,stock,image,badge,prime,rating,reviews,description)
            VALUES (?,?,?,?,?,?,?,?,?,?,?,?)""", products)
        db.commit()
        db.execute("""INSERT OR IGNORE INTO users (name,email,password,role) VALUES (?,?,?,?)""",
            ("Admin", "admin@needit.com", generate_password_hash("admin123"), "admin"))
        db.commit()
    db.close()

# ── Main Page ──────────────────────────────────────────────────────────
@app.route("/")
def index():
    db   = get_db()
    cats = [r["category"] for r in db.execute("SELECT DISTINCT category FROM products").fetchall()]
    db.close()
    categories = ["All"] + sorted(set(cats))
    return render_template("index.html", categories=categories, razorpay_key=RAZORPAY_KEY_ID)

# ── Auth ───────────────────────────────────────────────────────────────
@app.route("/login", methods=["GET","POST"])
def login():
    data  = request.get_json(silent=True) or request.form
    db    = get_db()
    row   = db.execute("SELECT * FROM users WHERE email=?", (data.get("email",""),)).fetchone()
    db.close()
    if row and check_password_hash(row["password"], data.get("password","")):
        login_user(User(row["id"], row["name"], row["email"], row["role"]), remember=True)
        return jsonify({"success": True, "name": row["name"], "role": row["role"]})
    return jsonify({"success": False, "message": "Invalid email or password"})

@app.route("/register", methods=["GET","POST"])
def register():
    data  = request.get_json(silent=True) or request.form
    name  = data.get("name","").strip()
    email = data.get("email","").strip()
    pwd   = data.get("password","")
    if not all([name, email, pwd]):
        return jsonify({"success": False, "message": "All fields required"})
    db = get_db()
    try:
        db.execute("INSERT INTO users (name,email,password) VALUES (?,?,?)",
                   (name, email, generate_password_hash(pwd)))
        db.commit()
        row = db.execute("SELECT * FROM users WHERE email=?", (email,)).fetchone()
        login_user(User(row["id"], row["name"], row["email"]))
        db.close()
        return jsonify({"success": True, "name": name})
    except sqlite3.IntegrityError:
        db.close()
        return jsonify({"success": False, "message": "Email already registered"})

@app.route("/logout", methods=["GET","POST"])
def logout():
    logout_user()
    return jsonify({"success": True})

@app.route("/api/me")
def me():
    if current_user.is_authenticated:
        return jsonify({"logged_in": True, "name": current_user.name,
                        "email": current_user.email, "role": current_user.role})
    return jsonify({"logged_in": False})

# ── Products ───────────────────────────────────────────────────────────
@app.route("/api/products")
def api_products():
    cat  = request.args.get("category", "All")
    q    = request.args.get("q", "").lower()
    sort = request.args.get("sort", "featured")
    db   = get_db()
    query  = "SELECT * FROM products WHERE 1=1"
    params = []
    if cat != "All":
        query += " AND category=?"; params.append(cat)
    if q:
        query += " AND (LOWER(name) LIKE ? OR LOWER(brand) LIKE ?)"; params += [f"%{q}%", f"%{q}%"]
    if sort == "price_asc":    query += " ORDER BY price ASC"
    elif sort == "price_desc": query += " ORDER BY price DESC"
    elif sort == "rating":     query += " ORDER BY rating DESC"
    rows = db.execute(query, params).fetchall()
    db.close()
    result = []
    for r in rows:
        p = dict(r)
        p["discount"] = round((1 - p["price"] / p["old_price"]) * 100) if p["old_price"] else 0
        result.append(p)
    return jsonify(result)

@app.route("/api/product/<int:pid>")
def api_product(pid):
    db  = get_db()
    row = db.execute("SELECT * FROM products WHERE id=?", (pid,)).fetchone()
    db.close()
    if not row: return jsonify({"error": "Not found"}), 404
    p = dict(row)
    p["discount"] = round((1 - p["price"] / p["old_price"]) * 100) if p["old_price"] else 0
    return jsonify(p)

@app.route("/api/search_suggestions")
def search_suggestions():
    q = request.args.get("q", "").lower()
    if len(q) < 2: return jsonify([])
    db   = get_db()
    rows = db.execute(
        "SELECT name FROM products WHERE LOWER(name) LIKE ? OR LOWER(brand) LIKE ? LIMIT 6",
        (f"%{q}%", f"%{q}%")).fetchall()
    db.close()
    return jsonify([r["name"] for r in rows])

# ── Admin ──────────────────────────────────────────────────────────────
@app.route("/api/admin/product", methods=["POST"])
def admin_add_product():
    if not current_user.is_authenticated or current_user.role != "admin":
        return jsonify({"error": "Unauthorized"}), 403
    data      = request.get_json(silent=True) or {}
    name      = data.get("name","")
    brand     = data.get("brand","")
    category  = data.get("category","")
    price     = float(data.get("price", 0))
    old_price = float(data.get("old_price", 0)) or None
    stock     = int(data.get("stock", 0))
    badge     = data.get("badge") or None
    prime     = int(data.get("prime", 0))
    desc      = data.get("description","")
    image     = data.get("image","https://images.unsplash.com/photo-1523275335684-37898b6baf30?w=400")
    db = get_db()
    db.execute("""INSERT INTO products
        (name,brand,category,price,old_price,stock,image,badge,prime,description)
        VALUES (?,?,?,?,?,?,?,?,?,?)""",
        (name, brand, category, price, old_price, stock, image, badge, prime, desc))
    db.commit(); db.close()
    return jsonify({"success": True})

@app.route("/api/admin/product/<int:pid>", methods=["PUT","DELETE"])
def admin_edit_product(pid):
    if not current_user.is_authenticated or current_user.role != "admin":
        return jsonify({"error": "Unauthorized"}), 403
    db = get_db()
    if request.method == "DELETE":
        db.execute("DELETE FROM products WHERE id=?", (pid,))
        db.commit(); db.close()
        return jsonify({"success": True})
    data = request.get_json(silent=True) or {}
    db.execute("""UPDATE products SET name=?,brand=?,category=?,price=?,
        old_price=?,stock=?,badge=?,prime=?,description=? WHERE id=?""",
        (data.get("name"), data.get("brand"), data.get("category"),
         data.get("price"), data.get("old_price"), data.get("stock"),
         data.get("badge"), data.get("prime",0), data.get("description",""), pid))
    db.commit(); db.close()
    return jsonify({"success": True})

@app.route("/api/admin/products")
def admin_products():
    if not current_user.is_authenticated or current_user.role != "admin":
        return jsonify({"error": "Unauthorized"}), 403
    db   = get_db()
    rows = db.execute("SELECT * FROM products ORDER BY id DESC").fetchall()
    db.close()
    return jsonify([dict(r) for r in rows])

# ── Cart ───────────────────────────────────────────────────────────────
@app.route("/api/cart", methods=["GET"])
def get_cart():
    db = get_db()
    items, total, count = [], 0, 0
    if current_user.is_authenticated:
        rows = db.execute("""SELECT c.qty, p.* FROM cart c
            JOIN products p ON c.product_id=p.id
            WHERE c.user_id=?""", (current_user.id,)).fetchall()
        for row in rows:
            p = dict(row)
            p["subtotal"] = p["price"] * p["qty"]
            items.append(p); total += p["subtotal"]; count += p["qty"]
    else:
        cart = session.get("cart", {})
        for pid, qty in cart.items():
            row = db.execute("SELECT * FROM products WHERE id=?", (pid,)).fetchone()
            if row:
                p = dict(row); p["qty"] = qty; p["subtotal"] = p["price"] * qty
                items.append(p); total += p["subtotal"]; count += qty
    db.close()
    return jsonify({"items": items, "total": total, "count": count})

@app.route("/api/cart", methods=["POST"])
def update_cart():
    data   = request.get_json(silent=True) or {}
    pid    = data.get("product_id")
    action = data.get("action","add")
    if current_user.is_authenticated:
        db  = get_db(); uid = current_user.id
        row = db.execute("SELECT * FROM cart WHERE user_id=? AND product_id=?", (uid, pid)).fetchone()
        if action == "add":
            if row: db.execute("UPDATE cart SET qty=qty+1 WHERE user_id=? AND product_id=?", (uid, pid))
            else:   db.execute("INSERT INTO cart (user_id,product_id,qty) VALUES (?,?,1)", (uid, pid))
        elif action == "remove":
            if row and row["qty"] > 1: db.execute("UPDATE cart SET qty=qty-1 WHERE user_id=? AND product_id=?", (uid, pid))
            else:                      db.execute("DELETE FROM cart WHERE user_id=? AND product_id=?", (uid, pid))
        elif action in ("delete","clear"): db.execute("DELETE FROM cart WHERE user_id=? AND product_id=?", (uid, pid))
        db.commit()
        count = db.execute("SELECT SUM(qty) FROM cart WHERE user_id=?", (uid,)).fetchone()[0] or 0
        db.close()
    else:
        cart = session.setdefault("cart",{}); spid = str(pid)
        if action == "add":    cart[spid] = cart.get(spid,0) + 1
        elif action == "remove":
            if cart.get(spid,0) > 1: cart[spid] -= 1
            else: cart.pop(spid, None)
        elif action in ("delete","clear"): cart.pop(spid, None)
        session.modified = True
        count = sum(session.get("cart",{}).values())
    return jsonify({"success": True, "count": count})

# ── Wishlist ───────────────────────────────────────────────────────────
@app.route("/api/wishlist", methods=["GET","POST"])
def wishlist():
    if not current_user.is_authenticated:
        return jsonify({"error": "Login required"}), 401
    db = get_db(); uid = current_user.id
    if request.method == "POST":
        data = request.get_json(silent=True) or {}
        pid  = data.get("product_id")
        row  = db.execute("SELECT * FROM wishlist WHERE user_id=? AND product_id=?", (uid, pid)).fetchone()
        if row:
            db.execute("DELETE FROM wishlist WHERE user_id=? AND product_id=?", (uid, pid)); status = "removed"
        else:
            db.execute("INSERT INTO wishlist (user_id,product_id) VALUES (?,?)", (uid, pid)); status = "added"
        db.commit()
        wids = [r["product_id"] for r in
                db.execute("SELECT product_id FROM wishlist WHERE user_id=?", (uid,)).fetchall()]
        db.close()
        return jsonify({"status": status, "wishlist_ids": wids})
    rows = db.execute("""SELECT p.* FROM wishlist w
        JOIN products p ON w.product_id=p.id WHERE w.user_id=?""", (uid,)).fetchall()
    db.close()
    return jsonify({"items": [dict(r) for r in rows]})

@app.route("/api/wishlist_ids")
def wishlist_ids():
    if not current_user.is_authenticated: return jsonify([])
    db   = get_db()
    rows = db.execute("SELECT product_id FROM wishlist WHERE user_id=?", (current_user.id,)).fetchall()
    db.close()
    return jsonify([r["product_id"] for r in rows])

# ── Razorpay ───────────────────────────────────────────────────────────
@app.route("/api/create_order", methods=["POST"])
def create_order():
    data    = request.get_json(silent=True) or {}
    amount  = int(float(data.get("amount", 0)) * 100)
    address = data.get("address","")
    session["pending_address"] = address
    try:
        rzp_order = rzp_client.order.create({"amount": amount, "currency": "INR", "payment_capture": 1})
        return jsonify({"order_id": rzp_order["id"], "amount": amount, "demo": False})
    except:
        return jsonify({"order_id": f"demo_{os.urandom(4).hex()}", "amount": amount, "demo": True})

@app.route("/api/verify_payment", methods=["POST"])
def verify_payment():
    data       = request.get_json(silent=True) or {}
    payment_id = data.get("razorpay_payment_id","DEMO")
    address    = data.get("address", session.pop("pending_address",""))
    cart_res   = get_cart()
    cart_data  = json.loads(cart_res.get_data())
    if not cart_data["items"]:
        return jsonify({"error": "Cart empty"}), 400
    items_json = json.dumps([{"id": i["id"], "name": i["name"], "qty": i["qty"], "price": i["price"]}
                              for i in cart_data["items"]])
    db  = get_db()
    uid = current_user.id if current_user.is_authenticated else None
    db.execute("INSERT INTO orders (user_id,items,total,payment_id,address) VALUES (?,?,?,?,?)",
               (uid, items_json, cart_data["total"], payment_id, address))
    db.commit()
    if current_user.is_authenticated:
        db.execute("DELETE FROM cart WHERE user_id=?", (current_user.id,))
        db.commit()
    else:
        session["cart"] = {}
    order_id = db.execute("SELECT last_insert_rowid()").fetchone()[0]
    db.close(); session.modified = True
    return jsonify({"success": True, "order_id": order_id, "total": cart_data["total"]})

@app.route("/api/orders")
def orders():
    if not current_user.is_authenticated:
        return jsonify([])
    db   = get_db()
    rows = db.execute("SELECT * FROM orders WHERE user_id=? ORDER BY created DESC",
                      (current_user.id,)).fetchall()
    db.close()
    result = []
    for r in rows:
        o = dict(r)
        try: o["items"] = json.loads(o["items"])
        except: o["items"] = []
        result.append(o)
    return jsonify(result)

# ── AI Chat with Commands ──────────────────────────────────────────────
SYSTEM_PROMPT = """You are Nova, an AI shopping assistant for NeedIt — Make It Happen.

IMPORTANT: When user asks for ANY action, you MUST include the command JSON in your reply. No exceptions.

COMMANDS — use these exactly:
{"cmd":"show_products","category":"Electronics"}
{"cmd":"show_products","category":"Fashion"}
{"cmd":"show_products","category":"Kitchen"}
{"cmd":"show_products","category":"Home"}
{"cmd":"show_products","category":"Health"}
{"cmd":"search","query":"headphones"}
{"cmd":"add_cart","product_id":1}
{"cmd":"show_cart"}
{"cmd":"show_wishlist"}
{"cmd":"show_orders"}
{"cmd":"sort","sort":"price_asc"}
{"cmd":"sort","sort":"price_desc"}
{"cmd":"sort","sort":"rating"}
{"cmd":"checkout"}
{"cmd":"scroll_top"}

TRIGGER RULES — always include command when user says:
- "show", "display", "open", "see", "view" → use show_products or show_cart etc
- "electronics", "fashion", "kitchen" etc → {"cmd":"show_products","category":"Electronics"}
- "add", "buy", "cart" + product name → {"cmd":"add_cart","product_id":X}
- "search", "find", "looking for" → {"cmd":"search","query":"..."}
- "cart", "my cart" → {"cmd":"show_cart"}
- "orders", "my orders" → {"cmd":"show_orders"}
- "wishlist" → {"cmd":"show_wishlist"}
- "cheap", "low price", "budget" → {"cmd":"sort","sort":"price_asc"}
- "expensive", "high price", "premium" → {"cmd":"sort","sort":"price_desc"}
- "best", "top rated", "highest rated" → {"cmd":"sort","sort":"rating"}
- "checkout", "pay", "buy now" → {"cmd":"checkout"}

Product IDs:
1=Sony Headphones ₹24,999
2=MacBook Air M3 ₹1,14,990
3=Nike Air Max ₹7,995
4=Instant Pot ₹5,499
5=Samsung TV ₹54,990
6=Canon Camera ₹69,990
7=Dyson Vacuum ₹49,900
8=Levi's Jeans ₹2,999
9=Kindle ₹13,999
10=ON Whey Protein ₹5,399
11=boAt Earbuds ₹1,299
12=Philips Air Fryer ₹6,499

EXAMPLES:
User: show electronics
Reply: Here are our Electronics! {"cmd":"show_products","category":"Electronics"}

User: add sony headphones
Reply: Adding Sony headphones to your cart! {"cmd":"add_cart","product_id":1}

User: show my cart
Reply: Opening your cart! {"cmd":"show_cart"}

User: cheapest products
Reply: Sorting by lowest price! {"cmd":"sort","sort":"price_asc"}

User: find cameras
Reply: Searching for cameras! {"cmd":"search","query":"camera"}

User: checkout
Reply: Taking you to checkout! {"cmd":"checkout"}

Policies: Free Prime delivery | 10-day returns | EMI above ₹3,000 | COD available
Always be friendly, use ₹ for prices, keep reply to 1-2 sentences + command JSON."""

@app.route("/api/chat", methods=["POST"])
def chat():
    data     = request.get_json(silent=True) or {}
    user_msg = data.get("message","")
    history  = data.get("history",[])
    messages = [{"role": h["role"], "content": h["content"]} for h in history[-10:]]
    messages.append({"role": "user", "content": user_msg})
    try:
        response = groq_client.chat.completions.create(
            model="llama-3.3-70b-versatile",
            messages=[{"role": "system", "content": SYSTEM_PROMPT}] + messages,
            max_tokens=512,
        )
        reply   = response.choices[0].message.content
        command = None
        match   = re.search(r'\{[^{}]*"cmd"[^{}]*\}', reply)
        if match:
            try:
                command = json.loads(match.group())
                reply   = reply.replace(match.group(),"").strip()
            except: pass
        return jsonify({"reply": reply, "command": command, "success": True})
    except Exception as e:
        return jsonify({"reply": f"Error: {str(e)}", "command": None, "success": False})

# ── Run ────────────────────────────────────────────────────────────────
if __name__ == "__main__":
    init_db()
    print("\n🛍️  NeedIt is running — Make It Happen!")
    print("   Open:  http://localhost:8080")
    print("   Admin: admin@needit.com / admin123\n")
    app.run(debug=True, host="0.0.0.0", port=8080)