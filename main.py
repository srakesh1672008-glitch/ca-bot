import os
import threading
import json
from flask import Flask
from telegram import Update, InlineKeyboardButton, InlineKeyboardMarkup
from telegram.ext import Application, CommandHandler, CallbackQueryHandler, ContextTypes

TOKEN = os.getenv("TOKEN")
if not TOKEN:
    print("ERROR: TOKEN env var not set!")
    TOKEN = "dummy"

flask_app = Flask(__name__)

@flask_app.route('/')
def home():
    return "CA Bot is Live!"

@flask_app.route('/health')
def health():
    return "OK"

# Data
LEVELS = ["Foundation", "Inter", "Final"]

FEATURES_18 = [
    "📝 Quiz", "📅 Time Table", "📈 Study Growth", "📚 Syllabus Tracker",
    "🔁 Revision Planner", "🎯 Daily Target", "⏱️ Pomodoro Timer", "📄 Formula Sheets",
    "📝 Mock Test", "📜 PYQ Papers", "❓ Important Ques", "🧠 Flashcards",
    "📊 Progress Report", "🏆 Leaderboard", "📓 Notes Vault", "🔔 ICAI Updates",
    "❓ Doubt Section", "⏰ Reminder"
]

SUBJECTS = {
    "Foundation": ["Accounting", "Law", "QT", "Economics"],
    "Inter": ["Adv Acc", "Law", "Tax", "Costing", "Audit", "FM-SM"],
    "Final": ["FR", "AFM", "Audit", "DT", "IDT", "IBS"]
}

QUIZ_BANK = {
    "Adv Acc": [
        ["Buyback cannot exceed ___% of paid up capital?", ["25%", "20%", "15%", "10%"], 0],
        ["Goodwill as per AS-14 is?", ["Capital Reserve", "Asset", "Liability", "Income"], 1]
    ],
    "Law": [["MOA defines?", ["Rules", "Scope", "Both", "None"], 1]],
    "Tax": [["80C limit is?", ["1.5L", "2L", "1L", "2.5L"], 0]],
    "Costing": [["EOQ formula?", ["sqrt(2DS/H)", "DS/H", "2DS/H", "None"], 0]],
    "Audit": [["SA 200 is about?", ["Overall Objectives", "Planning", "Evidence", "Reporting"], 0]],
    "FM-SM": [["WACC means?", ["Weighted Avg Cost of Capital", "Working Avg", "Both", "None"], 0]],
    "FR": [["Ind AS 115 is for?", ["Revenue", "Lease", "Financial Inst", "None"], 0]],
    "AFM": [["Beta >1 means?", ["Aggressive", "Defensive", "Neutral", "None"], 0]],
    "DT": [["Basic exemption for individual?", ["2.5L", "3L", "5L", "None"], 0]],
    "IDT": [["GST is?", ["Indirect", "Direct", "Both", "None"], 0]],
    "IBS": [["IBS full form?", ["Integrated Business Strategy", "Indian Business System", "Both", "None"], 0]],
    "Accounting": [["Accounting equation?", ["A=L+C", "A=L-C", "L=A+C", "None"], 0]],
    "QT": [["Mean formula?", ["Sum/n", "Sum*n", "Sum-n", "None"], 0]],
    "Economics": [["Law of demand?", ["Inverse", "Direct", "No relation", "None"], 0]]
}

user_data = {}
all_users = {}  # uid -> {name, username, first_seen, last_seen, quizzes}
total_quizzes = 0

ADMIN_ID = int(os.getenv("ADMIN_ID", "0"))  # Set your Telegram ID in Render Env if you want private stats

def track_user(user):
    uid = user.id
    now = threading.current_thread().name  # simple timestamp placeholder, will use real time in display
    import datetime
    ts = datetime.datetime.now().strftime("%d-%m-%Y %H:%M")
    if uid not in all_users:
        all_users[uid] = {"name": user.first_name, "username": user.username, "first_seen": ts, "last_seen": ts, "quizzes": 0}
    else:
        all_users[uid]["last_seen"] = ts
        all_users[uid]["name"] = user.first_name
        all_users[uid]["username"] = user.username

def get_main_menu():
    keyboard = [[InlineKeyboardButton(f, callback_data=f"feat_{f}")] for f in FEATURES_18]
    keyboard.append([InlineKeyboardButton("⬅️ Change Level", callback_data="change_level")])
    return InlineKeyboardMarkup(keyboard)

def get_level_keyboard():
    keyboard = [[InlineKeyboardButton(l, callback_data=f"level_{l}")] for l in LEVELS]
    return InlineKeyboardMarkup(keyboard)

def get_subject_keyboard(level):
    subs = SUBJECTS.get(level, [])
    keyboard = [[InlineKeyboardButton(s, callback_data=f"sub_{s}")] for s in subs]
    keyboard.append([InlineKeyboardButton("⬅️ Back", callback_data="back_features")])
    return InlineKeyboardMarkup(keyboard)

async def start(update: Update, context: ContextTypes.DEFAULT_TYPE):
    track_user(update.effective_user)
    keyboard = get_level_keyboard()
    name = update.effective_user.first_name
    await update.message.reply_text(f"👋 Hey {name}! Welcome to My CA Buddy!\n\nI'm your personal CA Exam Partner for Foundation | Inter | Final 🚀\n\nSelect your Level:", reply_markup=keyboard)

async def stats_command(update: Update, context: ContextTypes.DEFAULT_TYPE):
    track_user(update.effective_user)
    uid = update.effective_user.id
    if ADMIN_ID != 0 and uid != ADMIN_ID:
        await update.message.reply_text("⛔ You are not authorized to view stats! Only admin can.")
        return
    total = len(all_users)
    today = len(all_users)  # simple for now
    msg = f"📊 *My CA Buddy - Bot Stats*\n\n👥 Total Users: {total}\n📅 Active Today: {today}\n📝 Total Quizzes Started: {total_quizzes}\n\n"
    if total > 0:
        msg += "👤 Recent Users:\n"
        for uid, info in list(all_users.items())[-10:]:
            uname = f"@{info['username']}" if info['username'] else info['name']
            msg += f"• {uname} - {info['last_seen']}\n"
    msg += f"\n🔗 Bot: @ca_withrakesh_bot\n🤖 Name: My CA Buddy\n👨‍💻 By Mr. Rakesh Sharma"
    await update.message.reply_text(msg, parse_mode="Markdown")

async def users_command(update: Update, context: ContextTypes.DEFAULT_TYPE):
    track_user(update.effective_user)
    uid = update.effective_user.id
    if ADMIN_ID != 0 and uid != ADMIN_ID:
        await update.message.reply_text("⛔ Only admin can view this!")
        return
    if not all_users:
        await update.message.reply_text("Abhi tak koi user nahi aaya!")
        return
    msg = f"👥 Total {len(all_users)} Users:\n\n"
    for uid, info in list(all_users.items())[:20]:
        uname = f"@{info['username']}" if info['username'] else "No username"
        msg += f"{info['name']} ({uname}) - {info['last_seen']}\n"
    await update.message.reply_text(msg)

async def button_handler(update: Update, context: ContextTypes.DEFAULT_TYPE):
    query = update.callback_query
    await query.answer()
    data = query.data
    uid = query.from_user.id
    track_user(query.from_user)
    global total_quizzes
    
    if data.startswith("level_"):
        level = data.split("level_")[1]
        user_data[uid] = {"level": level}
        await query.edit_message_text(f"✅ Level: {level}\nSelect Feature:", reply_markup=get_main_menu())
    
    elif data == "change_level":
        await query.edit_message_text("Select your Level:", reply_markup=get_level_keyboard())
    
    elif data.startswith("feat_"):
        feat = data.split("feat_")[1]
        level = user_data.get(uid, {}).get("level", "Inter")
        if "Quiz" in feat:
            await query.edit_message_text(f"📝 Quiz - Level {level}\nSelect Subject:", reply_markup=get_subject_keyboard(level))
        else:
            await query.edit_message_text(f"🚧 {feat} - Ban raha hai! Jaldi ayega.\n\nSelect another:", reply_markup=get_main_menu())
    
    elif data == "back_features":
        await query.edit_message_text("Select Feature:", reply_markup=get_main_menu())
    
    elif data.startswith("sub_"):
        sub = data.split("sub_")[1]
        user_data[uid]["subject"] = sub
        user_data[uid]["q_index"] = 0
        user_data[uid]["score"] = 0
        total_quizzes += 1
        if uid in all_users:
            all_users[uid]["quizzes"] += 1
        await send_question(query, uid, sub, 0)
    
    elif data.startswith("ans_"):
        parts = data.split("_")
        sub = parts[1]
        q_idx = int(parts[2])
        ans_idx = int(parts[3])
        bank = QUIZ_BANK.get(sub, [])
        if q_idx < len(bank):
            correct = bank[q_idx][2]
            if ans_idx == correct:
                user_data[uid]["score"] += 1
                result = "✅ Correct!"
            else:
                result = f"❌ Wrong! Correct: {bank[q_idx][1][correct]}"
            # Next
            next_idx = q_idx + 1
            user_data[uid]["q_index"] = next_idx
            if next_idx < len(bank):
                await query.edit_message_text(f"{result}\n\nNext Question:", reply_markup=InlineKeyboardMarkup([[InlineKeyboardButton("Next ➡️", callback_data=f"next_{sub}_{next_idx}")]]))
            else:
                score = user_data[uid]["score"]
                total = len(bank)
                await query.edit_message_text(f"{result}\n\n🎉 Quiz Over!\nSubject: {sub}\nScore: {score}/{total}", reply_markup=get_main_menu())
    
    elif data.startswith("next_"):
        _, sub, idx = data.split("_")
        await send_question(query, uid, sub, int(idx))

async def send_question(query, uid, sub, idx):
    bank = QUIZ_BANK.get(sub, [])
    if idx >= len(bank):
        await query.edit_message_text("No more questions!", reply_markup=get_main_menu())
        return
    q, opts, correct = bank[idx]
    keyboard = [[InlineKeyboardButton(o, callback_data=f"ans_{sub}_{idx}_{i}")] for i, o in enumerate(opts)]
    await query.edit_message_text(f"Q{idx+1}/{len(bank)} [{sub}]\n\n{q}", reply_markup=InlineKeyboardMarkup(keyboard))

def run_bot():
    app = Application.builder().token(TOKEN).build()
    app.add_handler(CommandHandler("start", start))
    app.add_handler(CommandHandler("stats", stats_command))
    app.add_handler(CommandHandler("users", users_command))
    app.add_handler(CallbackQueryHandler(button_handler))
    print("Bot is running polling...")
    app.run_polling(drop_pending_updates=True)

def run_flask():
    port = int(os.environ.get("PORT", 10000))
    flask_app.run(host="0.0.0.0", port=port)

if __name__ == "__main__":
    # Flask in background thread, Bot in main thread (fixes RuntimeError)
    t = threading.Thread(target=run_flask, daemon=True)
    t.start()
    run_bot()
