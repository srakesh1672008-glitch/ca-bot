import os
import threading
import json
from datetime import datetime
from flask import Flask
from telegram import Update, InlineKeyboardButton, InlineKeyboardMarkup
from telegram.ext import Application, CommandHandler, CallbackQueryHandler, ContextTypes

TOKEN = os.getenv("TOKEN")

flask_app = Flask(__name__)
@flask_app.route('/')
def home(): return "CA with Rakesh - 18 Features Bot is LIVE"

def run_flask():
    port = int(os.environ.get("PORT", 10000))
    flask_app.run(host="0.0.0.0", port=port)

# ===== DATA STORAGE (simple in-memory) =====
user_data_store = {}
questions = [
    {"q": "AS-1 deals with?", "options": ["Disclosure of Accounting Policies", "Inventory", "Revenue", "Cash Flow"], "ans": 0, "sub": "Adv Accounts"},
    {"q": "Minimum members for private company?", "options": ["2", "7", "1", "5"], "ans": 0, "sub": "Law"},
    {"q": "Income Tax Act year?", "options": ["1961", "1956", "2013", "1932"], "ans": 0, "sub": "Tax"},
    {"q": "EOQ formula?", "options": ["√2AB/CS", "AB/CS", "√AB/CS", "2AB/CS"], "ans": 0, "sub": "Costing"},
]
while len(questions) < 100:
    questions.extend(questions[:4])
questions = questions[:100]

# ===== 18 FEATURES MENU =====
MAIN_MENU = [
    [("📝 Quiz (100 Q)", "quiz"), ("🗓️ Time Table", "timetable")],
    [("📈 Study Growth", "growth"), ("📚 Syllabus Tracker", "syllabus")],
    [("🔁 Revision Planner", "revision"), ("🎯 Daily Target", "target")],
    [("⏱️ Study Timer", "timer"), ("📑 Formula Sheets", "formula")],
    [("📝 Mock Test", "mock"), ("📄 PYQ Papers", "pyq")],
    [("⭐ Important Qs", "imp"), ("🃏 Flashcards", "flash")],
    [("📊 My Progress", "progress"), ("🏆 Leaderboard", "leaderboard")],
    [("📓 Notes Vault", "notes"), ("💡 Motivation", "motivation")],
    [("❓ Doubt Section", "doubt"), ("⏰ Reminder", "reminder")],
]



SUBJECTS = {
    "foundation": [
        ("📘 Accounts", "found_accounts"), 
        ("⚖️ Business Laws", "found_law"), 
        ("🔢 Business Maths", "found_maths"), 
        ("📊 Business Economics", "found_eco")
    ],
    "inter": [
        ("📗 Adv Accounting", "inter_advacc"),
        ("⚖️ Corporate Law", "inter_law"),
        ("💰 Taxation", "inter_tax"),
        ("📊 Costing", "inter_cost"),
        ("🔍 Audit & Ethics", "inter_audit"),
        ("💹 FM & SM", "inter_fmsm")
    ],
    "final": [
        ("📕 Financial Reporting", "final_fr"),
        ("💹 Advanced FM", "final_afm"),
        ("🔍 Advanced Audit", "final_audit"),
        ("💰 Direct Tax", "final_dt"),
        ("🧾 Indirect Tax (GST)", "final_idt"),
        ("🏢 IBS (Integrated)", "final_ibs")
    ]
}


def get_subject_keyboard(level):
    subs = SUBJECTS.get(level, SUBJECTS["inter"])
    kb = [[InlineKeyboardButton(name, callback_data=f"subject_{code}")] for name, code in subs]
    kb.append([InlineKeyboardButton("🔙 Back to Menu", callback_data="back_menu")])
    return InlineKeyboardMarkup(kb)


def get_main_menu_keyboard():
    keyboard = []
    for row in MAIN_MENU:
        keyboard.append([InlineKeyboardButton(text, callback_data=f"menu_{data}") for text, data in row])
    return InlineKeyboardMarkup(keyboard)

def get_user_data(user_id):
    if user_id not in user_data_store:
        user_data_store[user_id] = {"score":0, "q_index":0, "study_hours":[], "targets":[]}
    return user_data_store[user_id]

async def start(update: Update, context: ContextTypes.DEFAULT_TYPE):
    user = update.effective_user
    get_user_data(user.id)
    text = f"Namaste {user.first_name} 👋\n\n**CA with Rakesh Bot** me swagat hai!\n\nYahan 18 super features hai CA Inter ke liye. Kya karna chahte ho?\n\nNiche se koi bhi option chun lo 👇"
    await update.message.reply_text(text, reply_markup=get_main_menu_keyboard(), parse_mode="Markdown")

async def handle_menu(update: Update, context: ContextTypes.DEFAULT_TYPE):
    query = update.callback_query
    await query.answer()
    data = query.data
    user_id = query.from_user.id
    udata = get_user_data(user_id)

    if data == "menu_quiz":
        level = udata.get("level", "inter")
        text = f"📝 **{level.title()} Quiz**\n\nKaun sa subject ka quiz dena hai? 👇"
        await query.message.edit_text(text, reply_markup=get_subject_keyboard(level), parse_mode="Markdown")
        return

    if data.startswith("subject_"):
        # subject selected
        sub_code = data.replace("subject_", "")
        udata["current_subject"] = sub_code
        udata["q_index"] = 0
        udata["score"] = 0
        await send_quiz_question(query, user_id)
        return

    elif data == "menu_timetable":
        txt = "🗓️ **Time Table Maker**\n\nApna din batao:\n1. Kitne ghante padh sakte ho?\n2. Kaun se subjects weak hai?\n\nExample: `7 hours, Accounts weak`\n\nAbhi type karo, main time table bana dunga."
        await query.message.edit_text(txt, reply_markup=InlineKeyboardMarkup([[InlineKeyboardButton("🔙 Back to Menu", callback_data="back_menu")]]), parse_mode="Markdown")
        context.user_data["awaiting"] = "timetable"

    elif data == "menu_growth":
        hours = sum(udata.get("study_hours", []))
        txt = f"📈 **Your Study Growth**\n\nTotal Study: {hours} hrs\nQuiz Score: {udata.get('score',0)}/100\nQuestions Done: {udata.get('q_index',0)}\n\nRoz 2 hrs badhaoge to 30 din me 60 hrs extra!"
        await query.message.edit_text(txt, reply_markup=InlineKeyboardMarkup([[InlineKeyboardButton("🔙 Back", callback_data="back_menu")]]))

    elif data == "menu_syllabus":
        txt = "📚 **Syllabus Tracker**\n\nCA Inter Syllabus:\n✅ Advanced Accounting - 30%\n⬜ Corporate Law - 0%\n⬜ Taxation - 0%\n⬜ Costing - 0%\n\nKis subject ka tracker update karna hai?"
        await query.message.edit_text(txt, reply_markup=InlineKeyboardMarkup([[InlineKeyboardButton("🔙 Back", callback_data="back_menu")]]))

    elif data == "back_menu":
        level = udata.get("level","inter")
        await query.message.edit_text(f"Main Menu - {level.title()} Level 👇", reply_markup=get_main_menu_keyboard())

    else:
        feature_name = data.replace("menu_", "").title()
        txt = f"🚧 **{feature_name}** feature abhi ban raha hai!\n\nYe 18 me se hai, agle update me live ho jayega.\n\nFilhal aap Quiz, Time Table, Growth, Syllabus try karo."
        await query.message.edit_text(txt, reply_markup=InlineKeyboardMarkup([[InlineKeyboardButton("🔙 Back to Menu", callback_data="back_menu")]]))

async def send_quiz_question(query, user_id):
    udata = get_user_data(user_id)
    idx = udata["q_index"]
    if idx >= len(questions):
        await query.message.edit_text(f"🎉 Quiz Khatam! Score: {udata['score']}/100\n\n/ start dabao fir se khelne ke liye", reply_markup=InlineKeyboardMarkup([[InlineKeyboardButton("🔙 Menu", callback_data="back_menu")]]))
        return
    # Filter questions by subject if needed (for now all questions, later we will filter)
    # You can add subject-wise list later
    q = questions[idx]
    q["sub"] = udata.get("current_subject", "General")
    kb = [[InlineKeyboardButton(opt, callback_data=f"quiz_ans_{i}")] for i, opt in enumerate(q["options"])]
    kb.append([InlineKeyboardButton("🔙 Menu", callback_data="back_menu")])
    await query.message.edit_text(f"**{q['q']}** ({idx+1}/100)\nSub: {q['sub']}", reply_markup=InlineKeyboardMarkup(kb), parse_mode="Markdown")

async def handle_quiz_answer(update: Update, context: ContextTypes.DEFAULT_TYPE):
    query = update.callback_query
    await query.answer()
    user_id = query.from_user.id
    udata = get_user_data(user_id)
    idx = udata["q_index"]
    # Filter questions by subject if needed (for now all questions, later we will filter)
    # You can add subject-wise list later
    q = questions[idx]
    q["sub"] = udata.get("current_subject", "General")
    selected = int(query.data.replace("quiz_ans_", ""))
    if selected == q["ans"]:
        udata["score"] += 1
        feedback = "✅ Sahi!"
    else:
        feedback = f"❌ Galat. Sahi: {q['options'][q['ans']]}"
    udata["q_index"] += 1
    await query.message.edit_text(f"{feedback}\nAgle question pe ja rahe hai...")
    # send next
    class FakeQuery:
        def __init__(self, msg): self.message = msg
    fq = FakeQuery(query.message)
    await send_quiz_question(fq, user_id)

async def handle_text(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if context.user_data.get("awaiting") == "timetable":
        user_text = update.message.text
        # Simple logic to make timetable
        tt = f"📅 **Tumhara Time Table ({user_text}):**\n\n6-8 AM: Accounts (weak)\n8-9 AM: Law\n11-1 PM: Taxation\n3-5 PM: Costing\n7-9 PM: Revision\n\nRoz follow karo, growth dekho!"
        await update.message.reply_text(tt, reply_markup=get_main_menu_keyboard(), parse_mode="Markdown")
        context.user_data["awaiting"] = None
    else:
        await update.message.reply_text("Main Menu ke liye /start dabao 👇", reply_markup=get_main_menu_keyboard())

def main():
    threading.Thread(target=run_flask, daemon=True).start()
    app = Application.builder().token(TOKEN).build()
    app.add_handler(CommandHandler("start", start))
    app.add_handler(CallbackQueryHandler(handle_level, pattern="^level_"))
    app.add_handler(CallbackQueryHandler(handle_menu, pattern="^menu_|^back_menu"))
    app.add_handler(CallbackQueryHandler(handle_quiz_answer, pattern="^quiz_ans_"))
    app.add_handler(telegram.ext.MessageHandler(telegram.ext.filters.TEXT & ~telegram.ext.filters.COMMAND, handle_text))
    print("Bot Started with 18 Features...")
    app.run_polling()

if __name__ == "__main__":
    import telegram.ext
    main()
