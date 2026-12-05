import os, threading
from http.server import HTTPServer, BaseHTTPRequestHandler
from telegram import InlineKeyboardButton, InlineKeyboardMarkup, Update
from telegram.ext import Application, CommandHandler, CallbackQueryHandler, ContextTypes

TOKEN = os.getenv("BOT_TOKEN") or os.getenv("TOKEN") or "YOUR_TOKEN"

class Handler(BaseHTTPRequestHandler):
    def do_GET(self): self.send_response(200); self.end_headers(); self.wfile.write(b"CA Bot Live")
    def log_message(self, *a): pass

def run_web():
    HTTPServer(("0.0.0.0", int(os.environ.get("PORT", 10000))), Handler).serve_forever()
threading.Thread(target=run_web, daemon=True).start()

try:
    from features.timetable import handle_timetable
except Exception: handle_timetable = None
try:
    from features.syllabus import handle_syllabus
except Exception: handle_syllabus = None
try:
    from features.revision import handle_revision
except Exception: handle_revision = None
try:
    from features.daily_target import handle_daily_target
except Exception: handle_daily_target = None
try:
    from features.pomodoro import handle_pomodoro
except Exception: handle_pomodoro = None
try:
    from features.formula import handle_formula
except Exception: handle_formula = None
try:
    from features.flashcards import handle_flashcards
except Exception: handle_flashcards = None
try:
    from features.progress import handle_progress
except Exception: handle_progress = None
try:
    from features.leaderboard import handle_leaderboard
except Exception: handle_leaderboard = None
try:
    from features.notes import handle_notes
except Exception: handle_notes = None
try:
    from features.【entity-icai¦canonical_name=icai】 import handle_icai
except Exception: handle_icai = None
try:
    from features.contact import handle_contact
except Exception: handle_contact = None
try:
    from features.mock import handle_mock
except Exception: handle_mock = None
try:
    from features.pyq import handle_pyq
except Exception: handle_pyq = None
try:
    from features.imp import handle_imp
except Exception: handle_imp = None
try:
    from features.growth import handle_growth
except Exception: handle_growth = None

def main_kb():
    return InlineKeyboardMarkup([
        [InlineKeyboardButton("📅 Time Table", callback_data="timetable"), InlineKeyboardButton("📚 Syllabus", callback_data="syllabus")],
        [InlineKeyboardButton("🔄 Revision", callback_data="revision"), InlineKeyboardButton("🎯 Daily Target", callback_data="daily_target")],
        [InlineKeyboardButton("🍅 Pomodoro", callback_data="pomodoro"), InlineKeyboardButton("📖 Formula", callback_data="formula")],
        [InlineKeyboardButton("🃏 Flashcards", callback_data="flashcards"), InlineKeyboardButton("📊 Progress", callback_data="progress")],
        [InlineKeyboardButton("🏆 Leaderboard", callback_data="leaderboard"), InlineKeyboardButton("📂 Notes", callback_data="notes")],
        [InlineKeyboardButton("🏛️ ICAI Updates", callback_data="icai"), InlineKeyboardButton("📞 Contact", callback_data="contact")],
        [InlineKeyboardButton("📝 Mock Test", callback_data="mock"), InlineKeyboardButton("📄 PYQ", callback_data="pyq")],
        [InlineKeyboardButton("⭐ Important", callback_data="imp"), InlineKeyboardButton("📈 Growth", callback_data="growth")],
    ])

async def start(update: Update, context: ContextTypes.DEFAULT_TYPE):
    await update.message.reply_text("🌟 Welcome to CA Buddy Bot! 🌟\nChoose your power!", reply_markup=main_kb())

async def btn(update: Update, context: ContextTypes.DEFAULT_TYPE):
    q = update.callback_query; await q.answer(); d = q.data
    if d == "main":
        await q.message.reply_text("🎯 Main Menu", reply_markup=main_kb()); return
    mp = {"timetable": handle_timetable, "syllabus": handle_syllabus, "revision": handle_revision, "daily_target": handle_daily_target, "pomodoro": handle_pomodoro, "formula": handle_formula, "flashcards": handle_flashcards, "progress": handle_progress, "leaderboard": handle_leaderboard, "notes": handle_notes, "icai": handle_icai, "contact": handle_contact, "mock": handle_mock, "pyq": handle_pyq, "imp": handle_imp, "growth": handle_growth}
    fn = mp.get(d)
    if fn:
        try: await fn(q, context)
        except Exception as e: print(f"Error {d}: {e}")
    else:
        await q.message.reply_text(f"⏳ {d} ka file abhi baki hai. features/{d}.py bana de.", reply_markup=InlineKeyboardMarkup([[InlineKeyboardButton("⬅️ Back", callback_data="main")]]))

def main():
    app = Application.builder().token(TOKEN).build()
    app.add_handler(CommandHandler("start", start))
    app.add_handler(CallbackQueryHandler(btn))
    print("MODULAR BOT RUNNING")
    app.run_polling(drop_pending_updates=True)

if __name__ == "__main__":
    main()
