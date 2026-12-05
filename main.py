import os
from telegram import InlineKeyboardButton, InlineKeyboardMarkup, Update
from telegram.ext import Application, CommandHandler, CallbackQueryHandler, ContextTypes

TOKEN = os.getenv("BOT_TOKEN") or os.getenv("TOKEN") or "YOUR_TOKEN"

# Features import - ek fail hua to bot band nahi hoga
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
    from features.【entity-icai¦canonical_name=ICAI】 import handle_icai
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
        [InlineKeyboardButton("🏛️ 【entity-ICAI¦canonical_name=ICAI】 Updates", callback_data="【entity-icai¦canonical_name=ICAI】"), InlineKeyboardButton("📞 Contact", callback_data="contact")],
        [InlineKeyboardButton("📝 Mock Test", callback_data="mock"), InlineKeyboardButton("📄 PYQ", callback_data="pyq")],
        [InlineKeyboardButton("⭐ Important Ques", callback_data="imp"), InlineKeyboardButton("📈 Study Growth", callback_data="study_growth")],
    ])

async def start(update: Update, context: ContextTypes.DEFAULT_TYPE):
    await update.message.reply_text("🌟 Welcome to CA Buddy Bot! 🌟\nChoose your power!", reply_markup=main_kb())

async def btn(update: Update, context: ContextTypes.DEFAULT_TYPE):
    q = update.callback_query
    await q.answer()
    d = q.data
    m = {"timetable": handle_timetable, "syllabus": handle_syllabus, "revision": handle_revision, "daily_target": handle_daily_target, "pomodoro": handle_pomodoro, "formula": handle_formula, "flashcards": handle_flashcards, "progress": handle_progress, "leaderboard": handle_leaderboard, "notes": handle_notes, "icai": handle_icai, "contact": handle_contact, "mock": handle_mock, "pyq": handle_pyq, "imp": handle_imp, "study_growth": handle_study_growth}
    if d == "main":
        await q.edit_message_text("🎯 Main Menu", reply_markup=main_kb())
        return
    fn = m.get(d)
    if fn:
        await fn(q, context)
    else:
        await q.edit_message_text("Ye feature abhi ready ho raha hai...", reply_markup=InlineKeyboardMarkup([[InlineKeyboardButton("⬅️ Back", callback_data="main")]]))

def main():
    app = Application.builder().token(TOKEN).build()
    app.add_handler(CommandHandler("start", start))
    app.add_handler(CallbackQueryHandler(btn))
    print("OLD BOT MODULAR RUNNING")
    app.run_polling()

if __name__ == "__main__":
    main()
