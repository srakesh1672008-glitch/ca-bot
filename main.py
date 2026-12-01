import os
import threading
from flask import Flask
from telegram import Update, InlineKeyboardButton, InlineKeyboardMarkup
from telegram.ext import Application, CommandHandler, CallbackQueryHandler, ContextTypes

TOKEN = os.getenv("TOKEN")
flask_app = Flask(__name__)

@flask_app.route('/')
def home():
    return "CA Bot is Live!"

LEVELS = ["Foundation", "Inter", "Final"]
FEATURES_18 = ["📝 Quiz","📅 Time Table","📈 Study Growth","📚 Syllabus Tracker","🔁 Revision Planner","🎯 Daily Target","⏱️ Pomodoro Timer","📄 Formula Sheets","📝 Mock Test","📜 PYQ Papers","❓ Important Ques","🧠 Flashcards","📊 Progress Report","🏆 Leaderboard","📓 Notes Vault","🔔 ICAI Updates","❓ Doubt Section","⏰ Reminder"]
SUBJECTS = {"Foundation":["Accounting","Law","QT","Economics"],"Inter":["Adv Acc","Law","Tax","Costing","Audit","FM-SM"],"Final":["FR","AFM","Audit","DT","IDT","IBS"]}
QUIZ_BANK = {"Adv Acc":[["AS-1 deals with?",["Disclosure of Accounting Policies","Valuation of Inventory","Revenue Recognition","Cash Flow"],0]],"Law":[["MOA defines?",["Rules","Scope","Both","None"],1]],"Tax":[["80C limit is?",["1.5L","2L","1L","2.5L"],0]],"Costing":[["EOQ formula?",["sqrt(2DS/H)","DS/H","2DS/H","None"],0]],"Audit":[["SA 200 is about?",["Overall Objectives","Planning","Evidence","Reporting"],0]],"FM-SM":[["WACC means?",["Weighted Avg Cost of Capital","Working Avg","Both","None"],0]],"FR":[["Ind AS 115 is for?",["Revenue","Lease","Financial Inst","None"],0]],"AFM":[["Beta >1 means?",["Aggressive","Defensive","Neutral","None"],0]],"DT":[["Basic exemption?",["2.5L","3L","5L","None"],0]],"IDT":[["GST is?",["Indirect","Direct","Both","None"],0]],"IBS":[["IBS full form?",["Integrated Business Strategy","Indian Business System","Both","None"],0]],"Accounting":[["Accounting equation?",["A=L+C","A=L-C","L=A+C","None"],0]],"QT":[["Mean formula?",["Sum/n","Sum*n","Sum-n","None"],0]],"Economics":[["Law of demand?",["Inverse","Direct","No relation","None"],0]]}

user_data = {}
def get_level_keyboard():
    return InlineKeyboardMarkup([[InlineKeyboardButton(l, callback_data=f"level_{l}")] for l in LEVELS])
def get_main_menu():
    kb = [[InlineKeyboardButton(f, callback_data=f"feat_{f}")] for f in FEATURES_18]
    kb.append([InlineKeyboardButton("⬅️ Change Level", callback_data="change_level")])
    return InlineKeyboardMarkup(kb)
def get_subject_keyboard(level):
    subs = SUBJECTS.get(level, [])
    kb = [[InlineKeyboardButton(s, callback_data=f"sub_{s}")] for s in subs]
    kb.append([InlineKeyboardButton("⬅️ Back", callback_data="back_features")])
    return InlineKeyboardMarkup(kb)

async def start(update: Update, context: ContextTypes.DEFAULT_TYPE):
    uid = update.effective_user.id
    if uid in user_data:
        del user_data[uid]
    await update.message.reply_text("👋 Welcome to CA Bot!\n\nAapka Level kya hai? Select karo:", reply_markup=get_level_keyboard())

async def button_handler(update: Update, context: ContextTypes.DEFAULT_TYPE):
    query = update.callback_query
    await query.answer()
    data = query.data
    uid = query.from_user.id
    if data.startswith("level_"):
        level = data.split("level_")[1]
        user_data[uid] = {"level": level}
        await query.edit_message_text(f"✅ Aapne select kiya: {level}\n\nAb Feature select karo:", reply_markup=get_main_menu())
    elif data == "change_level":
        await query.edit_message_text("Aapka Level kya hai? Select karo:", reply_markup=get_level_keyboard())
    elif data.startswith("feat_"):
        feat = data.split("feat_")[1]
        level = user_data.get(uid, {}).get("level", "Inter")
        if "Quiz" in feat:
            await query.edit_message_text(f"📝 Quiz - Level {level}\nSubject select karo:", reply_markup=get_subject_keyboard(level))
        else:
            await query.edit_message_text(f"🚧 {feat} - Ban raha hai!", reply_markup=get_main_menu())
    elif data == "back_features":
        await query.edit_message_text("Feature select karo:", reply_markup=get_main_menu())
    elif data.startswith("sub_"):
        sub = data.split("sub_")[1]
        user_data[uid]["subject"] = sub
        user_data[uid]["q_index"] = 0
        user_data[uid]["score"] = 0
        await send_question(query, uid, sub, 0)
    elif data.startswith("ans_"):
        parts = data.split("_")
        sub, q_idx, ans_idx = parts[1], int(parts[2]), int(parts[3])
        bank = QUIZ_BANK.get(sub, [])
        if q_idx < len(bank):
            correct = bank[q_idx][2]
            if ans_idx == correct:
                user_data[uid]["score"] += 1
                result = "✅ Correct!"
            else:
                result = f"❌ Wrong! Sahi: {bank[q_idx][1][correct]}"
            next_idx = q_idx + 1
            user_data[uid]["q_index"] = next_idx
            if next_idx < len(bank):
                await query.edit_message_text(f"{result}\n\nNext?", reply_markup=InlineKeyboardMarkup([[InlineKeyboardButton("Next ➡️", callback_data=f"next_{sub}_{next_idx}")]]))
            else:
                await query.edit_message_text(f"{result}\n\n🎉 Quiz Khatam! Score: {user_data[uid]['score']}/{len(bank)}", reply_markup=get_main_menu())
    elif data.startswith("next_"):
        _, sub, idx = data.split("_")
        await send_question(query, uid, sub, int(idx))

async def send_question(query, uid, sub, idx):
    bank = QUIZ_BANK.get(sub, [])
    q, opts, _ = bank[idx]
    kb = [[InlineKeyboardButton(o, callback_data=f"ans_{sub}_{idx}_{i}")] for i, o in enumerate(opts)]
    await query.edit_message_text(f"Q{idx+1}/{len(bank)} [{sub}]\n\n{q}", reply_markup=InlineKeyboardMarkup(kb))

def run_bot():
    app = Application.builder().token(TOKEN).build()
    app.add_handler(CommandHandler("start", start))
    app.add_handler(CallbackQueryHandler(button_handler))
    app.run_polling()

def run_flask():
    port = int(os.environ.get("PORT", 10000))
    flask_app.run(host="0.0.0.0", port=port)

if __name__ == "__main__":
    t = threading.Thread(target=run_bot, daemon=True)
    t.start()
    run_flask()
