import asyncio
import logging
import aiosqlite
from aiogram import Bot, Dispatcher, types, F
from aiogram.types import ReplyKeyboardMarkup, KeyboardButton, InlineKeyboardMarkup, InlineKeyboardButton
from aiogram.filters import Command
from aiogram.fsm.context import FSMContext
from aiogram.fsm.state import State, StatesGroup
from aiogram.fsm.storage.memory import MemoryStorage

TOKEN = "8477647073:AAGCbaSpsdn6IhD80DgB1uogBstMwAKkaRo"

logging.basicConfig(level=logging.INFO)

bot = Bot(token=TOKEN)
dp = Dispatcher(storage=MemoryStorage())


# ----------- DATABASE -----------
async def init_db():
    async with aiosqlite.connect("foodbot.db") as db:
        await db.execute("""
        CREATE TABLE IF NOT EXISTS products(
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT,
            price INTEGER
        )
        """)
        await db.execute("""
        CREATE TABLE IF NOT EXISTS orders(
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            user_id INTEGER,
            product TEXT,
            total INTEGER,
            address TEXT,
            status TEXT
        )
        """)
        await db.commit()

        # Demo mahsulotlar
        await db.execute("INSERT OR IGNORE INTO products(id,name,price) VALUES (1,'Burger',25000)")
        await db.execute("INSERT OR IGNORE INTO products(id,name,price) VALUES (2,'Lavash',30000)")
        await db.execute("INSERT OR IGNORE INTO products(id,name,price) VALUES (3,'Cola',10000)")
        await db.commit()


# ----------- STATES -----------
class OrderState(StatesGroup):
    address = State()


# ----------- START -----------
@dp.message(Command("start"))
async def start_handler(message: types.Message):
    kb = ReplyKeyboardMarkup(
        keyboard=[
            [KeyboardButton(text="🍽 Menyu")],
            [KeyboardButton(text="🛒 Savatcha")]
        ],
        resize_keyboard=True
    )
    await message.answer("Xush kelibsiz! Ovqat buyurtma botiga 👋", reply_markup=kb)


# ----------- MENU -----------
@dp.message(F.text == "🍽 Menyu")
async def menu_handler(message: types.Message):
    async with aiosqlite.connect("foodbot.db") as db:
        cursor = await db.execute("SELECT * FROM products")
        products = await cursor.fetchall()

    kb = InlineKeyboardMarkup(inline_keyboard=[
        [InlineKeyboardButton(text=f"{p[1]} - {p[2]} so'm", callback_data=f"buy_{p[0]}")]
        for p in products
    ])

    await message.answer("Menyuni tanlang:", reply_markup=kb)


# ----------- BUY -----------
user_cart = {}

@dp.callback_query(F.data.startswith("buy_"))
async def buy_handler(callback: types.CallbackQuery):
    product_id = int(callback.data.split("_")[1])

    async with aiosqlite.connect("foodbot.db") as db:
        cursor = await db.execute("SELECT name, price FROM products WHERE id=?", (product_id,))
        product = await cursor.fetchone()

    if callback.from_user.id not in user_cart:
        user_cart[callback.from_user.id] = []

    user_cart[callback.from_user.id].append(product)

    await callback.answer("Savatchaga qo‘shildi ✅")


# ----------- CART -----------
@dp.message(F.text == "🛒 Savatcha")
async def cart_handler(message: types.Message):
    cart = user_cart.get(message.from_user.id, [])

    if not cart:
        await message.answer("Savatcha bo‘sh ❌")
        return

    total = sum(item[1] for item in cart)
    text = "\n".join([f"{item[0]} - {item[1]} so'm" for item in cart])
    text += f"\n\nJami: {total} so'm"

    kb = ReplyKeyboardMarkup(
        keyboard=[[KeyboardButton(text="📦 Buyurtma berish")]],
        resize_keyboard=True
    )

    await message.answer(text, reply_markup=kb)


# ----------- ORDER -----------
@dp.message(F.text == "📦 Buyurtma berish")
async def order_handler(message: types.Message, state: FSMContext):
    await message.answer("Manzilingizni kiriting:")
    await state.set_state(OrderState.address)


@dp.message(OrderState.address)
async def address_handler(message: types.Message, state: FSMContext):
    cart = user_cart.get(message.from_user.id, [])

    if not cart:
        await message.answer("Savatcha bo‘sh ❌")
        return

    total = sum(item[1] for item in cart)
    products = ", ".join([item[0] for item in cart])

    async with aiosqlite.connect("foodbot.db") as db:
        await db.execute(
            "INSERT INTO orders(user_id,product,total,address,status) VALUES (?,?,?,?,?)",
            (message.from_user.id, products, total, message.text, "Yangi")
        )
        await db.commit()

    user_cart[message.from_user.id] = []

    await message.answer("Buyurtmangiz qabul qilindi ✅")
    await state.clear()


# ----------- MAIN -----------
async def main():
    await init_db()
    await dp.start_polling(bot)


if __name__ == "__main__":
    asyncio.run(main())
