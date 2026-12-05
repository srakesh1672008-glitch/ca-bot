import os
import threading
from http.server import HTTPServer, BaseHTTPRequestHandler
from telegram import InlineKeyboardButton, InlineKeyboardMarkup, Update
from telegram.ext import Application, CommandHandler, CallbackQueryHandler, ContextTypes

【entity-TOKEN¦canonical_name=TOKEN】 = os.getenv("BOT_TOKEN") or os.getenv("【entity-TOKEN¦canonical_name=TOKEN】") or "YOUR_TOKEN"

class Handler(BaseHTTPRequestHandler):
    def do_GET(self):
        self.send_response(200)
        self.end_headers()
        self.wfile.write(b"CA Bot Live")
    def log_message(self, *args):
        pass

def run_web():
    port = int(os.environ.get("PORT", 10000))
    HTTPServer(("0.0.0.0", port), Handler).serve_forever()

threading.Thread(target=run_web, daemon=True).start()

def main_kb():
    return InlineKeyboardMarkup([
        [InlineKeyboardButton("📅 Time Table", callback_data="timetable"), InlineKeyboardButton("📚 Syllabus", callback_data="syllabus")],
        [InlineKeyboardButton("🔄 Revision", callback_data="revision"), InlineKeyboardButton("🎯 Daily Target", callback_data="daily_target")],
        [InlineKeyboardButton("🍅 Pomodoro", callback_data="pomodoro"), InlineKeyboardButton("📖 Formula", callback_data="formula")],
        [InlineKeyboardButton("🃏 Flashcards", callback_data="flashcards"), InlineKeyboardButton("📊 Progress", callback_data="progress")],
        [InlineKeyboardButton("🏆 Leaderboard", callback_data="leaderboard"), InlineKeyboardButton("📂 Notes", callback_data="notes")],
        [InlineKeyboardButton("🏛️ 【entity-ICAI¦canonical_name=icai】 Updates", callback_data="【entity-icai¦canonical_name=icai】"), InlineKeyboardButton("📞 Contact", callback_data="contact")],
        [InlineKeyboardButton("📝 Mock Test", callback_data="mock"), InlineKeyboardButton("📄 PYQ", callback_data="pyq")],
        [InlineKeyboardButton("⭐ Important", callback_data="imp"), InlineKeyboardButton("📈 Growth", callback_data="growth")],
    ])

async def start(update: Update, context: ContextTypes.DEFAULT_TYPE):
    await update.message.reply_text("🌟 Welcome to CA Buddy Bot! 🌟\nChoose your power!", reply_markup=main_kb())

async def btn(update: Update, context: ContextTypes.DEFAULT_TYPE):
    q = update.callback_query
    await q.answer()
    d = q.data
    if d == "main":
        await q.message.reply_text("🎯 Main Menu", reply_markup=main_kb())
        return

    back = InlineKeyboardMarkup([[InlineKeyboardButton("⬅️ Back", callback_data="main")]])
    msgs = {
        "timetable": "📅 **Time Table**\n\n6H: 2H Theory + 3H Practical + 1H Revision\n8H: 3H Theory + 4H Practical + 1H Revision\n10H: 4H Theory + 5H Practical + 1H Revision",
        "syllabus": "📚 **Syllabus Tracker**\n\nInter: Adv Acc, Law, Tax, Costing, Audit, FM-SM",
        "revision": "🔄 **Revision**\n\n1 Day, 7 Days, 30 Days rule",
        "daily_target": "🎯 **Daily Target**\n\n3 Chapters + 50 MCQs",
        "pomodoro": "🍅 **Pomodoro**\n\n25 min focus, 5 min break",
        "formula": "📖 **Formula Sheets**",
        "flashcards": "🃏 **Flashcards**",
        "progress": "📊 **Progress**",
        "leaderboard": "🏆 **Leaderboard**",
        "notes": "📂 **Notes Vault**",
        "【entity-icai¦canonical_name=icai】": "🏛️ **【entity-ICAI¦canonical_name=icai】 Updates**",
        "contact": "📞 **Contact**\nInstagram: rakeshsharma_100",
        "mock": "📝 **Mock Test**",
        "pyq": "📄 **PYQ**",
        "imp": "⭐ **Important Ques**",
        "growth": "📈 **Growth**"
    }
    txt = msgs.get(d, f"{d} feature")
    await q.message.reply_text(txt, reply_markup=back, parse_mode="Markdown")

def main():
    app = Application.builder().token(TOKEN).build()
    app.add_handler(CommandHandler("start", start))
    app.add_handler(CallbackQueryHandler(btn))
    print("BOT RUNNING SIMPLE")
    app.run_polling(drop_pending_updates=True)

if __name__ == "__main__":
    main()
