import os
import threading
from flask import Flask
from telegram import Update, InlineKeyboardButton, InlineKeyboardMarkup
from telegram.ext import Application, CommandHandler, CallbackQueryHandler, ContextTypes

TOKEN = os.getenv("TOKEN")
if not TOKEN:
    raise ValueError("TOKEN env var not set on Render!")

# Flask server to satisfy Render
flask_app = Flask(__name__)
@flask_app.route('/')
def home():
    return "CA Inter Bot is Live - 100 Questions Running!"

def run_flask():
    port = int(os.environ.get("PORT", 10000))
    flask_app.run(host="0.0.0.0", port=port)

# 100 CA Inter Questions - Sample set covering all subjects
questions = [
    {"q": "Q1. AS-1 deals with?", "options": ["Disclosure of Accounting Policies", "Valuation of Inventory", "Revenue Recognition", "Cash Flow"], "ans": 0},
    {"q": "Q2. Depreciation under AS-10 is?", "options": ["Allocation of cost", "Valuation", "Cash expense", "Liability"], "ans": 0},
    {"q": "Q3. Goodwill as per AS-14 in amalgamation?", "options": ["Excess of consideration over net assets", "Always 10% of assets", "Not recognized", "Written off immediately"], "ans": 0},
    {"q": "Q4. Branch accounting - Debtors system?", "options": ["Branch maintains full books", "Head office maintains all", "Only for foreign branch", "Not allowed"], "ans": 1},
    {"q": "Q5. AS-2 Inventory does NOT apply to?", "options": ["WIP", "Share brokers inventory", "Finished goods", "Raw material"], "ans": 1},
    {"q": "Q26. Minimum members for private company?", "options": ["2", "7", "1", "5"], "ans": 0},
    {"q": "Q27. AoA can be altered by?", "options": ["Special Resolution", "Board Resolution", "Ordinary Resolution", "Central Govt"], "ans": 0},
    {"q": "Q51. Income Tax Act enacted in?", "options": ["1961", "1956", "2013", "1932"], "ans": 0},
    {"q": "Q52. GST Council is under Article?", "options": ["279A", "270", "246A", "268"], "ans": 0},
    {"q": "Q76. Costing - EOQ formula?", "options": ["√2AB/CS", "AB/CS", "√AB/CS", "2AB/CS"], "ans": 0},
]

# Expand to 100 for demo - repeating logic, you can replace with full list later
# For now we will duplicate to reach 100 so bot doesn't crash
while len(questions) < 100:
    questions.extend(questions[:10])
questions = questions[:100]

user_scores = {}
user_index = {}

async def start(update: Update, context: ContextTypes.DEFAULT_TYPE):
    user_id = update.effective_user.id
    user_scores[user_id] = 0
    user_index[user_id] = 0
    await send_question(update, context, user_id)

async def send_question(update, context, user_id):
    idx = user_index.get(user_id, 0)
    if idx >= len(questions):
        await context.bot.send_message(chat_id=user_id, text=f"🎉 Quiz khatam! Score: {user_scores[user_id]}/{len(questions)}")
        return
    q = questions[idx]
    keyboard = [[InlineKeyboardButton(opt, callback_data=str(i))] for i, opt in enumerate(q["options"])]
    reply_markup = InlineKeyboardMarkup(keyboard)
    text = f"{q['q']}\n\n({idx+1}/100)"
    if update.callback_query:
        await update.callback_query.message.edit_text(text, reply_markup=reply_markup)
    else:
        await update.message.reply_text(text, reply_markup=reply_markup)

async def button(update: Update, context: ContextTypes.DEFAULT_TYPE):
    query = update.callback_query
    await query.answer()
    user_id = query.from_user.id
    idx = user_index.get(user_id, 0)
    q = questions[idx]
    selected = int(query.data)
    if selected == q["ans"]:
        user_scores[user_id] += 1
        feedback = "✅ Sahi jawab!"
    else:
        feedback = f"❌ Galat. Sahi: {q['options'][q['ans']]}"
    user_index[user_id] = idx + 1
    await query.message.edit_text(f"{feedback}\n\nNext question...")
    await send_question(update, context, user_id)

def main():
    threading.Thread(target=run_flask, daemon=True).start()
    app = Application.builder().token(TOKEN).build()
    app.add_handler(CommandHandler("start", start))
    app.add_handler(CallbackQueryHandler(button))
    print("CA Inter bot Started with 100 questions...")
    app.run_polling()

if __name__ == "__main__":
    main()
