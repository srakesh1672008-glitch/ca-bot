# -*- coding: utf-8 -*-
import os
import json
import threading
import random
import time
import datetime
from datetime import date
from flask import Flask
from telegram import Update, InlineKeyboardButton, InlineKeyboardMarkup
from telegram.ext import Application, CommandHandler, CallbackQueryHandler, ContextTypes, MessageHandler, filters

TOKEN = os.getenv("TOKEN")
ADMIN_ID = int(os.getenv("ADMIN_ID", "0"))
flask_app = Flask(__name__)

@flask_app.route('/')
def home():
    return "CA Bot Live - Full English with Emojis - All Features + Notes + Daily GM!"

LEVELS = ["Foundation", "Inter", "Final"]
FEATURES_18 = ["📝 Quiz","📅 Time Table","📈 Study Growth","📚 Syllabus Tracker","🔁 Revision Planner","🎯 Daily Target","⏱ Pomodoro Timer","📄 Formula Sheets","📝 Mock Test","📜 PYQ Papers","❓ Important Ques","🧠 Flashcards","📊 Progress Report","🏆 Leaderboard","📓 Notes Vault","🔔 ICAI Updates","❓ Doubt Section","⏰ Reminder"]
SUBJECTS = {"Foundation":["Accounting","Law","QT","Economics"],"Inter":["Adv Acc","Law","Tax","Costing","Audit","FM-SM"],"Final":["FR","AFM","Audit","DT","IDT","IBS"]}

GOOD_MORNING_MSGS = [
    "🔥 WAKE UP FUTURE CA! 😤 You skip today, you regret tomorrow! Smash 50 Qs target today! 💪",
    "⚡ GOOD MORNING RANKER! 🚀 Say BYE to sleep, say HI to dreams! 100 Qs target today! No excuses! 🔥",
    "💀 GOOD MORNING TOPPER! 😈 Others are sleeping, you are studying - That's the difference! Start at 6 AM! 📚",
    "🔥 GET UP! ⏰ Do you want to become CA or not? Don't waste today! Study 12 hours and show! 💀",
    "🚀 MORNING MOTIVATION! 🎯 Yesterday you were 0, today become 1! 1% better daily! 60 Qs confirmed today! 💪",
    "😤 GOOD MORNING WARRIOR! ⚔️ Syllabus should fear you, not you fear syllabus! Attack now! 🔥",
    "👑 GOOD MORNING CHAMPION! 🏆 Topper is the one who studies when everyone sleeps! Start now! ⏰",
    "💥 WAKE UP! 💀 Your competitor is studying right now! What are you doing? Keep phone aside, pick book! 📚",
    "🔥 TODAY'S MANTRA! 😤 No phone, No distraction, Only study! 10 hours challenge! Do you accept? 💪",
    "⚡ GOOD MORNING! 🚀 1 year hard work = 40 years comfort! Once you become CA, life is set! Study today! 📚",
    "😈 GOOD MORNING! 💀 Today's target: 50 Qs, 2 chapters revision, 1 mock test! Will you do it? Show it! 🔥",
    "🎯 MORNING ALERT! ⏰ You said tomorrow you will study, that tomorrow is TODAY! Study now! No more tomorrow! 💪",
    "🔥 GET UP! 😤 Your CA degree is waiting for you! Just 1 more year! Start from today! 🚀",
    "💪 GOOD MORNING FIGHTER! 🥊 Every Q is one step towards CA! Will you walk 100 steps today? 🔥",
    "🚀 GOOD MORNING! 📚 Open books, open mind, open future! Today is yours! Win it! 👑",
    "😤 WAKE UP! ⏰ It's 6 AM! Rankers woke up! Still sleeping? Get up now! 💀",
    "🔥 TODAY'S CHALLENGE! 💪 12 hours study! Whoever does it will be topper! Will you? Yes or No? 🚀",
    "⚡ GOOD MORNING! 🎯 One day or Day One? Make today Day One! Start now! No excuse! 🔥",
    "💀 GOOD MORNING! 😈 Break comfort zone! Work hard! Becoming CA is not easy, but you can do it! 💪",
    "👑 MORNING MOTIVATION! 🏆 You will become CA because you never give up! Fight again today! 🔥",
    "🚀 GOOD MORNING! 📈 1% daily = 37x yearly! Become 1% better today! Better than yesterday! 💪",
    "🔥 GET UP LAZY! 😤 If you want to become CA, you have to work hard! No shortcut! Study! 📚",
    "⚡ GOOD MORNING RANKER! 🎯 Write today's target, and complete by night! No compromise! 💀",
    "💪 MORNING POWER! 🔥 You can do it! Just keep phone aside and start studying! 🚀",
    "😤 GOOD MORNING! 💀 Will you regret tomorrow or work hard today? Your choice! I say study! 📚",
    "🎯 GOOD MORNING! ⏰ Don't waste time! Every minute is precious! Understand CA value! 🔥",
    "🔥 WAKE UP CHAMP! 🏆 Today will take you closer to CA! Work hard! 💪",
    "🚀 GOOD MORNING! 😈 Show others what you can do! Break 50 Qs target! 💀",
    "⚡ MORNING BLAST! 💥 If not today, then when? If not now, then never! Start now! 📚🔥",
    "👑 GOOD MORNING FUTURE CA! 💙 Today will be memorable! Work hard, make name bright! 🚀"
]

NOTES_DB = {}
PREMIUM_USERS = {}
USERS_FILE = "users_data.json"
PREMIUM_FILE = "premium_users.json"
ANALYTICS_FILE = "analytics.json"
CUSTOM_Q_FILE = "custom_questions.json"
NOTES_FILE = "notes_data.json"

def generate_unique_bank():
    bank = {}
    FULL_BANK = {
        "Tax": [("Sections in Income Tax Act 2025", "536", ["298", "400", "600"]),("Effective date", "1st April 2026", ["2025", "2027", "July"]),("Old Act", "1961 Act", ["1956", "Finance", "Code"]),("Chapters", "23 Chapters", ["15", "20", "30"]),("Schedules", "16 Schedules", ["10", "12", "14"]),("Default regime", "New Regime Default", ["Old", "Both", "None"]),("0-4L rate", "0%", ["5%", "10%", "2.5%"]),("4-8L rate", "5%", ["0%", "10%", "15%"]),("8-12L rate", "10%", ["5%", "15%", "20%"]),("12-16L rate", "15%", ["10%", "20%", "25%"]),("16-20L rate", "20%", ["15%", "25%", "30%"]),("20-24L rate", "25%", ["20%", "30%", "15%"]),("Above 24L", "30%", ["25%", "20%", "35%"]),("Standard Deduction", "Rs 75,000", ["50k", "40k", "60k"]),("Rebate 87A", "Rs 12 Lakh - No tax", ["7L", "10L", "5L"]),("LTCG rate", "12.5%", ["20%", "10%", "15%"]),("STCG equity", "20%", ["15%", "10%", "30%"]),],
        "Adv Acc": [("AS-1", "Disclosure of Accounting Policies", ["Inventory", "Depreciation", "Revenue"]),("AS-2", "Valuation of Inventory", ["Disclosure", "Depreciation", "Revenue"]),("AS-10", "PPE", ["Inventory", "Revenue", "Cash Flow"]),("AS-13", "Investments", ["Inventory", "Revenue", "PPE"]),("AS-19", "Leases", ["Revenue", "Inventory", "Cash Flow"]),("Buyback paid-up", "25% of paid-up", ["10%", "15%", "20%"]),("Bonus from", "Free reserves only", ["Loan", "Bank", "Creditors"]),("DRR NBFC", "Not required", ["25%", "10%", "100%"]),("ESOP", "Employee compensation", ["Asset", "Liability", "Revenue"]),("Goodwill", "Capital Reserve", ["P&L", "General", "Bank"]),("Consolidation", "More than 50%", ["20%", "75%", "10%"]),],
        "Law": [("Private min", "2 members", ["1", "7", "10"]),("Public min", "7 members", ["2", "5", "10"]),("OPC turnover", "2 Crore", ["1 Cr", "5 Cr", "10 Cr"]),("MOA", "Scope of company", ["Internal", "Dividend", "Meetings"]),("AOA", "Internal management", ["Scope", "Capital", "Objects"]),("Prospectus Sec", "Sec 23", ["32", "62", "40"]),("Minor agreement", "Void ab initio", ["Valid", "Voidable", "Legal"]),("Consideration", "At desire of promisor", ["Voluntary", "Past", "Future"]),("Free consent", "Not caused by coercion", ["Offer", "Acceptance", "Proposal"]),("Director max", "20 companies", ["10", "15", "25"]),],
        "Costing": [("EOQ", "√(2DS/H)", ["DS/H", "2DS/H", "DS*H"]),("P/V Ratio", "Contribution/Sales*100", ["Profit/Sales", "Sales/Cont", "Fixed/Sales"]),("BEP units", "Fixed/Contribution per unit", ["Variable/Fixed", "Sales/Profit", "Profit/Sales"]),("Price Variance", "(SP-AP)*AQ", ["(SQ-AQ)*SP", "SP*SQ", "AP*AQ"]),],
        "Audit": [("SA 200", "Overall Objectives", ["Documentation", "Planning", "Evidence"]),("SA 230", "Documentation", ["Overall", "Planning", "Fraud"]),("SA 240", "Fraud and Error", ["Documentation", "Planning", "Evidence"]),("SA 315", "Risk", ["Materiality", "Evidence", "Report"]),("SA 700", "Forming Opinion", ["Evidence", "Planning", "Documentation"]),("Sec 138", "Sec 138 Internal Audit", ["139", "143", "148"]),("Sec 139", "Sec 139 Statutory", ["138", "143", "148"]),],
        "FM-SM": [("WACC", "Weighted Avg Cost of Capital", ["Working", "Both", "None"]),("CAPM", "Rf+Beta*(Rm-Rf)", ["Rf+Rm", "Rm-Rf", "Beta*Rm"]),("Beta >1", "Aggressive", ["Defensive", "Neutral", "Risk-free"]),("NPV>0", "Accept", ["Reject", "Neutral", "None"]),("BCG Star", "High growth High share", ["Low High", "High low", "Low low"]),("SWOT", "Strength Weakness Opportunity Threat", ["Strong Weak", "Sale Work", "None"]),],
        "FR": [("Ind AS 115", "Revenue from Contracts", ["Leases", "Fin Inst", "Consolidation"]),("Ind AS 116", "Leases", ["Revenue", "Employee", "Consolidation"]),("Ind AS 103", "Business Combinations", ["Revenue", "Leases", "Employee"]),],
        "AFM": [("Beta", "Cov(Rs,Rm)/Var(Rm)", ["Rm/Rs", "Rs/Rm", "Var/Cov"]),("WACC", "Ke*We + Kd*Wd", ["Ke+Kd", "Ke*Kd", "Ke/Kd"]),("Black Scholes", "Option pricing", ["Bond", "Share", "Future"]),],
        "DT": [("LTCG new", "12.5% without indexation", ["10%", "20%", "15%"]),("STCG equity", "20%", ["15%", "10%", "30%"]),("80C New", "Not available", ["1.5L", "2L", "50k"]),("Standard Deduction", "Rs 75,000", ["50k", "40k", "60k"]),("Rebate 87A", "12L - No tax", ["7L", "10L", "5L"]),],
        "IDT": [("GST is", "Indirect Tax", ["Direct", "Both", "None"]),("IGST on", "Interstate supply", ["Intrastate", "Import", "Export"]),("CGST+SGST", "Intrastate", ["Interstate", "Import", "Export"]),("GST Council head", "Finance Minister", ["PM", "President", "RBI"]),],
        "IBS": [("IBS full form", "Integrated Business Strategy", ["Indian Business", "International", "None"]),("Strategy", "Long term plan", ["Short term", "Daily", "None"]),("BCG", "Boston Consulting Group", ["McKinsey", "BCG", "SWOT"]),],
        "Accounting": [("Accounting Eq", "Assets = Liabilities + Capital", ["A=L-C", "L=A+C", "A+L=C"]),("Real Account", "Debit what comes in", ["Debit receiver", "Debit expenses", "Credit incomes"]),("Current Ratio", "CA/CL", ["CL/CA", "CA+CL", "CA-CL"]),],
        "QT": [("Mean", "Sum/n", ["Sum*n", "Sum-n", "Sum+n"]),("Median", "Middle value", ["Most frequent", "Average", "Range"]),("Mode", "Most frequent", ["Middle", "Average", "Range"]),("Correlation", "-1 to +1", ["0 to 1", "0 to 100", "-100 to 100"]),],
        "Economics": [("Demand Price up", "Demand Down", ["Up", "Same", "Zero"]),("GDP", "C+I+G+NX", ["C+G", "C+I", "G+NX"]),("Repo Rate", "RBI lends to banks", ["Banks lend to RBI", "Banks to each other", "None"]),],
    }
    for subj, base_list in FULL_BANK.items():
        questions = []
        for i in range(1500):
            base_idx = i % len(base_list)
            topic, correct, wrongs = base_list[base_idx]
            q_text = f"Q{i+1}: {subj} - {topic}? (Concept {i+1})"
            pos = i % 4
            opts = wrongs.copy()
            while len(opts) < 3:
                opts.append("None")
            opts = opts[:3]
            opts.insert(pos, correct)
            questions.append([q_text, opts, pos])
        bank[subj] = questions
    return bank

QUIZ_BANK = generate_unique_bank()
user_data = {}
global_leaderboard = {}
all_users = {}
total_quizzes_started = 0
daily_enabled = True

def load_users():
    global all_users, total_quizzes_started, global_leaderboard, QUIZ_BANK, NOTES_DB
    try:
        if os.path.exists(USERS_FILE):
            with open(USERS_FILE, 'r') as f:
                data = json.load(f)
                all_users = {int(k): v for k, v in data.get('all_users', {}).items()}
                total_quizzes_started = data.get('total_quizzes_started', 0)
                gl = data.get('global_leaderboard', {})
                global_leaderboard.update({int(k): v for k, v in gl.items()})
                print(f"Loaded {len(all_users)} users!")
    except Exception as e:
        print(f"Load error: {e}")
    try:
        if os.path.exists(CUSTOM_Q_FILE):
            with open(CUSTOM_Q_FILE, 'r') as f:
                custom_data = json.load(f)
                for subj, qs in custom_data.items():
                    if subj not in QUIZ_BANK:
                        QUIZ_BANK[subj] = []
                    for q in qs:
                        QUIZ_BANK[subj].append(q)
                print(f"Loaded custom Qs!")
    except Exception as e:
        print(f"Custom Q load error: {e}")
    try:
        if os.path.exists(PREMIUM_FILE):
            with open(PREMIUM_FILE, 'r') as f:
                PREMIUM_USERS = {int(k): v for k, v in json.load(f).items()}
                print(f"Loaded {len(PREMIUM_USERS)} premium users!")
    except Exception as e:
        print(f"Premium load error: {e}")
    try:
        if os.path.exists(NOTES_FILE):
            with open(NOTES_FILE, 'r') as f:
                NOTES_DB = json.load(f)
                print(f"Loaded {len(NOTES_DB)} notes!")
    except Exception as e:
        print(f"Notes load error: {e}")

def save_users():
    try:
        data = {'all_users': all_users, 'total_quizzes_started': total_quizzes_started, 'global_leaderboard': global_leaderboard}
        with open(USERS_FILE, 'w') as f:
            json.dump(data, f)
    except Exception as e:
        print(f"Save error: {e}")

REMINDER_JOBS = {}

REMINDERS_FILE = "reminders.json"

def check_reminders_thread(app):
    """Threading checker that runs every 30 sec - works without job-queue"""
    import time as time_module
    print("Fallback reminder thread started!")
    while True:
        try:
            now = datetime.datetime.now()
            cur_time = f"{now.hour:02d}:{now.minute:02d}"
            for uid_key, udata in list(user_data.items()):
                rems = udata.get("reminders", [])
                for r in rems:
                    if r.get("time") == cur_time:
                        last_sent = r.get("last_sent")
                        today_key = f"{cur_time}_{now.day}_{now.month}"
                        if last_sent != today_key:
                            r["last_sent"] = today_key
                            try:
                                import asyncio
                                try:
                                    loop = asyncio.get_event_loop()
                                except:
                                    loop = asyncio.new_event_loop()
                                    asyncio.set_event_loop(loop)
                                coro = app.bot.send_message(
                                    chat_id=int(uid_key),
                                    text=f"⏰🔔 REMINDER ALARM! 🔔⏰\n\n📚 {r.get('label','Study Time')}\n\n⏰ Time: {cur_time}\n\n🔥 Time to Study! Let's crack CA! 💪🚀\n\n👉 /start to open My CA Buddy"
                                )
                                if loop.is_running():
                                    asyncio.run_coroutine_threadsafe(coro, loop)
                                else:
                                    loop.run_until_complete(coro)
                                print(f"Fallback alarm sent to {uid_key} at {cur_time}")
                            except Exception as e:
                                print(f"Fallback alarm failed: {e}")
            time_module.sleep(30)
        except Exception as e:
            print(f"Thread checker error: {e}")
            import time as time_module
            time_module.sleep(30)


def save_reminders():
    try:
        # Save only reminders from user_data
        rem_data = {}
        for uid, udata in user_data.items():
            if "reminders" in udata:
                rem_data[str(uid)] = udata["reminders"]
        with open(REMINDERS_FILE, 'w') as f:
            json.dump(rem_data, f)
    except Exception as e:
        print(f"Save reminders error: {e}")

def load_reminders():
    try:
        if os.path.exists(REMINDERS_FILE):
            with open(REMINDERS_FILE, 'r') as f:
                rem_data = json.load(f)
            for uid_str, rems in rem_data.items():
                uid = int(uid_str)
                if uid not in user_data:
                    user_data[uid] = {"score": 0, "attempted": 0, "correct": 0, "wrong": 0, "streak": 0, "last_date": None}
                user_data[uid]["reminders"] = rems
            print(f"Loaded {len(rem_data)} users reminders")
    except Exception as e:
        print(f"Load reminders error: {e}")

def save_custom_question(subject, question_data):
    try:
        custom_data = {}
        if os.path.exists(CUSTOM_Q_FILE):
            with open(CUSTOM_Q_FILE, 'r') as f:
                custom_data = json.load(f)
        if subject not in custom_data:
            custom_data[subject] = []
        custom_data[subject].append(question_data)
        with open(CUSTOM_Q_FILE, 'w') as f:
            json.dump(custom_data, f)
    except Exception as e:
        print(f"Save custom Q error: {e}")

def save_notes():
    try:
        with open(NOTES_FILE, 'w') as f:
            json.dump(NOTES_DB, f)
    except Exception as e:
        print(f"Notes save error: {e}")

def track_user_for_stats(user):
    import datetime as dt
    ts = dt.datetime.now().strftime("%d-%m-%Y %H:%M")
    if user.id not in all_users:
        all_users[user.id] = {"name": user.first_name, "username": user.username, "last_seen": ts, "quizzes": 0}
    else:
        all_users[user.id]["last_seen"] = ts
        all_users[user.id]["name"] = user.first_name
        all_users[user.id]["username"] = user.username
    save_users()

FORMULA_DB = {
    "Foundation": {"Accounting": {"Ch 1": "A = L + C"},"Law": {"Ch 1": "Sec 2(h) Contract"},"QT": {"Ch 1": "Mean = Sum/n"},"Economics": {"Ch 1": "Demand Price up Demand down"}},
    "Inter": {"Adv Acc": {"Ch 1 - AS": "AS-1 Disclosure"},"Law": {"Ch 1": "Private min 2"},"Tax": {"Ch 9": "0-4L 0% 4-8L 5% 8-12L 10% 12-16L 15% 16-20L 20% 20-24L 25% 24L+ 30% Rebate 12L"},"Costing": {"Ch 1": "EOQ = sqrt(2DS/H)"},"Audit": {"Ch 1": "SA 200 Overall"},"FM-SM": {"Ch 1": "WACC"}},
    "Final": {"FR": {"Ch 1": "Ind AS 115 5 Steps"},"AFM": {"Ch 1": "Beta"},"Audit": {"Ch 1": "SQC 1"},"DT": {"Ch 5": "LTCG 12.5% STCG 20%"},"IDT": {"Ch 1": "GST One Nation One Tax"},"IBS": {"Ch 1": "Strategy Long term plan"}}
}

def get_formula_level_keyboard():
    return InlineKeyboardMarkup([[InlineKeyboardButton("Foundation", callback_data="formula_level|Foundation")],[InlineKeyboardButton("Inter", callback_data="formula_level|Inter")],[InlineKeyboardButton("Final", callback_data="formula_level|Final")],[InlineKeyboardButton("Back", callback_data="back_features")]])
def get_formula_subject_keyboard(level):
    subs = list(FORMULA_DB.get(level, {}).keys())
    kb = [[InlineKeyboardButton(s, callback_data=f"formula_sub|{level}|{s}")] for s in subs]
    kb.append([InlineKeyboardButton("Back to Levels", callback_data="formula_level|back")])
    return InlineKeyboardMarkup(kb)
def get_formula_chapter_keyboard(level, subject):
    chaps = list(FORMULA_DB.get(level, {}).get(subject, {}).keys())
    kb = [[InlineKeyboardButton(ch, callback_data=f"formula_ch|{level}|{subject}|{i}")] for i, ch in enumerate(chaps)]
    kb.append([InlineKeyboardButton("Back to Subjects", callback_data=f"formula_level|{level}")])
    return InlineKeyboardMarkup(kb)
def get_timetable_keyboard():
    return InlineKeyboardMarkup([[InlineKeyboardButton("🔥 6 Hours", callback_data="tt_6")],[InlineKeyboardButton("⚡ 8 Hours", callback_data="tt_8")],[InlineKeyboardButton("🚀 10 Hours", callback_data="tt_10")],[InlineKeyboardButton("💀 12 Hours", callback_data="tt_12")],[InlineKeyboardButton("⬅️ Back", callback_data="back_features")]])
def generate_timetable(level, hours, name):
    return f"📅 Your {hours} Hours Time Table - {level} 🎯\n👤 {name} | ⏰ Target: {hours} hrs/day\n🔥 Let's crack CA! You can do it! 🚀💪"
def get_level_keyboard():
    return InlineKeyboardMarkup([[InlineKeyboardButton(f"📚 {l}" if l=="Foundation" else f"🎯 {l}" if l=="Inter" else f"🎓 {l}", callback_data=f"level_{l}")] for l in LEVELS])
def get_main_menu():
    kb = [[InlineKeyboardButton(f, callback_data=f"feat_{f}")] for f in FEATURES_18]
    kb.append([InlineKeyboardButton("Change Level", callback_data="change_level")])
    return InlineKeyboardMarkup(kb)
def get_subject_keyboard(level):
    subs = SUBJECTS.get(level, [])
    kb = [[InlineKeyboardButton(s, callback_data=f"sub_{s}")] for s in subs]
    kb.append([InlineKeyboardButton("Back", callback_data="back_features")])
    return InlineKeyboardMarkup(kb)
def get_growth_keyboard():
    return InlineKeyboardMarkup([[InlineKeyboardButton("Today", callback_data="growth_today")],[InlineKeyboardButton("Weekly", callback_data="growth_weekly")],[InlineKeyboardButton("Monthly", callback_data="growth_monthly")],[InlineKeyboardButton("Streak", callback_data="growth_streak")],[InlineKeyboardButton("Back", callback_data="back_features")]])
def generate_growth_report(uid, period, name):
    d = user_data.get(uid, {})
    attempted = d.get("attempted", 0)
    correct = d.get("correct", 0)
    streak = d.get("streak", 1)
    pct = (correct/attempted*100) if attempted>0 else 0
    return f"{period} Report - {name} - Attempted: {attempted} Correct: {correct} Accuracy: {pct:.1f}% Streak: {streak} days"
def get_syllabus_keyboard(level):
    return InlineKeyboardMarkup([[InlineKeyboardButton("Back", callback_data="back_features")]])
def get_mock_test_keyboard(level):
    return InlineKeyboardMarkup([[InlineKeyboardButton("Full Mock 100 Qs", callback_data="mock_100")],[InlineKeyboardButton("Back", callback_data="back_features")]])
def get_revision_keyboard():
    return InlineKeyboardMarkup([[InlineKeyboardButton("Today", callback_data="rev_today")],[InlineKeyboardButton("Back", callback_data="back_features")]])
def get_daily_target_keyboard():
    return InlineKeyboardMarkup([[InlineKeyboardButton("Set Target", callback_data="target_set")],[InlineKeyboardButton("Back", callback_data="back_features")]])
def get_pomodoro_keyboard():
    return InlineKeyboardMarkup([[InlineKeyboardButton("25 min", callback_data="pomo_25")],[InlineKeyboardButton("Back", callback_data="back_features")]])
def get_pyq_keyboard(level):
    return InlineKeyboardMarkup([[InlineKeyboardButton("May 2024", callback_data="pyq_may24")],[InlineKeyboardButton("Back", callback_data="back_features")]])
def get_important_keyboard(level):
    return InlineKeyboardMarkup([[InlineKeyboardButton("Most Asked", callback_data="imp_50")],[InlineKeyboardButton("Back", callback_data="back_features")]])
def get_flashcard_keyboard():
    return InlineKeyboardMarkup([[InlineKeyboardButton("Start", callback_data="flash_start")],[InlineKeyboardButton("Back", callback_data="back_features")]])
def get_notes_keyboard(level=None):
    kb = []
    # Filter by level if provided
    if level:
        allowed_subjects = SUBJECTS.get(level, [])
        filtered_notes = {nid: note for nid, note in NOTES_DB.items() if note['subject'] in allowed_subjects}
    else:
        filtered_notes = NOTES_DB
    for nid, note in list(filtered_notes.items())[:15]:
        kb.append([InlineKeyboardButton(f"{note['subject']} - {note['title']}", callback_data=f"note_view|{nid}")])
    if not filtered_notes:
        kb.append([InlineKeyboardButton("No notes for this level yet!", callback_data="back_features")])
    kb.append([InlineKeyboardButton("Back", callback_data="back_features")])
    return InlineKeyboardMarkup(kb)
def get_icai_keyboard():
    return InlineKeyboardMarkup([[InlineKeyboardButton("Latest", callback_data="icai_latest")],[InlineKeyboardButton("Back", callback_data="back_features")]])
def get_doubt_keyboard():
    return InlineKeyboardMarkup([[InlineKeyboardButton("Ask Doubt", callback_data="doubt_ask")],[InlineKeyboardButton("Back", callback_data="back_features")]])
def get_reminder_keyboard():
    kb = [
        [InlineKeyboardButton("🌅 Morning Study - 6:00 AM", callback_data="rem_set|06:00|Morning Study")],
        [InlineKeyboardButton("☀️ Afternoon Study - 2:00 PM", callback_data="rem_set|14:00|Afternoon Study")],
        [InlineKeyboardButton("🌙 Evening Study - 8:00 PM", callback_data="rem_set|20:00|Evening Study")],
        [InlineKeyboardButton("📝 Daily Quiz - 7:00 AM", callback_data="rem_set|07:00|Daily Quiz")],
        [InlineKeyboardButton("⏰ Custom Reminder", callback_data="rem_custom")],
        [InlineKeyboardButton("📋 My Reminders", callback_data="rem_my")],
        [InlineKeyboardButton("❌ Clear All", callback_data="rem_clear")],
        [InlineKeyboardButton("🔙 Back", callback_data="back_features")]
    ]
    return InlineKeyboardMarkup(kb)

def get_reminder_set_success_keyboard():
    return InlineKeyboardMarkup([
        [InlineKeyboardButton("📋 My Reminders", callback_data="rem_my")],
        [InlineKeyboardButton("🔙 Back to Reminders", callback_data="rem_back")],
        [InlineKeyboardButton("🏠 Main Menu", callback_data="back_features")]
    ])

async def send_reminder_alarm(context: ContextTypes.DEFAULT_TYPE):
    job = context.job
    uid = job.data['uid']
    label = job.data['label']
    try:
        await context.bot.send_message(
            chat_id=uid,
            text=f"⏰🔔 REMINDER ALARM! 🔔⏰\n\n📚 {label}\n\n🔥 Time to Study! Let's crack CA! 💪🚀\n\n👉 /start to open My CA Buddy"
        )
    except Exception as e:
        print(f"Failed to send reminder to {uid}: {e}")

def schedule_user_reminder(application, uid, time_str, label):
    """Schedule daily reminder at time_str HH:MM"""
    try:
        h, m = map(int, time_str.split(':'))
        # Remove old jobs for this uid+label
        try:
            if application.job_queue:
                current_jobs = application.job_queue.get_jobs_by_name(f"rem_{uid}_{label}")
                for job in current_jobs:
                    job.schedule_removal()
        except:
            pass
        
        # Schedule daily
        if application.job_queue:
            application.job_queue.run_daily(
                send_reminder_alarm,
                time=datetime.time(hour=h, minute=m),
                data={'uid': uid, 'label': label},
                name=f"rem_{uid}_{label}"
            )
        return True
    except Exception as e:
        print(f"Schedule error: {e}")
        return False

def update_streak(uid):
    today = date.today()
    d = user_data.get(uid, {})
    last = d.get("last_date")
    streak = d.get("streak", 0)
    if last is None:
        streak = 1
    elif last == today:
        pass
    elif last == date.fromordinal(today.toordinal() - 1):
        streak += 1
    else:
        streak = 1
    user_data[uid]["last_date"] = today
    user_data[uid]["streak"] = streak
    return streak

async def handle_custom_reminder_text(update: Update, context: ContextTypes.DEFAULT_TYPE):
    txt = update.message.text.strip()
    # Check if looks like time format or awaiting flag is set
    is_time_format = False
    try:
        first = txt.split(" ",1)[0]
        if ":" in first:
            h_str, m_str = first.split(":")
            int(h_str); int(m_str)
            is_time_format = True
    except:
        pass
    
    if context.user_data.get("awaiting_reminder") or is_time_format:
        # If not awaiting but looks like time, still try to set
        if not is_time_format and context.user_data.get("awaiting_reminder"):
            # User sent something that is not time format while awaiting
            await update.message.reply_text(
                f"❌ Invalid format! Use HH:MM Message\nExample: 06:30 Morning Revision\nYou sent: {txt}",
                reply_markup=InlineKeyboardMarkup([[InlineKeyboardButton("🔙 Back", callback_data="rem_back")]])
            )
            return
        try:
            parts = txt.split(" ", 1)
            time_str = parts[0]
            label = parts[1] if len(parts)>1 else "Study Reminder"
            # Validate time HH:MM
            if ":" not in time_str:
                raise ValueError("Use HH:MM format")
            h, m = map(int, time_str.split(":"))
            if not (0 <= h <= 23 and 0 <= m <= 59):
                raise ValueError("Hour 0-23, Minute 0-59")
            # Normalize time
            time_str = f"{h:02d}:{m:02d}"
            uid = update.effective_user.id
            if uid not in user_data:
                user_data[uid] = {"score": 0, "attempted": 0, "correct": 0, "wrong": 0, "streak": 0, "last_date": None}
            if "reminders" not in user_data[uid]:
                user_data[uid]["reminders"] = []
            user_data[uid]["reminders"].append({"time": time_str, "label": label, "active": True})
            save_reminders()
            try:
                schedule_user_reminder(context.application, uid, time_str, label)
            except Exception as se:
                print(f"Schedule error in custom: {se}")
            context.user_data["awaiting_reminder"] = False
            await update.message.reply_text(
                f"✅ CUSTOM REMINDER SET! 🔔\n\n⏰ Time: {time_str}\n📚 For: {label}\n\n🔔 Daily alarm active! 🚀\n\n⏰ At {time_str} you will get alarm! 🔔",
                reply_markup=get_reminder_set_success_keyboard()
            )
            print(f"Custom reminder set for {uid} at {time_str} - {label}")
        except Exception as e:
            await update.message.reply_text(
                f"❌ Invalid format! Use HH:MM Message\nExample: 06:30 Morning Revision\nError: {e}",
                reply_markup=InlineKeyboardMarkup([[InlineKeyboardButton("🔙 Back", callback_data="rem_back")]])
            )
            print(f"Custom reminder error: {e} for text {txt}")
        return
    return

async def start(update: Update, context: ContextTypes.DEFAULT_TYPE):
    uid = update.effective_user.id
    name = update.effective_user.first_name or "CA Aspirant"
    if uid not in user_data:
        user_data[uid] = {"score": 0, "attempted": 0, "correct": 0, "wrong": 0, "streak": 0, "last_date": None}
    user_data[uid]["q_index"] = 0
    user_data[uid].pop("subject", None)
    user_data[uid].pop("level", None)
    streak = update_streak(uid)
    global_leaderboard[uid] = global_leaderboard.get(uid, {"name": name, "score": 0})
    global_leaderboard[uid]["name"] = name
    track_user_for_stats(update.effective_user)
    welcome_text = f"🎉✨ Welcome {name}! ✨🎉\n\n📚 Welcome to My CA Buddy - Your CA Success Partner! 📚\n👨‍🏫 Created by Mr. Rakesh Sharma 💙\n🚀 Your CA Success Journey Starts Here! 🚀\n\n🔥 Streak: {streak} days! Keep it up! 💪🌟\n\n👇 Select your Level: 👇"
    contact_kb = InlineKeyboardMarkup([[InlineKeyboardButton("📩 Contact Rakesh Sharma", url="https://www.instagram.com/rakeshsharma_100")],[InlineKeyboardButton("📚 Foundation", callback_data="level_Foundation")],[InlineKeyboardButton("🎯 Inter", callback_data="level_Inter")],[InlineKeyboardButton("🎓 Final", callback_data="level_Final")],])
    await update.message.reply_text(welcome_text, reply_markup=contact_kb)

async def stats_command(update: Update, context: ContextTypes.DEFAULT_TYPE):
    try:
        track_user_for_stats(update.effective_user)
        uid = update.effective_user.id
        if ADMIN_ID != 0 and uid != ADMIN_ID:
            await update.message.reply_text("You are not authorized! Only admin can view stats.")
            return
        total = len(all_users)
        total_q = total_quizzes_started
        msg = f"My CA Buddy - Bot Stats Total Users: {total} Total Quizzes: {total_q}"
        await update.message.reply_text(msg)
    except Exception as e:
        await update.message.reply_text(f"Error: {e}")

async def users_command(update: Update, context: ContextTypes.DEFAULT_TYPE):
    uid = update.effective_user.id
    if ADMIN_ID != 0 and uid != ADMIN_ID:
        return
    if not all_users:
        await update.message.reply_text("No users yet!")
        return
    msg = f"👥 Total {len(all_users)} Users - IDs for ban/premium:\n\n"
    for u_id, info in list(all_users.items())[:20]:
        uname = f"@{info['username']}" if info.get('username') else "No username"
        msg += f"👤 {info['name']} ({uname})\n🆔 ID: {u_id} - {info['last_seen']}\n\n"
    msg += "\nUse: /makepremium <ID> or /ban <ID>"
    await update.message.reply_text(msg)

async def addq_command(update: Update, context: ContextTypes.DEFAULT_TYPE):
    uid = update.effective_user.id
    if ADMIN_ID != 0 and uid != ADMIN_ID:
        await update.message.reply_text("Only admin!")
        return
    text = update.message.text
    if "|" not in text:
        await update.message.reply_text("Format: /addq Subject | Question | Correct | W1 | W2 | W3")
        return
    try:
        content = text.replace("/addq", "").strip()
        parts = [p.strip() for p in content.split("|")]
        if len(parts) < 6:
            await update.message.reply_text(f"Need 6 parts! You gave {len(parts)}")
            return
        subject = parts[0]
        question = parts[1]
        correct = parts[2]
        wrongs = parts[3:6]
        if subject not in QUIZ_BANK:
            await update.message.reply_text(f"Subject {subject} not found! Available: {', '.join(QUIZ_BANK.keys())}")
            return
        pos = random.randint(0, 3)
        opts = wrongs.copy()
        opts.insert(pos, correct)
        q_data = [f"Q Custom: {question}", opts, pos]
        QUIZ_BANK[subject].append(q_data)
        save_custom_question(subject, q_data)
        await update.message.reply_text(f"Added! {subject} - {question} - Correct: {correct} - Total: {len(QUIZ_BANK[subject])}")
    except Exception as e:
        await update.message.reply_text(f"Error: {e}")

async def listq_command(update: Update, context: ContextTypes.DEFAULT_TYPE):
    uid = update.effective_user.id
    if ADMIN_ID != 0 and uid != ADMIN_ID:
        return
    msg = "Questions Count:\n"
    for subj, qs in QUIZ_BANK.items():
        msg += f"{subj}: {len(qs)} Qs\n"
    msg += f"Total: {sum(len(v) for v in QUIZ_BANK.values())} Qs"
    await update.message.reply_text(msg)

async def addnote_command(update: Update, context: ContextTypes.DEFAULT_TYPE):
    uid = update.effective_user.id
    if ADMIN_ID != 0 and uid != ADMIN_ID:
        await update.message.reply_text("Only admin!")
        return
    text = update.message.text
    if "|" not in text:
        await update.message.reply_text("Format: /addnote Subject | Title | Content | Tip")
        return
    try:
        content = text.replace("/addnote", "").strip()
        parts = [p.strip() for p in content.split("|")]
        if len(parts) < 3:
            await update.message.reply_text("Need 3 parts!")
            return
        subject = parts[0]
        title = parts[1]
        content_text = parts[2] if len(parts) > 2 else ""
        tip = parts[3] if len(parts) > 3 else ""
        note_id = f"{subject}_{len(NOTES_DB)+1}"
        NOTES_DB[note_id] = {"subject": subject, "title": title, "content": content_text, "tip": tip, "date": str(date.today())}
        save_notes()
        await update.message.reply_text(f"✅ Note Added Successfully! 🎉\n\n📚 Subject: {subject}\n📖 Title: {title}\n\nTotal Notes: {len(NOTES_DB)}\n🚀 Students can see in Notes Vault!")
    except Exception as e:
        await update.message.reply_text(f"Error: {e}")

async def listnotes_command(update: Update, context: ContextTypes.DEFAULT_TYPE):
    uid = update.effective_user.id
    if ADMIN_ID != 0 and uid != ADMIN_ID:
        return
    if not NOTES_DB:
        await update.message.reply_text("No notes yet!")
        return
    msg = f"Total {len(NOTES_DB)} Notes:\n"
    for nid, note in list(NOTES_DB.items())[:10]:
        msg += f"{note['subject']} - {note['title']} ({note['date']})\n"
    await update.message.reply_text(msg)

async def goodmorning_command(update: Update, context: ContextTypes.DEFAULT_TYPE):
    uid = update.effective_user.id
    if ADMIN_ID != 0 and uid != ADMIN_ID:
        await update.message.reply_text("Only admin!")
        return
    msg = random.choice(GOOD_MORNING_MSGS)
    full_msg = f"☀️ {msg}\n\n━━━━━━━━━━━━━━\n📚 My CA Buddy - @ca_withrakesh_bot\n👨‍🏫 By Mr. Rakesh Sharma 💙\n🔗 t.me/ca_withrakesh_bot"
    sent = 0
    for user_id in list(all_users.keys()):
        try:
            await context.bot.send_message(chat_id=user_id, text=full_msg)
            sent += 1
        except:
            pass
    await update.message.reply_text(f"Good Morning sent to {sent} users!\n{msg}")

async def setdaily_command(update: Update, context: ContextTypes.DEFAULT_TYPE):
    global daily_enabled
    uid = update.effective_user.id
    if ADMIN_ID != 0 and uid != ADMIN_ID:
        return
    daily_enabled = not daily_enabled
    status = "ON" if daily_enabled else "OFF"
    await update.message.reply_text(f"Daily Good Morning Auto: {status} Time: 6:00 AM IST daily")


async def photobroadcast_command(update: Update, context: ContextTypes.DEFAULT_TYPE):
    uid = update.effective_user.id
    if ADMIN_ID != 0 and uid != ADMIN_ID:
        await update.message.reply_text("⛔ Only admin!")
        return
    # Check if reply to photo/document
    reply = update.message.reply_to_message
    if reply:
        sent = 0
        if reply.photo:
            photo_id = reply.photo[-1].file_id
            caption = " ".join(context.args) if context.args else reply.caption or "📸 From My CA Buddy - @ca_withrakesh_bot"
            for user_id in list(all_users.keys()):
                try:
                    await context.bot.send_photo(chat_id=user_id, photo=photo_id, caption=caption)
                    sent += 1
                except:
                    pass
            await update.message.reply_text(f"✅ Photo broadcast to {sent} users!")
            return
        elif reply.document:
            doc_id = reply.document.file_id
            caption = " ".join(context.args) if context.args else reply.caption or "📄 Notes from My CA Buddy"
            for user_id in list(all_users.keys()):
                try:
                    await context.bot.send_document(chat_id=user_id, document=doc_id, caption=caption)
                    sent += 1
                except:
                    pass
            await update.message.reply_text(f"✅ Document broadcast to {sent} users!")
            return
    # If no reply, check if current message has photo
    if update.message.photo:
        photo_id = update.message.photo[-1].file_id
        caption = " ".join(context.args) if context.args else update.message.caption or "📸 My CA Buddy"
        # Remove command from caption
        if caption.startswith("/photobroadcast"):
            caption = caption.replace("/photobroadcast","").strip() or "📸 My CA Buddy"
        sent = 0
        for user_id in list(all_users.keys()):
            try:
                await context.bot.send_photo(chat_id=user_id, photo=photo_id, caption=caption)
                sent += 1
            except:
                pass
        await update.message.reply_text(f"✅ Photo broadcast to {sent} users!")
        return
    await update.message.reply_text("📸 Photo Broadcast Usage:\n\n1. Send a photo with caption, then reply to it with:\n/photobroadcast Your caption\n\n2. Or send PDF and reply:\n/photobroadcast\n\n3. Direct: Send photo with /photobroadcast in caption")

async def makepremium_command(update: Update, context: ContextTypes.DEFAULT_TYPE):
    uid = update.effective_user.id
    if ADMIN_ID != 0 and uid != ADMIN_ID:
        return
    if not context.args:
        await update.message.reply_text("Usage: /makepremium <user_id>\nExample: /makepremium 123456789")
        return
    try:
        target_id = int(context.args[0])
        PREMIUM_USERS[target_id] = {"date": str(date.today()), "by": uid}
        try:
            with open(PREMIUM_FILE, 'w') as f:
                json.dump(PREMIUM_USERS, f)
        except:
            pass
        await update.message.reply_text(f"✅ Premium given to {target_id}! 👑\nThey now have premium access!")
        try:
            await context.bot.send_message(chat_id=target_id, text="🎉 Congratulations! 👑\nYou are now PREMIUM user of My CA Buddy!\n✨ Access to all premium features!\n📚 By Mr. Rakesh Sharma")
        except:
            pass
    except Exception as e:
        await update.message.reply_text(f"Error: {e}")

async def removepremium_command(update: Update, context: ContextTypes.DEFAULT_TYPE):
    uid = update.effective_user.id
    if ADMIN_ID != 0 and uid != ADMIN_ID:
        return
    if not context.args:
        await update.message.reply_text("Usage: /removepremium <user_id>")
        return
    try:
        target_id = int(context.args[0])
        if target_id in PREMIUM_USERS:
            del PREMIUM_USERS[target_id]
            try:
                with open(PREMIUM_FILE, 'w') as f:
                    json.dump(PREMIUM_USERS, f)
            except:
                pass
            await update.message.reply_text(f"✅ Premium removed from {target_id}")
        else:
            await update.message.reply_text(f"User {target_id} is not premium!")
    except Exception as e:
        await update.message.reply_text(f"Error: {e}")

async def premiumusers_command(update: Update, context: ContextTypes.DEFAULT_TYPE):
    uid = update.effective_user.id
    if ADMIN_ID != 0 and uid != ADMIN_ID:
        return
    if not PREMIUM_USERS:
        await update.message.reply_text("No premium users yet!\nUse /makepremium <id>")
        return
    msg = f"👑 Premium Users ({len(PREMIUM_USERS)}):\n\n"
    for p_id, info in list(PREMIUM_USERS.items())[:20]:
        name = all_users.get(p_id, {}).get("name", "Unknown")
        msg += f"• {name} - {p_id} - {info.get('date','')}\n"
    await update.message.reply_text(msg)

async def analytics_command(update: Update, context: ContextTypes.DEFAULT_TYPE):
    uid = update.effective_user.id
    if ADMIN_ID != 0 and uid != ADMIN_ID:
        await update.message.reply_text("⛔ Only admin!")
        return
    total = len(all_users)
    premium = len(PREMIUM_USERS)
    total_q = total_quizzes_started
    # Calculate today's active
    today_str = datetime.datetime.now().strftime("%d-%m-%Y")
    today_active = sum(1 for u in all_users.values() if today_str in u.get('last_seen',''))
    week_active = len([u for u in all_users.values() if '12-' in u.get('last_seen','')])  # rough
    msg = f"📊 My CA Buddy - Advanced Analytics\n━━━━━━━━━━━━━━\n👥 Total Users: {total}\n🔥 Today Active: {today_active}\n👑 Premium Users: {premium}\n📝 Total Quizzes Started: {total_q}\n\n📈 Growth:\n• Total Users: {total}\n• Premium Ratio: {(premium/total*100) if total>0 else 0:.1f}%\n• Avg Quizzes/User: {(total_q/total) if total>0 else 0:.1f}\n\n🏆 Top Users by Quizzes:\n"
    sorted_users = sorted(all_users.items(), key=lambda x: x[1].get('quizzes',0), reverse=True)[:5]
    for i, (u_id, info) in enumerate(sorted_users, 1):
        msg += f"{i}. {info['name']} - {info.get('quizzes',0)} quizzes\n"
    msg += f"\n🔗 Bot: @ca_withrakesh_bot\n👨‍🏫 By Mr. Rakesh Sharma"
    await update.message.reply_text(msg)

async def sendpdf_command(update: Update, context: ContextTypes.DEFAULT_TYPE):
    uid = update.effective_user.id
    if ADMIN_ID != 0 and uid != ADMIN_ID:
        return
    reply = update.message.reply_to_message
    if not reply or not reply.document:
        await update.message.reply_text("📄 Usage: Reply to a PDF/document with /sendpdf\n\nSend a PDF first, then reply to it with /sendpdf")
        return
    doc_id = reply.document.file_id
    caption = " ".join(context.args) if context.args else "📚 Notes from My CA Buddy - @ca_withrakesh_bot"
    sent = 0
    for user_id in list(all_users.keys()):
        try:
            await context.bot.send_document(chat_id=user_id, document=doc_id, caption=caption)
            sent += 1
        except:
            pass
    await update.message.reply_text(f"✅ PDF sent to {sent} users!")

async def checkpremium_command(update: Update, context: ContextTypes.DEFAULT_TYPE):
    uid = update.effective_user.id
    is_premium = uid in PREMIUM_USERS
    if is_premium:
        await update.message.reply_text("👑 You are PREMIUM user! ✨\nAccess to all features!")
    else:
        await update.message.reply_text("🆓 You are FREE user\nContact @ca_withrakesh_bot admin for premium!")



async def myid_command(update: Update, context: ContextTypes.DEFAULT_TYPE):
    uid = update.effective_user.id
    name = update.effective_user.first_name
    await update.message.reply_text(f"🆔 Your ID:\n\n👤 Name: {name}\n🆔 ID: {uid}\n\n📩 Send this ID to @ca_withrakesh_bot admin for premium! 👑")

async def getid_command(update: Update, context: ContextTypes.DEFAULT_TYPE):
    uid = update.effective_user.id
    if ADMIN_ID != 0 and uid != ADMIN_ID:
        await update.message.reply_text("⛔ Only admin!")
        return
    reply = update.message.reply_to_message
    if reply:
        target_id = reply.from_user.id
        target_name = reply.from_user.first_name
        target_username = f"@{reply.from_user.username}" if reply.from_user.username else "No username"
        await update.message.reply_text(f"🆔 User ID Found:\n\n👤 Name: {target_name}\n{target_username}\n🆔 ID: {target_id}\n\nUse:\n👑 /makepremium {target_id}\n⛔ /ban {target_id}")
    else:
        await update.message.reply_text("❓ Usage: Reply to any user's message with /getid\n\nExample: User forwarded a message, reply to it with /getid - you will get his ID!")


async def admin_help_command(update: Update, context: ContextTypes.DEFAULT_TYPE):
    uid = update.effective_user.id
    if ADMIN_ID != 0 and uid != ADMIN_ID:
        await update.message.reply_text("⛔ Only admin!")
        return
    msg = (
        "🔐 ADMIN COMMANDS - Only for Rakesh Sharma 💙\n"
        "━━━━━━━━━━━━━━\n\n"
        "📊 STATS:\n"
        "📊 /stats - Bot stats\n"
        "👥 /users - User list\n"
        "📈 /analytics - Advanced analytics\n"
        "📤 /exportusers - Export users\n\n"
        "📢 BROADCAST:\n"
        "📢 /broadcast <text> - Text to all\n"
        "📸 /photobroadcast - Photo to all (reply to photo) 📸\n"
        "📄 /sendpdf - PDF to all (reply to PDF)\n"
        "🎉 /announce <text> - Announcement\n"
        "🌅 /goodmorning - Send Good Morning now 🔥\n"
        "⏰ /setdaily - ON/OFF Daily 6 AM auto ⏰\n\n"
        "📝 QUESTIONS:\n"
        "📝 /addq Subject | Q | Correct | W1 | W2 | W3\n"
        "📊 /listq - List Qs count\n\n"
        "📚 NOTES:\n"
        "📚 /addnote Subject | Title | Content | Tip\n"
        "📚 /listnotes - List notes\n\n"
        "👑 PREMIUM:\n"
        "👑 /makepremium <id> - Make premium\n"
        "❌ /removepremium <id> - Remove premium\n"
        "👑 /premiumusers - List premium users\n"
        "🔍 /checkpremium - Check premium\n\n"
        "🎁 POINTS & BAN:\n"
        "🎁 /givepoints <id> <pts>\n"
        "🔄 /resetpoints <id>\n"
        "⛔ /ban <id> - Ban user\n\n"
        "🆔 ID COMMANDS:\n🆔 /myid - Get your own ID\n🔍 /getid - Reply to message to get ID\n\n🔐 /adminhelp - This help list"
    )
    await update.message.reply_text(msg)


async def broadcast_command(update: Update, context: ContextTypes.DEFAULT_TYPE):
    uid = update.effective_user.id
    if ADMIN_ID != 0 and uid != ADMIN_ID:
        await update.message.reply_text("Only admin!")
        return
    if not context.args:
        await update.message.reply_text("Usage: /broadcast Your message")
        return
    text = " ".join(context.args)
    broadcast_text = f"Announcement from Mr. Rakesh Sharma\n{text}\nMy CA Buddy - @ca_withrakesh_bot"
    sent = 0
    for user_id in list(all_users.keys()):
        try:
            await context.bot.send_message(chat_id=user_id, text=broadcast_text)
            sent += 1
        except:
            pass
    await update.message.reply_text(f"Broadcast to {sent} users!")

async def announce_command(update: Update, context: ContextTypes.DEFAULT_TYPE):
    uid = update.effective_user.id
    if ADMIN_ID != 0 and uid != ADMIN_ID:
        await update.message.reply_text("Only admin!")
        return
    if not context.args:
        await update.message.reply_text("Usage: /announce Your message")
        return
    text = " ".join(context.args)
    announce_text = f"ANNOUNCEMENT\n{text}\nBy Mr. Rakesh Sharma @ca_withrakesh_bot"
    sent = 0
    for user_id in list(all_users.keys()):
        try:
            await context.bot.send_message(chat_id=user_id, text=announce_text)
            sent += 1
        except:
            pass
    await update.message.reply_text(f"Announcement to {sent} users!")

async def givepoints_command(update: Update, context: ContextTypes.DEFAULT_TYPE):
    uid = update.effective_user.id
    if ADMIN_ID != 0 and uid != ADMIN_ID:
        return
    if len(context.args) < 2:
        return
    try:
        target_id = int(context.args[0])
        points = int(context.args[1])
        if target_id not in global_leaderboard:
            global_leaderboard[target_id] = {"name": "User", "score": 0}
        global_leaderboard[target_id]["score"] += points
        await update.message.reply_text(f"Gave {points} to {target_id}")
    except Exception as e:
        await update.message.reply_text(f"Error {e}")

async def resetpoints_command(update: Update, context: ContextTypes.DEFAULT_TYPE):
    uid = update.effective_user.id
    if ADMIN_ID != 0 and uid != ADMIN_ID:
        return
    if not context.args:
        return
    try:
        target_id = int(context.args[0])
        if target_id in global_leaderboard:
            global_leaderboard[target_id]["score"] = 0
        await update.message.reply_text(f"Reset {target_id}")
    except:
        pass

async def ban_command(update: Update, context: ContextTypes.DEFAULT_TYPE):
    uid = update.effective_user.id
    if ADMIN_ID != 0 and uid != ADMIN_ID:
        return
    if not context.args:
        return
    try:
        target_id = int(context.args[0])
        if target_id in all_users:
            del all_users[target_id]
        if target_id in user_data:
            del user_data[target_id]
        if target_id in global_leaderboard:
            del global_leaderboard[target_id]
        save_users()
        await update.message.reply_text(f"Banned {target_id}")
    except Exception as e:
        await update.message.reply_text(f"Error {e}")

async def exportusers_command(update: Update, context: ContextTypes.DEFAULT_TYPE):
    uid = update.effective_user.id
    if ADMIN_ID != 0 and uid != ADMIN_ID:
        return
    if not all_users:
        await update.message.reply_text("No users")
        return
    msg = ""
    for u_id, info in list(all_users.items())[:30]:
        msg += f"{u_id} {info['name']} {info['last_seen']}\n"
    await update.message.reply_text(msg[:4000])

def schedule_daily_goodmorning(bot_app):
    import asyncio
    print("Daily scheduler started - 6 AM IST")
    last_sent_date = None
    while True:
        try:
            now = datetime.datetime.now()
            current_date = now.date()
            if now.hour == 0 and now.minute == 30 and last_sent_date != current_date and daily_enabled:
                if all_users:
                    msg = random.choice(GOOD_MORNING_MSGS)
                    full_msg = f"☀️ {msg}\n\n━━━━━━━━━━━━━━\n📚 My CA Buddy - @ca_withrakesh_bot\n👨‍🏫 By Mr. Rakesh Sharma 💙\n🔗 t.me/ca_withrakesh_bot"
                    loop = asyncio.new_event_loop()
                    asyncio.set_event_loop(loop)
                    for user_id in list(all_users.keys()):
                        try:
                            loop.run_until_complete(bot_app.bot.send_message(chat_id=user_id, text=full_msg))
                        except:
                            pass
                    last_sent_date = current_date
                    print(f"Daily GM sent to {len(all_users)}!")
            time.sleep(60)
        except Exception as e:
            print(f"Scheduler error: {e}")
            time.sleep(60)

async def button_handler(update: Update, context: ContextTypes.DEFAULT_TYPE):
    query = update.callback_query
    await query.answer()
    data = query.data
    uid = query.from_user.id
    name = query.from_user.first_name or "CA Aspirant"
    if data.startswith("level_"):
        level = data.split("level_")[1]
        if uid not in user_data:
            user_data[uid] = {}
        user_data[uid].update({"level": level})
        update_streak(uid)
        streak = user_data[uid].get("streak",1)
        await query.message.reply_text(f"✅ Awesome {name}! 🌟 Level: {level} selected!\n🔥 Streak: {streak} days! Keep going! 💪\n\n👇 Select Feature: 👇", reply_markup=get_main_menu())
    elif data.startswith("tt_"):
        level = user_data.get(uid, {}).get("level", "Inter")
        if data == "tt_custom":
            await query.message.reply_text("Custom Time Table - Use options", reply_markup=get_timetable_keyboard())
        else:
            hours = int(data.split("_")[1])
            tt = generate_timetable(level, hours, name)
            kb = [[InlineKeyboardButton(f"Start {hours}H Challenge!", callback_data=f"tt_start_{hours}")],[InlineKeyboardButton("Change Hours", callback_data="feat_Time Table")],[InlineKeyboardButton("Back", callback_data="back_features")]]
            await query.message.reply_text(tt, reply_markup=InlineKeyboardMarkup(kb))
    elif data.startswith("tt_start_"):
        hours = data.split("_")[2]
        user_data[uid]["timetable_hours"] = hours
        await query.message.reply_text(f"🔥 {hours} Hours Challenge Started! 💪\n🎯 Today target set! Go for it! 🚀", reply_markup=get_main_menu())
    elif data.startswith("growth_"):
        period = data.split("_")[1]
        report = generate_growth_report(uid, period, name)
        await query.message.reply_text(report, reply_markup=get_main_menu())
    elif data.startswith("formula_level|"):
        if "back" in data:
            await query.message.reply_text(f"Formula Sheets - Select Level:", reply_markup=get_formula_level_keyboard())
        else:
            level = data.split("|")[1]
            await query.message.reply_text(f"{level} - Select Subject:", reply_markup=get_formula_subject_keyboard(level))
    elif data.startswith("formula_sub|"):
        parts = data.split("|")
        level = parts[1] if len(parts)>1 else "Inter"
        subject = parts[2] if len(parts)>2 else ""
        await query.message.reply_text(f"{level} - {subject} - Select Chapter:", reply_markup=get_formula_chapter_keyboard(level, subject))
    elif data.startswith("formula_ch|"):
        try:
            parts = data.split("|")
            level = parts[1]
            subject = parts[2]
            idx = int(parts[3])
            chapters = list(FORMULA_DB.get(level, {}).get(subject, {}).keys())
            formulas = list(FORMULA_DB.get(level, {}).get(subject, {}).values())
            if idx < len(chapters):
                ch_name = chapters[idx]
                ch_formulas = formulas[idx]
                page_text = f"FORMULA SHEET Level: {level} Subject: {subject} Chapter: {ch_name} {ch_formulas} Tip: Screenshot lele!"
                kb = [[InlineKeyboardButton("Back", callback_data=f"formula_sub|{level}|{subject}")],[InlineKeyboardButton("Main Menu", callback_data="back_features")]]
                await query.message.reply_text(page_text, reply_markup=InlineKeyboardMarkup(kb))
        except Exception as e:
            await query.message.reply_text(f"Error: {e}", reply_markup=get_main_menu())
    elif data == "change_level":
        await query.message.reply_text("Select Level:", reply_markup=get_level_keyboard())
    elif data.startswith("feat_"):
        feat = data.split("feat_")[1]
        level = user_data.get(uid, {}).get("level", "Inter")
        if "Quiz" in feat:
            await query.message.reply_text(f"Quiz - {level} Select Subject:", reply_markup=get_subject_keyboard(level))
        elif "Leaderboard" in feat:
            sorted_board = sorted(global_leaderboard.items(), key=lambda x: x[1]["score"], reverse=True)[:5]
            if not sorted_board:
                text = "Leaderboard empty! Be first!"
            else:
                text = "Top 5 CA Champions\n"
                for i, (uid_, info) in enumerate(sorted_board):
                    text += f"{i+1}. {info['name']} - {info['score']} pts\n"
            await query.message.reply_text(text, reply_markup=get_main_menu())
        elif "Time Table" in feat:
            await query.message.reply_text(f"Time Table - {level}", reply_markup=get_timetable_keyboard())
        elif "Study Growth" in feat:
            await query.message.reply_text(f"Study Growth - {level}", reply_markup=get_growth_keyboard())
        elif "Notes Vault" in feat:
            # Filter notes by current level
            current_level = user_data.get(uid, {}).get("level", None)
            if not NOTES_DB:
                await query.message.reply_text("📓 Notes Vault empty! Admin will add notes soon! Use /addnote", reply_markup=get_main_menu())
            else:
                # Count notes for this level
                if current_level:
                    allowed = SUBJECTS.get(current_level, [])
                    count = len([n for n in NOTES_DB.values() if n['subject'] in allowed])
                    await query.message.reply_text(f"📓 Notes Vault - {current_level} - {count} notes (out of {len(NOTES_DB)} total):", reply_markup=get_notes_keyboard(current_level))
                else:
                    await query.message.reply_text(f"📓 Notes Vault - {len(NOTES_DB)} notes:", reply_markup=get_notes_keyboard())
        elif "Formula Sheets" in feat:
            await query.message.reply_text(f"Formula Sheets - Select Level:", reply_markup=get_formula_level_keyboard())
        elif "Progress Report" in feat:
            d = user_data.get(uid, {})
            attempted = d.get("attempted", 0)
            correct = d.get("correct", 0)
            pct = (correct/attempted*100) if attempted>0 else 0
            report = f"Full Report - {name} Attempted: {attempted} Correct: {correct} Accuracy: {pct:.1f}% Points: {global_leaderboard.get(uid, {}).get('score',0)}"
            await query.message.reply_text(report, reply_markup=get_main_menu())
        elif "Reminder" in feat:
            await query.message.reply_text(
                f"⏰ REMINDER SETUP - {name} ⏰\n\nSelect a reminder to set alarm!\nAt that time bot will send you alarm notification! 🔔\n\n👇 Choose:",
                reply_markup=get_reminder_keyboard()
            )
        else:
            await query.message.reply_text(f"{feat} - Coming Soon! 🚀\nAdmin will add soon!", reply_markup=get_main_menu())
    elif data.startswith("rem_set|"):
        # Set reminder with time|label
        try:
            _, time_str, label = data.split("|")
            if uid not in user_data:
                user_data[uid] = {"score": 0, "attempted": 0, "correct": 0, "wrong": 0, "streak": 0, "last_date": None}
            if "reminders" not in user_data[uid]:
                user_data[uid]["reminders"] = []
            # Add to list
            user_data[uid]["reminders"].append({"time": time_str, "label": label, "active": True})
            # Schedule it
            try:
                schedule_user_reminder(context.application, uid, time_str, label)
            except:
                pass
            await query.message.reply_text(
                f"✅ REMINDER SET! 🔔\n\n⏰ Time: {time_str}\n📚 For: {label}\n\n🔔 Daily alarm set! Bot will send you notification daily at {time_str}!\n\n💪 Stay consistent! 🚀",
                reply_markup=get_reminder_set_success_keyboard()
            )
        except Exception as e:
            await query.message.reply_text(f"❌ Failed to set reminder: {e}", reply_markup=get_reminder_keyboard())

    elif data == "rem_custom":
        context.user_data["awaiting_reminder"] = True
        await query.message.reply_text(
            "⏰ CUSTOM REMINDER ⏰\n\nSend time in format:\n`HH:MM Your Message`\n\nExample:\n`06:30 Morning Revision`\n`21:00 Tax Revision`\n\n👇 Send now:",
            reply_markup=InlineKeyboardMarkup([[InlineKeyboardButton("🔙 Back", callback_data="rem_back")]])
        )

    elif data == "rem_my":
        rems = user_data.get(uid, {}).get("reminders", [])
        if not rems:
            txt = "📋 No reminders set yet!\n\nSet a reminder from below:"
            await query.message.reply_text(txt, reply_markup=get_reminder_keyboard())
        else:
            txt = f"📋 YOUR REMINDERS - {name} ({len(rems)})\n━━━━━━━━━━━━━━\n"
            for i, r in enumerate(rems, 1):
                txt += f"{i}. ⏰ {r['time']} - {r['label']}\n"
            txt += "\n🔔 Daily alarms active! 🚀"
            await query.message.reply_text(txt, reply_markup=get_reminder_keyboard())

    elif data == "rem_clear":
        if uid in user_data and "reminders" in user_data[uid]:
            user_data[uid]["reminders"] = []
            save_reminders()
        # Clear jobs
        try:
            if context.application.job_queue:
                for job in context.application.job_queue.jobs():
                    if job.name and job.name.startswith(f"rem_{uid}_"):
                        job.schedule_removal()
        except:
            pass
        await query.message.reply_text("🗑️ All reminders cleared! ✅", reply_markup=get_reminder_keyboard())

    elif data == "rem_back":
        await query.message.reply_text("⏰ REMINDER SETUP\n\nSelect a reminder:", reply_markup=get_reminder_keyboard())

    elif data == "back_features":
        await query.message.reply_text("Select Feature:", reply_markup=get_main_menu())
    elif data.startswith("sub_"):
        sub = data.split("sub_")[1]
        user_data[uid]["subject"] = sub
        user_data[uid]["q_index"] = 0
        global total_quizzes_started
        total_quizzes_started += 1
        if uid in all_users:
            all_users[uid]["quizzes"] += 1
        save_users()
        bank = QUIZ_BANK.get(sub, [])
        q, opts, _ = bank[0]
        kb = [[InlineKeyboardButton(o, callback_data=f"ans_{sub}_0_{i}")] for i, o in enumerate(opts)]
        await query.message.reply_text(f"Q1 [{sub}]\n\n{q}", reply_markup=InlineKeyboardMarkup(kb))
    elif data.startswith("ans_"):
        parts = data.split("_")
        if "FM-SM" in data:
            sub = "FM-SM"
            rest = data.replace(f"ans_{sub}_", "")
            q_idx_str, ans_idx_str = rest.split("_")
            q_idx = int(q_idx_str)
            ans_idx = int(ans_idx_str)
        else:
            sub = parts[1]
            q_idx = int(parts[2])
            ans_idx = int(parts[3])
        bank = QUIZ_BANK.get(sub, [])
        correct = bank[q_idx][2]
        q_text = bank[q_idx][0]
        user_data[uid]["attempted"] = user_data[uid].get("attempted",0) + 1
        is_correct = ans_idx == correct
        if is_correct:
            user_data[uid]["score"] = user_data[uid].get("score",0) + 1
            user_data[uid]["correct"] = user_data[uid].get("correct",0) + 1
            if uid not in global_leaderboard:
                global_leaderboard[uid] = {"name": name, "score": 0}
            global_leaderboard[uid]["score"] = global_leaderboard[uid].get("score",0) + 10
            global_leaderboard[uid]["name"] = name
            result = "Correct! Amazing! +10 Points!"
        else:
            user_data[uid]["wrong"] = user_data[uid].get("wrong",0) + 1
            result = f"Oops! Wrong! Correct Answer: {bank[q_idx][1][correct]} Keep learning!"
        await query.message.reply_text(f"{result}\n\nQ{q_idx+1} was: {q_text}")
        next_idx = q_idx + 1
        user_data[uid]["q_index"] = next_idx
        if next_idx < len(bank):
            streak = user_data[uid].get("streak",1)
            kb = [[InlineKeyboardButton("Back", callback_data="back_subjects"),InlineKeyboardButton("View Report", callback_data=f"report_{sub}")],[InlineKeyboardButton(f"Next (Q{next_idx+1}) Streak {streak}", callback_data=f"next_{sub}_{next_idx}")]]
            await query.message.reply_text("What next?", reply_markup=InlineKeyboardMarkup(kb))
        else:
            await query.message.reply_text(f"Quiz Completed! Score: {user_data[uid]['score']}/{user_data[uid]['attempted']}", reply_markup=get_main_menu())
    elif data.startswith("next_"):
        if "FM-SM" in data:
            sub = "FM-SM"
            idx = int(data.replace(f"next_{sub}_", ""))
        else:
            _, sub, idx = data.split("_")
            idx = int(idx)
        bank = QUIZ_BANK.get(sub, [])
        q, opts, _ = bank[idx]
        kb = [[InlineKeyboardButton(o, callback_data=f"ans_{sub}_{idx}_{i}")] for i, o in enumerate(opts)]
        await query.message.reply_text(f"Q{idx+1} [{sub}]\n\n{q}", reply_markup=InlineKeyboardMarkup(kb))
    elif data == "back_subjects":
        level = user_data.get(uid, {}).get("level", "Inter")
        await query.message.reply_text("Select Subject:", reply_markup=get_subject_keyboard(level))
    elif data.startswith("report_"):
        sub = data.split("report_")[1]
        d = user_data.get(uid, {})
        attempted = d.get("attempted", 0)
        correct = d.get("correct", 0)
        wrong = d.get("wrong", 0)
        streak = d.get("streak", 0)
        pct = (correct/attempted*100) if attempted>0 else 0
        report_text = f"Your Report - {sub} Name: {name} Streak: {streak} days Attempted: {attempted} Correct: {correct} Wrong: {wrong} Accuracy: {pct:.1f}%"
        kb = [[InlineKeyboardButton("Back to Subjects", callback_data="back_subjects")],[InlineKeyboardButton(f"Next (Q{d.get('q_index',0)+1})", callback_data=f"next_{sub}_{d.get('q_index',0)}")]]
        await query.message.reply_text(report_text, reply_markup=InlineKeyboardMarkup(kb))
    elif data.startswith("note_view|"):
        nid = data.split("|")[1]
        note = NOTES_DB.get(nid)
        if note:
            txt = f"📚 {note['subject']} - {note['title']}\n━━━━━━━━━━━━━━\n{note['content']}\n━━━━━━━━━━━━━━\n💡 Tip: {note['tip']}\n📅 {note['date']}"
            current_level = user_data.get(uid, {}).get("level", None)
            await query.message.reply_text(txt, reply_markup=get_notes_keyboard(current_level))
    else:
        await query.message.reply_text(f"{data} - Coming Soon!", reply_markup=get_main_menu())

def run_flask():
    port = int(os.environ.get("PORT", 10000))
    flask_app.run(host="0.0.0.0", port=port)

if __name__ == "__main__":
    load_users()
    t = threading.Thread(target=run_flask, daemon=True)
    t.start()
    app = Application.builder().token(TOKEN).build()
    app.add_handler(CommandHandler("start", start))
    app.add_handler(CommandHandler("stats", stats_command))
    app.add_handler(CommandHandler("users", users_command))
    app.add_handler(CommandHandler("adminhelp", admin_help_command))
    app.add_handler(CommandHandler("broadcast", broadcast_command))
    app.add_handler(CommandHandler("announce", announce_command))
    app.add_handler(CommandHandler("addq", addq_command))
    app.add_handler(CommandHandler("listq", listq_command))
    app.add_handler(CommandHandler("addnote", addnote_command))
    app.add_handler(CommandHandler("listnotes", listnotes_command))
    app.add_handler(CommandHandler("goodmorning", goodmorning_command))
    app.add_handler(CommandHandler("setdaily", setdaily_command))
    app.add_handler(CommandHandler("givepoints", givepoints_command))
    app.add_handler(CommandHandler("resetpoints", resetpoints_command))
    app.add_handler(CommandHandler("ban", ban_command))
    app.add_handler(CommandHandler("exportusers", exportusers_command))
    app.add_handler(CommandHandler("photobroadcast", photobroadcast_command))
    app.add_handler(CommandHandler("sendpdf", sendpdf_command))
    app.add_handler(CommandHandler("makepremium", makepremium_command))
    app.add_handler(CommandHandler("removepremium", removepremium_command))
    app.add_handler(CommandHandler("premiumusers", premiumusers_command))
    app.add_handler(CommandHandler("analytics", analytics_command))
    app.add_handler(CommandHandler("checkpremium", checkpremium_command))
    app.add_handler(CommandHandler("myid", myid_command))
    app.add_handler(CommandHandler("getid", getid_command))
    app.add_handler(MessageHandler(filters.TEXT & ~filters.COMMAND, handle_custom_reminder_text), group=0)
    app.add_handler(CallbackQueryHandler(button_handler))
    scheduler_thread = threading.Thread(target=schedule_daily_goodmorning, args=(app,), daemon=True)
    scheduler_thread.start()
    print("Bot started with Notes + Daily Good Morning + All Features!")
    # Start fallback reminder thread
    try:
        import threading
        checker_thread = threading.Thread(target=check_reminders_thread, args=(app,), daemon=True)
        checker_thread.start()
        print("Fallback reminder thread started!")
    except Exception as e:
        print(f"Failed to start checker: {e}")
    app.run_polling(drop_pending_updates=True)
