import requests
from telegram import Update
from telegram.ext import ApplicationBuilder, CommandHandler, MessageHandler, filters, ContextTypes

# TOKEN va API KEY ni shu yerga yozing
TELEGRAM_TOKEN = "8622425808:AAF3CxuCIQ50SLIpTiRta8KeI_YIOpTDmo0"
WEATHER_API_KEY = "c9ed2f3503f1f45119670ceaa04a3b40"

async def start(update: Update, context: ContextTypes.DEFAULT_TYPE):
    await update.message.reply_text(
        "🌤 Salom!\nShahar nomini yuboring, men sizga ob-havo ma'lumotini beraman."
    )

async def get_weather(update: Update, context: ContextTypes.DEFAULT_TYPE):
    city = update.message.text
    url = f"http://api.openweathermap.org/data/2.5/weather?q={city}&appid={WEATHER_API_KEY}&units=metric&lang=uz"
    
    response = requests.get(url)
    data = response.json()

    if data.get("cod") != 200:
        await update.message.reply_text("❌ Shahar topilmadi. Qayta urinib ko‘ring.")
        return

    temp = data["main"]["temp"]
    feels_like = data["main"]["feels_like"]
    humidity = data["main"]["humidity"]
    description = data["weather"][0]["description"]

    weather_text = (
        f"🌍 Shahar: {city}\n"
        f"🌡 Harorat: {temp}°C\n"
        f"🤗 His qilinishi: {feels_like}°C\n"
        f"💧 Namlik: {humidity}%\n"
        f"☁ Holat: {description}"
    )

    await update.message.reply_text(weather_text)

app = ApplicationBuilder().token(TELEGRAM_TOKEN).build()

app.add_handler(CommandHandler("start", start))
app.add_handler(MessageHandler(filters.TEXT & ~filters.COMMAND, get_weather))

print("Bot ishga tushdi...")
app.run_polling()