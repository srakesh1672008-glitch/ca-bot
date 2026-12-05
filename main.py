import os, threading
from http.server import HTTPServer, BaseHTTPRequestHandler
from telegram import InlineKeyboardButton, InlineKeyboardMarkup, Update
from telegram.ext import Application, CommandHandler, CallbackQueryHandler, ContextTypes

TOKEN = os.getenv("BOT_TOKEN") or os.getenv("TOKEN")

class H(BaseHTTPRequestHandler):
    def do_GET(self):
        self.send_response(200); self.end_headers(); self.wfile.write(b"CA Bot Live")
    def log_message(self, *a): pass

def run_web():
    HTTPServer(("0.0.0.0", int(os.environ.get("PORT", 10000))), H).serve_forever()
threading.Thread(target=run_web, daemon=True).start()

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
    back = InlineKeyboardMarkup([[InlineKeyboardButton("⬅️ Back", callback_data="main")]])
    if d == "main":
        await q.message.reply_text("🎯 Main Menu", reply_markup=main_kb()); return

    if d == "timetable":
        txt = "📅 **Time Table**\n\n**6H Plan:** 2H Theory + 3H Practical + 1H Revision\n**8H Plan:** 3H Theory + 4H Practical + 1H Revision\n**10H Plan:** 4H Theory + 5H Practical + 1H Revision"
        kb = InlineKeyboardMarkup([[InlineKeyboardButton("6H Set", callback_data="tt_6")],[InlineKeyboardButton("8H Set", callback_data="tt_8")],[InlineKeyboardButton("10H Set", callback_data="tt_10")],[InlineKeyboardButton("⬅️ Back", callback_data="main")]])
        await q.message.reply_text(txt, reply_markup=kb, parse_mode="Markdown"); return
    if d.startswith("tt_"):
        await q.message.reply_text(f"✅ {d} Set ho gaya!", reply_markup=back); return

    if d == "syllabus":
        await q.message.reply_text("📚 **Syllabus Tracker**\n\nInter: Adv Acc, Law, Tax, Costing, Audit, FM-SM", reply_markup=back, parse_mode="Markdown"); return
    if d == "revision":
        await q.message.reply_text("🔄 **Revision**\n\n1 Day, 7 Days, 30 Days rule se revise karo.", reply_markup=back, parse_mode="Markdown"); return
    if d == "daily_target":
        await q.message.reply_text("🎯 **Daily Target**\n\n3 Chapters + 50 MCQs + 1 Revision", reply_markup=back, parse_mode="Markdown"); return
    if d == "pomodoro":
        await q.message.reply_text("🍅 **Pomodoro**\n\n25 min focus, 5 min break. 8 sessions = 200 mins", reply_markup=back, parse_mode="Markdown"); return
    if d == "formula":
        await q.message.reply_text("📖 **Formula Sheets**\n\nAccounting, Tax, Costing, FM ke formulas", reply_markup=back, parse_mode="Markdown"); return
    if d == "flashcards":
        await q.message.reply_text("🃏 **Flashcards**\n\nQ: IGST kab? A: Inter-State pe.", reply_markup=back, parse_mode="Markdown"); return
    if d == "progress":
        await q.message.reply_text("📊 **Progress Report**\n\nSessions: 0, Focus: 0 mins", reply_markup=back, parse_mode="Markdown"); return
    if d == "leaderboard":
        await q.message.reply_text("🏆 **Leaderboard**\n\nTop pe aana hai? Roz padho!", reply_markup=back, parse_mode="Markdown"); return
    if d == "notes":
        await q.message.reply_text("📂 **Notes Vault**\n\nSaare notes yaha milenge.", reply_markup=back, parse_mode="Markdown"); return
    if d == "icai":
        await q.message.reply_text("🏛️ **ICAI Updates**\n\nLatest exam updates ICAI site pe.", reply_markup=back, parse_mode="Markdown"); return
    if d == "contact":
        kb = InlineKeyboardMarkup([[InlineKeyboardButton("📸 Instagram", url="https://www.instagram.com/rakeshsharma_100")],[InlineKeyboardButton("⬅️ Back", callback_data="main")]])
        await q.message.reply_text("📞 **Contact Rakesh Sharma**", reply_markup=kb, parse_mode="Markdown"); return
    if d == "mock":
        await q.message.reply_text("📝 **Mock Test**\n\nJald aa raha hai!", reply_markup=back, parse_mode="Markdown"); return
    if d == "pyq":
        await q.message.reply_text("📄 **PYQ Papers**\n\nPichle 5 saal ke papers", reply_markup=back, parse_mode="Markdown"); return
    if d == "imp":
        await q.message.reply_text("⭐ **Important Ques**\n\nMost repeated questions", reply_markup=back, parse_mode="Markdown"); return
    if d == "growth":
        await q.message.reply_text("📈 **Study Growth**\n\nRoz 1% better bano!", reply_markup=back, parse_mode="Markdown"); return

def main():
    app = Application.builder().token(TOKEN).build()
    app.add_handler(CommandHandler("start", start))
    app.add_handler(CallbackQueryHandler(btn))
    print("BOT RUNNING FULL 16 BUTTONS")
    app.run_polling(drop_pending_updates=True)

if __name__ == "__main__":
    main()
