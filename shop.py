import sqlite3
from telegram import (
    Update, InlineKeyboardButton, InlineKeyboardMarkup,
    ReplyKeyboardMarkup, KeyboardButton
)
from telegram.ext import (
    ApplicationBuilder, CommandHandler, CallbackQueryHandler,
    MessageHandler, ContextTypes, filters
)

TOKEN = "8627280510:AAGuWBDxZGdAbSd-9dS5ySOuKDNG-ju1jv8"
ADMIN_ID = 1185383568

conn = sqlite3.connect("market.db", check_same_thread=False)
cursor = conn.cursor()

# ================= DATABASE =================
cursor.execute("""
CREATE TABLE IF NOT EXISTS categories (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    name TEXT
)
""")

cursor.execute("""
CREATE TABLE IF NOT EXISTS products (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    category_id INTEGER,
    name TEXT,
    price INTEGER
)
""")

cursor.execute("""
CREATE TABLE IF NOT EXISTS orders (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    user_id INTEGER,
    items TEXT,
    total INTEGER
)
""")

conn.commit()

# ================= CATEGORY DATA =================
categories = ["Telefonlar", "Noutbuklar", "Gadjetlar", "Uy Jihozlari"]

cursor.execute("SELECT COUNT(*) FROM categories")
if cursor.fetchone()[0] == 0:
    for cat in categories:
        cursor.execute("INSERT INTO categories (name) VALUES (?)", (cat,))
    conn.commit()

# ================= PRODUCT DATA (Amazon o‘rtacha $ narxlar) =================
cursor.execute("SELECT COUNT(*) FROM products")
if cursor.fetchone()[0] == 0:

    products = [
        # Telefonlar
        (1, "iPhone 15 Pro", 999),
        (1, "Samsung Galaxy S24", 899),
        (1, "Google Pixel 8", 699),
        
        # Noutbuklar
        (2, "MacBook Air M2", 1099),
        (2, "Dell XPS 13", 999),
        (2, "HP Pavilion 15", 749),

        # Gadjetlar
        (3, "AirPods Pro 2", 249),
        (3, "Apple Watch Series 9", 399),
        (3, "Sony WH-1000XM5", 349),

        # Uy jihozlari
        (4, "Air Fryer", 120),
        (4, "Robot Vacuum Cleaner", 299),
        (4, "Microwave Oven", 180),
    ]

    cursor.executemany(
        "INSERT INTO products (category_id,name,price) VALUES (?,?,?)",
        products
    )
    conn.commit()

# ================= START =================
async def start(update: Update, context: ContextTypes.DEFAULT_TYPE):
    context.user_data["cart"] = []
    keyboard = [[InlineKeyboardButton("🛍 Do‘kon", callback_data="categories")],
                [InlineKeyboardButton("🛒 Savatcha", callback_data="cart")]]
    await update.message.reply_text(
        "🛒 Mega Online Market Bot",
        reply_markup=InlineKeyboardMarkup(keyboard)
    )

# ================= SHOW CATEGORIES =================
async def show_categories(update: Update, context: ContextTypes.DEFAULT_TYPE):
    query = update.callback_query
    await query.answer()

    cursor.execute("SELECT * FROM categories")
    cats = cursor.fetchall()

    keyboard = [[InlineKeyboardButton(cat[1], callback_data=f"cat_{cat[0]}")] for cat in cats]
    await query.edit_message_text("📂 Kategoriyalar:", reply_markup=InlineKeyboardMarkup(keyboard))

# ================= SHOW PRODUCTS =================
async def show_products(update: Update, context: ContextTypes.DEFAULT_TYPE):
    query = update.callback_query
    await query.answer()

    cat_id = query.data.split("_")[1]
    cursor.execute("SELECT * FROM products WHERE category_id=?", (cat_id,))
    products = cursor.fetchall()

    keyboard = [[InlineKeyboardButton(f"{p[2]} - ${p[3]}", callback_data=f"add_{p[0]}")] for p in products]

    await query.edit_message_text("🛍 Mahsulotlar:", reply_markup=InlineKeyboardMarkup(keyboard))

# ================= ADD TO CART =================
async def add_to_cart(update: Update, context: ContextTypes.DEFAULT_TYPE):
    query = update.callback_query
    await query.answer()

    product_id = query.data.split("_")[1]
    cursor.execute("SELECT name,price FROM products WHERE id=?", (product_id,))
    product = cursor.fetchone()

    context.user_data["cart"].append(product)
    await query.answer("Savatchaga qo‘shildi ✅")

# ================= CART =================
async def show_cart(update: Update, context: ContextTypes.DEFAULT_TYPE):
    query = update.callback_query
    await query.answer()

    cart = context.user_data.get("cart", [])
    if not cart:
        await query.edit_message_text("Savatcha bo‘sh ❌")
        return

    text = "🛒 Savatcha:\n\n"
    total = 0
    for item in cart:
        text += f"{item[0]} - ${item[1]}\n"
        total += item[1]

    text += f"\n💰 Jami: ${total}"

    keyboard = [[InlineKeyboardButton("📦 Buyurtma berish", callback_data="checkout")]]

    await query.edit_message_text(text, reply_markup=InlineKeyboardMarkup(keyboard))

# ================= CHECKOUT =================
async def checkout(update: Update, context: ContextTypes.DEFAULT_TYPE):
    query = update.callback_query
    await query.answer()

    cart = context.user_data["cart"]
    total = sum(item[1] for item in cart)
    items = ", ".join(item[0] for item in cart)

    cursor.execute(
        "INSERT INTO orders (user_id,items,total) VALUES (?,?,?)",
        (query.from_user.id, items, total)
    )
    conn.commit()

    await query.edit_message_text("✅ Buyurtma qabul qilindi!")

    await context.bot.send_message(
        chat_id=ADMIN_ID,
        text=f"🛒 Yangi buyurtma:\n{items}\n💰 ${total}"
    )

    context.user_data["cart"] = []

# ================= MAIN =================
app = ApplicationBuilder().token(TOKEN).build()

app.add_handler(CommandHandler("start", start))
app.add_handler(CallbackQueryHandler(show_categories, pattern="categories"))
app.add_handler(CallbackQueryHandler(show_products, pattern="cat_"))
app.add_handler(CallbackQueryHandler(add_to_cart, pattern="add_"))
app.add_handler(CallbackQueryHandler(show_cart, pattern="cart"))
app.add_handler(CallbackQueryHandler(checkout, pattern="checkout"))

print("Bot ishga tushdi...")
app.run_polling()