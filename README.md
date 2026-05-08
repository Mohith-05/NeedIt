# 🛍️ NeedIt — Make It Happen

Full Python/Flask e-commerce with SQLite, Auth, Razorpay, Image Upload & AI Commands.

## ⚡ Quick Start

### 1. Install
pip install flask flask-login razorpay groq werkzeug python-dotenv

### 2. Create .env file
Create a file called .env in the project root:
GROQ_API_KEY=your-groq-key-here
RAZORPAY_KEY_ID=your-razorpay-key-id
RAZORPAY_KEY_SECRET=your-razorpay-secret

### 3. Run
python app.py
Open http://localhost:8080

## 🔑 Get API Keys
- Groq (Free): console.groq.com
- Razorpay (Optional): razorpay.com

## 👤 Admin Login
- Email: admin@needit.com
- Password: admin123

## 🤖 Nova Voice Commands
Say "Nova" then:
- "show electronics"
- "add headphones to cart"
- "go to cart"
- "show my orders"
- "find cameras"

## 🛠️ Tech Stack
- Backend: Python + Flask
- Database: SQLite + Flask-Login
- AI Chat: Groq LLaMA 3.3
- Voice: Web Speech API
- Payments: Razorpay

## ⚠️ Important
Never commit your .env file.
API keys must be set in .env only.