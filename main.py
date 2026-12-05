import os, threading
from http.server import HTTPServer, BaseHTTPRequestHandler
from telegram import InlineKeyboardButton, InlineKeyboardMarkup, Update
from telegram.ext import Application, CommandHandler, CallbackQueryHandler, ContextTypes

TOKEN = os.getenv("BOT_TOKEN") or os.getenv("TOKEN") or "YOUR_TOKEN"

class Handler(BaseHTTPRequestHandler):
    def do_GET(self): self.send_response(200); self.end_headers(); self.wfile.write(b"CA Bot Live")
    def log_message(self, *args): pass

def run_web():
    HTTPServer(("0.0.0.0", int(os.environ.get("PORT", 10000))), Handler).serve_forever()
threading.Thread(target=run_web, daemon=True).start()

# --- Alag-alag features import ---
try: from features.timetable import handle_timetable
except: handle_timetable = None
try: from features.syllabus import handle_syllabus
except: handle_syllabus = None
try: from features.revision import handle_revision
except: handle_revision = None
try: from features.daily_target import handle_daily_target
except: handle_daily_target = None
try: from features.pomodoro import handle_pomodoro
except: handle_pomodoro = None
try: from features.formula import handle_formula
except: handle_formula = None
try: from features.flashcards import handle_flashcards
except: handle_flashcards = None
try: from features.progress import handle_progress
except: handle_progress = None
try: from features.leaderboard import handle_leaderboard
except: handle_leaderboard = None
try: from features.notes import handle_notes
except: handle_notes = None
try: from features.【entity-icai¦canonical_name=ICAI】 import handle_icai
except: handle_icai = None
try: from features.contact import handle_contact
except: handle_contact = None
try: from features.mock import handle_mock
except: handle_mock = None
try: from features.pyq import handle_pyq
except: handle_pyq = None
try: from features.imp import handle_imp
except: handle_imp = None
try: from features.growth import handle_growth
except: handle_growth = None

def main_kb():
    return InlineKeyboardMarkup([
        [InlineKeyboardButton("📅 Time Table", callback_data="timetable"), InlineKeyboardButton("📚 Syllabus", callback_data="syllabus")],
        [InlineKeyboardButton("🔄 Revision", callback_data="revision"), InlineKeyboardButton("🎯 Daily Target", callback_data="daily_target")],
        [InlineKeyboardButton("🍅 Pomodoro", callback_data="pomodoro"), InlineKeyboardButton("📖 Formula", callback_data="formula")],
        [InlineKeyboardButton("🃏 Flashcards", callback_data="flashcards"), InlineKeyboardButton("📊 Progress", callback_data="progress")],
        [InlineKeyboardButton("🏆 Leaderboard", callback_data="leaderboard"), InlineKeyboardButton("📂 Notes", callback_data="notes")],
        [InlineKeyboardButton("🏛️ 【entity-ICAI¦canonical_name=ICAI】 Updates", callback_data="【entity-icai¦canonical_name=ICAI】"), InlineKeyboardButton("📞 Contact", callback_data="contact")],
        [InlineKeyboardButton("📝 Mock Test", callback_data="mock"), InlineKeyboardButton("📄 PYQ", callback_data="pyq")],
        [InlineKeyboardButton("⭐ Important", callback_data="imp"), InlineKeyboardButton("📈 Growth", callback_data="growth")],
    ])

async def start(update: Update, context: ContextTypes.DEFAULT_TYPE):
    await update.message.reply_text("🌟 Welcome to CA Buddy Bot! 🌟\nChoose your power!", reply_markup=main_kb())

async def btn(update: Update, context: ContextTypes.DEFAULT_TYPE):
    q = update.callback_query; await q.answer(); d = q.data
    if d == "main":
        await q.message.reply_text("🎯 Main Menu", reply_markup=main_kb()); return
    mp = {"timetable": handle_timetable, "syllabus": handle_syllabus, "revision": handle_revision, "daily_target": handle_daily_target, "pomodoro": handle_pomodoro, "formula": handle_formula, "flashcards": handle_flashcards, "progress": handle_progress, "leaderboard": handle_leaderboard, "notes": handle_notes, "【entity-icai¦canonical_name=ICAI】": handle_icai, "contact": handle_contact, "mock": handle_mock, "pyq": handle_pyq, "imp": handle_imp, "growth": handle_growth}
    fn = mp.get(d)
    if fn:
        try: await fn(q, context)
        except Exception as e: print(f"Error {d}: {e}"); await q.message.reply_text("⚠️ Is feature me error hai, baad me fix karta hu.", reply_markup=InlineKeyboardMarkup([[InlineKeyboardButton("⬅️ Back", callback_data="main")]]))
    else:
        await q.message.reply_text(f"⏳ {d} feature ka file abhi banana baki hai. `features/{d}.py` bana de.", reply_markup=InlineKeyboardMarkup([[InlineKeyboardButton("⬅️ Back", callback_data="main")]]))

def main():
    app = Application.builder().token(TOKEN).build()
    app.add_handler(CommandHandler("start", start))
    app.add_handler(CallbackQueryHandler(btn))
    print("MODULAR BOT RUNNING")
    app.run_polling(drop_pending_updates=True)

if __name__ == "__main__":
    main()
