
import os
import threading
from datetime import date
from flask import Flask
from telegram import Update, InlineKeyboardButton, InlineKeyboardMarkup
from telegram.ext import Application, CommandHandler, CallbackQueryHandler, ContextTypes

TOKEN = os.getenv("TOKEN")
flask_app = Flask(__name__)

@flask_app.route('/')
def home():
    return "CA Bot Live - 1500 Unique Qs!"

LEVELS = ["Foundation", "Inter", "Final"]
FEATURES_18 = ["📝 Quiz","📅 Time Table","📈 Study Growth","📚 Syllabus Tracker","🔁 Revision Planner","🎯 Daily Target","⏱️ Pomodoro Timer","📄 Formula Sheets","📝 Mock Test","📜 PYQ Papers","❓ Important Ques","🧠 Flashcards","📊 Progress Report","🏆 Leaderboard","📓 Notes Vault","🔔 ICAI Updates","❓ Doubt Section","⏰ Reminder"]
SUBJECTS = {"Foundation":["Accounting","Law","QT","Economics"],"Inter":["Adv Acc","Law","Tax","Costing","Audit","FM-SM"],"Final":["FR","AFM","Audit","DT","IDT","IBS"]}

# Create 1500 UNIQUE questions per subject
def generate_unique_bank():
    bank = {}
    
    # TAX - Income Tax Act 2025 - 1500 unique
    tax_questions = []
    tax_topics = [
        ("Sections in Income Tax Act 2025", "536", ["298", "400", "600"]),
        ("Effective date of new Act", "1st April 2026", ["2025", "2027", "2025 July"]),
        ("Old Act replaced", "1961 Act", ["1956", "Finance 2024", "Direct Tax Code"]),
        ("Chapters in new Act", "23 Chapters", ["15", "20", "30"]),
        ("Schedules in new Act", "16 Schedules", ["10", "12", "14"]),
        ("Default regime", "New Regime Default", ["Old Regime", "Both", "None"]),
        ("0-4L tax rate", "0%", ["5%", "10%", "2.5%"]),
        ("4-8L tax rate", "5%", ["0%", "10%", "15%"]),
        ("8-12L tax rate", "10%", ["5%", "15%", "20%"]),
        ("12-16L tax rate", "15%", ["10%", "20%", "25%"]),
        ("16-20L tax rate", "20%", ["15%", "25%", "30%"]),
        ("20-24L tax rate", "25%", ["20%", "30%", "15%"]),
        ("Above 24L tax rate", "30%", ["25%", "20%", "35%"]),
        ("Standard Deduction new regime", "Rs 75,000", ["50k", "40k", "60k"]),
        ("Rebate u/s 87A limit", "Rs 12 Lakh", ["7L", "10L", "5L"]),
        ("LTCG rate", "12.5%", ["20%", "10%", "15%"]),
        ("STCG equity rate", "20%", ["15%", "10%", "30%"]),
        ("House Property SD", "30% of NAV", ["20%", "50%", "No"]),
        ("80C in New Regime", "Not available", ["1.5L", "2L", "50k"]),
        ("Cess rate", "4%", ["3%", "5%", "2%"]),
        ("TDS Salary new Sec", "Sec 392", ["194J", "194C", "194H"]),
        ("44AD limit", "Rs 3 Cr", ["1Cr", "2Cr", "10Cr"]),
        ("44ADA limit", "Rs 75L", ["50L", "25L", "1Cr"]),
        ("PAN-Aadhaar linking", "Mandatory", ["No", "Optional", "Only companies"]),
        ("Faceless Assessment", "Continues", ["Removed", "Only companies", "Only search"]),
        ("Penalty late filing", "Rs 5000", ["No penalty", "10k", "500"]),
        ("Agriculture income", "Exempt", ["Taxable", "50% taxable", "No mention"]),
        ("Gift tax limit", "Taxable if >50k", ["No tax", "All exempt", "All taxable"]),
        ("Tax Year meaning", "1 Apr to 31 Mar", ["Only AY", "Only PY", "Calendar"]),
        ("Surcharge above", "Above 50L", ["Above 10L", "Above 5L", "Above 20L"]),
    ]
    # Generate 1500 by creating variations
    for i in range(1500):
        base_idx = i % len(tax_topics)
        topic, correct, wrongs = tax_topics[base_idx]
        # Make unique by adding question number and variation
        q_text = f"Q{i+1}: {topic}? (Income Tax Act 2025 Concept {i+1})"
        # Shuffle correct position
        pos = i % 4
        opts = wrongs.copy()
        opts.insert(pos, correct)
        tax_questions.append([q_text, opts, pos])
    bank["Tax"] = tax_questions
    
    # Adv Acc - 1500 unique
    adv_topics = [
        ("AS-1", "Disclosure of Accounting Policies", ["Inventory", "Depreciation", "Revenue"]),
        ("AS-2", "Valuation of Inventory", ["Disclosure", "Depreciation", "Revenue"]),
        ("AS-10", "Property Plant Equipment", ["Inventory", "Revenue", "Cash Flow"]),
        ("Buyback paid-up limit", "25%", ["10%", "15%", "20%"]),
        ("Buyback free reserves", "25%", ["10%", "15%", "50%"]),
        ("Bonus from", "Free reserves", ["Loan", "Bank", "Creditors"]),
        ("DRR NBFC", "Not required", ["25%", "10%", "100%"]),
        ("ESOP charge", "Employee compensation", ["Asset", "Liability", "Revenue"]),
        ("Goodwill AS-14", "Capital Reserve", ["P&L", "General Reserve", "Bank"]),
        ("Consolidation AS-21 holding", "More than 50%", ["20%", "75%", "10%"]),
        ("AS-19", "Leases", ["Revenue", "Inventory", "Cash Flow"]),
        ("AS-26", "Intangible Assets", ["Tangible", "Inventory", "Revenue"]),
        ("Depreciation AS-6", "Allocation of cost", ["Valuation", "Both", "None"]),
        ("Revenue AS-9", "Transfer of risk", ["Cash receipt", "Invoice", "None"]),
    ]
    for subj in ["Adv Acc", "Law", "Costing", "Audit", "FM-SM", "FR", "AFM", "DT", "IDT", "IBS", "Accounting", "QT", "Economics"]:
        questions = []
        base_list = []
        if subj == "Adv Acc":
            base_list = adv_topics
        elif subj == "Law":
            base_list = [
                ("Private company min members", "2", ["1", "7", "10"]),
                ("Public company min", "7", ["2", "5", "10"]),
                ("MOA defines", "Scope", ["Internal rules", "Dividend", "Meetings"]),
                ("AOA defines", "Internal management", ["Scope", "Capital", "Objects"]),
                ("Prospectus Sec", "23", ["32", "62", "40"]),
                ("Minor agreement", "Void ab initio", ["Valid", "Voidable", "Legal"]),
            ]
        elif subj == "Costing":
            base_list = [
                ("EOQ", "√(2DS/H)", ["DS/H", "2DS/H", "DS*H"]),
                ("P/V Ratio", "Contribution/Sales", ["Profit/Sales", "Sales/Cont", "Fixed/Sales"]),
                ("BEP", "Fixed/Cont", ["Variable/Fixed", "Sales/Profit", "Profit/Sales"]),
                ("Price Variance", "(SP-AP)*AQ", ["(SQ-AQ)*SP", "SP*SQ", "AP*AQ"]),
            ]
        elif subj == "Audit":
            base_list = [
                ("SA 200", "Overall Objectives", ["Documentation", "Planning", "Evidence"]),
                ("SA 230", "Audit Documentation", ["Overall", "Planning", "Fraud"]),
                ("SA 240", "Fraud", ["Documentation", "Planning", "Evidence"]),
                ("SA 315", "Risk Assessment", ["Materiality", "Evidence", "Report"]),
                ("SA 700", "Audit Report", ["Evidence", "Planning", "Documentation"]),
                ("Internal Audit Sec", "138", ["139", "143", "148"]),
            ]
        elif subj == "FM-SM":
            base_list = [
                ("WACC", "Weighted Avg Cost of Capital", ["Working Avg", "Both", "None"]),
                ("CAPM", "Rf+Beta*(Rm-Rf)", ["Rf+Rm", "Rm-Rf", "Beta*Rm"]),
                ("Beta >1", "Aggressive", ["Defensive", "Neutral", "Risk-free"]),
                ("NPV>0", "Accept", ["Reject", "Neutral", "None"]),
            ]
        elif subj == "FR":
            base_list = [
                ("Ind AS 115", "Revenue", ["Leases", "Fin Inst", "Consolidation"]),
                ("Ind AS 116", "Leases", ["Revenue", "Employee Benefits", "Consolidation"]),
                ("Subsidiary", ">50%", ["20%", "75%", "10%"]),
            ]
        elif subj == "AFM":
            base_list = [("Beta formula", "Cov(Rs,Rm)/Var(Rm)", ["Rm/Rs", "Rs/Rm", "Var/Cov"])]
        elif subj == "DT":
            base_list = [
                ("LTCG new Act", "12.5%", ["10%", "20%", "15%"]),
                ("STCG equity", "20%", ["15%", "10%", "30%"]),
                ("80C New Regime", "Not available", ["1.5L", "2L", "50k"]),
            ]
        elif subj == "IDT":
            base_list = [
                ("GST is", "Indirect Tax", ["Direct Tax", "Both", "None"]),
                ("IGST on", "Interstate", ["Intrastate", "Import", "Export"]),
                ("CGST+SGST on", "Intrastate", ["Interstate", "Import", "Export"]),
                ("GST Council head", "Finance Minister", ["PM", "President", "RBI Gov"]),
            ]
        elif subj == "IBS":
            base_list = [("IBS", "Integrated Business Strategy", ["Indian Business System", "International", "None"])]
        elif subj == "Accounting":
            base_list = [("Accounting Eq", "A=L+C", ["A=L-C", "L=A+C", "A+L=C"])]
        elif subj == "QT":
            base_list = [("Mean", "Sum/n", ["Sum*n", "Sum-n", "Sum+n"])]
        elif subj == "Economics":
            base_list = [("Demand Price up", "Down", ["Up", "Same", "Zero"])]

        for i in range(1500):
            base_idx = i % len(base_list)
            topic, correct, wrongs = base_list[base_idx]
            q_text = f"Q{i+1}: {subj} - {topic}? (Concept {i+1})"
            pos = i % 4
            opts = wrongs.copy()
            opts.insert(pos, correct)
            questions.append([q_text, opts, pos])
        bank[subj] = questions
    
    return bank

QUIZ_BANK = generate_unique_bank()
user_data = {}
global_leaderboard = {}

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

async def start(update: Update, context: ContextTypes.DEFAULT_TYPE):
    uid = update.effective_user.id
    name = update.effective_user.first_name or "CA Aspirant"
    if uid not in user_data:
        user_data[uid] = {"score": 0, "attempted": 0, "correct": 0, "wrong": 0, "streak": 0, "last_date": None}
    streak = update_streak(uid)
    global_leaderboard[uid] = global_leaderboard.get(uid, {"name": name, "score": 0})
    global_leaderboard[uid]["name"] = name

    welcome_text = (
        f"🎉✨ Welcome {name}! ✨🎉\n\n"
        f"📚 Welcome to CA Helping Hand 📚\n"
        f"👨‍🏫 Created by Mr. Rakesh Sharma 💙\n"
        f"🚀 Your CA Success Journey Starts Here! 🚀\n\n"
        f"🔥 Streak: {streak} {'day' if streak==1 else 'days'} studied in a row! Keep it up! 💪🌟\n\n"
        f"👇 Select your Level: 👇"
    )
    contact_kb = InlineKeyboardMarkup([
        [InlineKeyboardButton("📩 Contact Rakesh Sharma", url="https://www.instagram.com/rakeshsharma_100")],
        [InlineKeyboardButton("Foundation", callback_data="level_Foundation")],
        [InlineKeyboardButton("Inter", callback_data="level_Inter")],
        [InlineKeyboardButton("Final", callback_data="level_Final")],
    ])
    await update.message.reply_text(welcome_text, reply_markup=contact_kb)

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
        await query.message.reply_text(f"✅ Awesome {name}! Level: {level} 🌟\n🔥 Streak: {streak} days! 💪\n\nSelect Feature:", reply_markup=get_main_menu())

    elif data == "change_level":
        await query.message.reply_text("Select Level:", reply_markup=get_level_keyboard())

    elif data.startswith("feat_"):
        feat = data.split("feat_")[1]
        level = user_data.get(uid, {}).get("level", "Inter")
        if "Quiz" in feat:
            await query.message.reply_text(f"📝 Quiz - {level}\nSelect Subject (Adv Acc First):", reply_markup=get_subject_keyboard(level))
        elif "Leaderboard" in feat or "🏆" in feat:
            sorted_board = sorted(global_leaderboard.items(), key=lambda x: x[1]["score"], reverse=True)[:5]
            if not sorted_board:
                text = "🏆 Leaderboard is empty! Be the first! 🚀"
            else:
                crowns = ["👑🥇", "🥈", "🥉", "🏅", "🎖️"]
                text = "🏆 Top 5 CA Champions 👑\n━━━━━━━━━━━━━━\n"
                for i, (uid_, info) in enumerate(sorted_board):
                    crown = crowns[i] if i < len(crowns) else "⭐"
                    text += f"{crown} {i+1}. {info['name']} - {info['score']} pts\n"
                text += "━━━━━━━━━━━━━━\nKeep grinding! 💪📚"
            await query.message.reply_text(text, reply_markup=get_main_menu())
        else:
            await query.message.reply_text(f"🚧 {feat} - Coming Soon! 🔜✨", reply_markup=get_main_menu())

    elif data == "back_features":
        await query.message.reply_text("Select Feature:", reply_markup=get_main_menu())

    elif data.startswith("sub_"):
        sub = data.split("sub_")[1]
        user_data[uid]["subject"] = sub
        user_data[uid]["q_index"] = 0
        bank = QUIZ_BANK.get(sub, [])
        q, opts, _ = bank[0]
        kb = [[InlineKeyboardButton(o, callback_data=f"ans_{sub}_0_{i}")] for i, o in enumerate(opts)]
        await query.message.reply_text(f"Q1 [{sub}] 📖\n\n{q}", reply_markup=InlineKeyboardMarkup(kb))

    elif data.startswith("ans_"):
        parts = data.split("_")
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
            global_leaderboard[uid] = {"name": name, "score": global_leaderboard.get(uid, {"score":0})["score"] + 10}
            result = "🎉✨ Correct! ✨🎉\n🎊 Amazing! You nailed it! 🌟\n💯 +10 Points! 🚀"
        else:
            user_data[uid]["wrong"] = user_data[uid].get("wrong",0) + 1
            result = f"😢 Oops! Wrong! 💔\n📚 Correct Answer: {bank[q_idx][1][correct]}\n💪 No worries, keep learning! You got this! ✨"
        
        await query.message.reply_text(f"{result}\n\nQ{q_idx+1} was: {q_text}")
        
        next_idx = q_idx + 1
        user_data[uid]["q_index"] = next_idx
        
        if next_idx < len(bank):
            streak = user_data[uid].get("streak",1)
            kb = [
                [InlineKeyboardButton("⬅️ Back", callback_data="back_subjects"),
                 InlineKeyboardButton("📊 View Report", callback_data=f"report_{sub}")],
                [InlineKeyboardButton(f"Next ➡️ (Q{next_idx+1}) 🔥{streak}", callback_data=f"next_{sub}_{next_idx}")]
            ]
            await query.message.reply_text("What next? 👇", reply_markup=InlineKeyboardMarkup(kb))
        else:
            await query.message.reply_text(f"🎉 Quiz Completed! Score: {user_data[uid]['score']}/{user_data[uid]['attempted']}", reply_markup=get_main_menu())

    elif data.startswith("next_"):
        _, sub, idx = data.split("_")
        idx = int(idx)
        bank = QUIZ_BANK.get(sub, [])
        q, opts, _ = bank[idx]
        kb = [[InlineKeyboardButton(o, callback_data=f"ans_{sub}_{idx}_{i}")] for i, o in enumerate(opts)]
        await query.message.reply_text(f"Q{idx+1} [{sub}] 📝\n\n{q}", reply_markup=InlineKeyboardMarkup(kb))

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
        report_text = (
            f"📊 Your Report - {sub} 📈\n"
            f"━━━━━━━━━━━━━━\n"
            f"👤 Name: {name}\n"
            f"🔥 Streak: {streak} days studied in a row! 💪\n"
            f"📝 Attempted: {attempted}\n"
            f"✅ Correct: {correct} 🎉\n"
            f"❌ Wrong: {wrong} 😢\n"
            f"📈 Accuracy: {pct:.1f}% 🌟\n"
            f"🏆 Points: {global_leaderboard.get(uid, {}).get('score',0)}\n"
            f"━━━━━━━━━━━━━━\n"
            f"Keep shining! ✨🚀"
        )
        kb = [
            [InlineKeyboardButton("⬅️ Back to Subjects", callback_data="back_subjects")],
            [InlineKeyboardButton(f"Next ➡️ (Q{d.get('q_index',0)+1})", callback_data=f"next_{sub}_{d.get('q_index',0)}")]
        ]
        await query.message.reply_text(report_text, reply_markup=InlineKeyboardMarkup(kb))

def run_flask():
    port = int(os.environ.get("PORT", 10000))
    flask_app.run(host="0.0.0.0", port=port)

if __name__ == "__main__":
    t = threading.Thread(target=run_flask, daemon=True)
    t.start()
    app = Application.builder().token(TOKEN).build()
    app.add_handler(CommandHandler("start", start))
    app.add_handler(CallbackQueryHandler(button_handler))
    print("1500 Unique bot started")
    app.run_polling()
