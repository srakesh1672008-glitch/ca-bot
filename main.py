import os
import threading
from http.server import HTTPServer, BaseHTTPRequestHandler
from telegram import InlineKeyboardButton, InlineKeyboardMarkup, Update
from telegram.ext import Application, CommandHandler, CallbackQueryHandler, ContextTypes

TOKEN = os.getenv("BOT_TOKEN") or os.getenv("TOKEN") or "YOUR_TOKEN"

# --- Render ko khush karne ke liye ek chhota web server (port fix) ---
class Handler(BaseHTTPRequestHandler):
    def do_GET(self):
        self.send_response(200)
        self.end_headers()
        self.wfile.write(b"CA Bot is Running!")
    def log_message(self, *args): pass

def run_web():
    port = int(os.environ.get("PORT", 10000))
    HTTPServer(("0.0.0.0", port), Handler).serve_forever()

threading.Thread(target=run_web, daemon=True).start()

# --- Features (try/except se bot band nahi hoga) ---
try:
    from features.timetable import handle_timetable
except: handle_timetable = None
try:
    from features.syllabus import handle_syllabus
except: handle_syllabus = None
try:
    from features.revision import handle_revision
except: handle_revision = None
try:
    from features.daily_target import handle_daily_target
except: handle_daily_target = None
try:
    from features.pomodoro import handle_pomodoro
except: handle_pomodoro = None
try:
    from features.formula import handle_formula
except: handle_formula = None
try:
    from features.flashcards import handle_flashcards
except: handle_flashcards = None
try:
    from features.progress import handle_progress
except: handle_progress = None
try:
    from features.leaderboard import handle_leaderboard
except: handle_leaderboard = None
try:
    from features.notes import handle_notes
except: handle_notes = None
try:
    from features.icai import handle_icai
except: handle_icai = None
try:
    from features.contact import handle_contact
except: handle_contact = None
try:
    from features.mock import handle_mock
except: handle_mock = None
try:
    from features.pyq import handle_pyq
except: handle_pyq = None
try:
    from features.imp import handle_imp
except: handle_imp = None
try:
    from features.study_growth import handle_study_growth
except: handle_study_growth = None

def main_kb():
    return InlineKeyboardMarkup([
        [InlineKeyboardButton("📅 Time Table", callback_data="timetable"), InlineKeyboardButton("📚 Syllabus", callback_data="syllabus")],
        [InlineKeyboardButton("🔄 Revision", callback_data="revision"), InlineKeyboardButton("🎯 Daily Target", callback_data="daily_target")],
        [InlineKeyboardButton("🍅 Pomodoro", callback_data="pomodoro"), InlineKeyboardButton("📖 Formula", callback_data="formula")],
        [InlineKeyboardButton("🃏 Flashcards", callback_data="flashcards"), InlineKeyboardButton("📊 Progress", callback_data="progress")],
        [InlineKeyboardButton("🏆 Leaderboard", callback_data="leaderboard"), InlineKeyboardButton("📂 Notes", callback_data="notes")],
        [InlineKeyboardButton("🏛️ ICAI Updates", callback_data="icai"), InlineKeyboardButton("📞 Contact", callback_data="contact")],
        [InlineKeyboardButton("📝 Mock Test", callback_data="mock"), InlineKeyboardButton("📄 PYQ", callback_data="pyq")],
        [InlineKeyboardButton("⭐ Important Ques", callback_data="imp"), InlineKeyboardButton("📈 Study Growth", callback_data="study_growth")],
    ])

async def start(update: Update, context: ContextTypes.DEFAULT_TYPE):
    await update.message.reply_text("🌟 Welcome to CA Buddy Bot! 🌟\nChoose your power!", reply_markup=main_kb())

async def btn(update: Update, context: ContextTypes.DEFAULT_TYPE):
    q = update.callback_query
    await q.answer()
    d = q.data
    if d == "main":
        await q.edit_message_text("🎯 Main Menu", reply_markup=main_kb())
        return
    m = {"timetable": handle_timetable, "syllabus": handle_syllabus, "revision": handle_revision, "daily_target": handle_daily_target, "pomodoro": handle_pomodoro, "formula": handle_formula, "flashcards": handle_flashcards, "progress": handle_progress, "leaderboard": handle_leaderboard, "notes": handle_notes, "icai": handle_icai, "contact": handle_contact, "mock": handle_mock, "pyq": handle_pyq, "imp": handle_imp, "study_growth": handle_study_growth}
    fn = m.get(d)
    if fn:
        try: await fn(q, context)
        except Exception as e: print(f"Error in {d}: {e}")
    else:
        await q.edit_message_text("Ye feature ready ho raha hai...", reply_markup=InlineKeyboardMarkup([[InlineKeyboardButton("⬅️ Back", callback_data="main")]]))

async def error_handler(update, context):
    print(f"Error: {context.error}")

def main():
    app = Application.builder().token(TOKEN).build()
    app.add_error_handler(error_handler)
    app.add_handler(CommandHandler("start", start))
    app.add_handler(CallbackQueryHandler(btn))
    # Conflict fix - purane updates drop kar de
    print("OLD BOT MODULAR RUNNING - Conflict + Port Fixed")
    app.run_polling(drop_pending_updates=True, allowed_updates=Update.ALL_TYPES)

if __name__ == "__main__":
    main()
