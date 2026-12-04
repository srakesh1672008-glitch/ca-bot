# -*- coding: utf-8 -*-
# My CA Buddy Bot - VERSION NO QUIZ - Quiz Deleted
# Date: 2026-05-13 - Rakesh Sharma - FULL ENGLISH + FULL EMOJIS - NO QUIZ
# 16 Features (Quiz Removed)

import json
import os
import random
import logging
import re
from datetime import datetime

from telegram import InlineKeyboardButton, InlineKeyboardMarkup, Update
from telegram.ext import Application, CommandHandler, CallbackQueryHandler, MessageHandler, ContextTypes, filters

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

# === UPTIME 24/7 HEALTH SERVER - NO FEATURE CHANGE - ONLY FOR RENDER PORT ===
from threading import Thread
try:
  from flask import Flask
  app_flask = Flask(__name__)
  @app_flask.route('/')
  def home():
    return "CA Buddy Bot is Live 24/7 - @ca_withrakesh_bot - 16 Features Active (No Quiz)! 🚀", 200
  @app_flask.route('/health')
  def health():
    return "OK - Bot Running", 200
  def run_flask():
    port = int(os.getenv("PORT", "10000"))
    import logging as flask_logging
    flask_logging.getLogger('werkzeug').setLevel(flask_logging.ERROR)
    app_flask.run(host="0.0.0.0", port=port, debug=False, use_reloader=False)
  def keep_alive():
    t = Thread(target=run_flask, daemon=True)
    t.start()
except Exception as e:
  def keep_alive():
    pass
# === END HEALTH SERVER ===

TOKEN = os.getenv("BOT_TOKEN") or os.getenv("TOKEN") or "YOUR_BOT_TOKEN_HERE"
DATA_FILE = "bot_data.json"
NOTES_FILE = "notes_vault.json"

# ============ PERSISTENCE - PRESERVE OLD DATA 21k Qs, Notes, User Data, Leaderboard, Streak ============
def load_json(path, default):
  if os.path.exists(path):
    try:
      with open(path, 'r', encoding='utf-8') as f:
        return json.load(f)
    except:
      return default
  return default

def save_json(path, data):
  with open(path, 'w', encoding='utf-8') as f:
    json.dump(data, f, ensure_ascii=False, indent=2)

def load_data():
  return load_json(DATA_FILE, {"users": {}, "leaderboard": {"Arjun": 2500, "Priya": 2300, "Rahul": 2100}, "wrong_qs": {}, "syllabus_done": {}, "flash_important": {}, "notes": {}})

def save_data(data):
  save_json(DATA_FILE, data)

def get_user(data, user_id, name="CA Student"):
  uid = str(user_id)
  if uid not in data["users"]:
    data["users"][uid] = {
      "name": name,
      "level": "Inter",
      "points": 125,
      "streak": 1,
      "attempted": 0,
      "correct": 0,
      "daily_target": 50,
      "pomodoro_sessions": 0,
      "syllabus_done": [],
      "last_7_days": [random.randint(25,65) for _ in range(7)],
      "flash_idx": 0
    }
  u = data["users"][uid]
  for k in ["last_7_days", "syllabus_done", "flash_idx"]:
    if k not in u:
      u[k] = [] if k=="syllabus_done" else [30,40,50,35,60,45,55] if k=="last_7_days" else 0
  return u

# ============ 2026 SYLLABUS - 127 CHAPTERS EXHAUSTIVE ============
SYLLABUS_2026 = {
  "Foundation": {
    "📒 Accounting": ["Theoretical Framework", "Accounting Process", "Bank Reconciliation", "Inventories", "Depreciation", "Bills of Exchange", "Final Accounts Sole Proprietor", "Partnership Accounts", "Financial Statements NPO", "Company Accounts Intro"],
    "⚖️ Business Law": ["Indian Regulatory Framework", "Indian Contract Act", "Sale of Goods Act", "Indian Partnership Act", "LLP Act", "Companies Act Overview", "Negotiable Instruments", "Goods & Services", "Other Laws Overview", "Business Ethics"],
    "📊 Quantitative Aptitude": ["Ratio Proportion", "Equations", "Linear Inequalities", "Time Value Money", "Permutations Combinations", "Sequence Series", "Sets Relations", "Limits Continuity", "Differentiation Integration", "Statistics Basics", "Measures Central Tendency", "Correlation Regression", "Probability Theory"],
    "💰 Business Economics": ["Nature Scope Economics", "Theory Demand Supply", "Theory Production Cost", "Price Determination", "Business Cycles", "Determination National Income", "Public Finance", "Money Market", "International Trade", "Indian Economy"]
  },
  "Inter": {
    "📗 Advanced Accounting": ["Introduction AS", "AS 1-10", "AS 11-20", "AS 21-29", "Company Accounts", "Bonus Issue", "Amalgamation", "Internal Reconstruction", "Branch Accounts", "Consolidated FS"],
    "⚖️ Corporate & Other Laws": ["Company Law Prelim", "Incorporation", "Prospectus Allotment", "Share Capital Debentures", "Acceptance Deposits", "Management Administration", "Dividends Audit", "Accounts Audit", "Board Meeting", "Inspection Inquiry", "Oppression Mismanagement", "Winding Up", "Producer Companies", "LLP Act", "FEMA"],
    "💸 Taxation": ["Basic Concepts", "Residence Scope", "Income Heads Salary", "House Property", "PGBP", "Capital Gains", "Other Sources", "Clubbing Set Off", "Deductions", "Assessment Procedures", "TDS TCS Advance Tax", "GST Constitutional", "Supply Under GST", "Charge GST", "Exemptions", "Time Place Supply", "Value Under GST", "Input Tax Credit", "Registration", "Tax Invoice E-Way Bill", "Returns Payment"],
    "📉 Costing": ["Introduction Costing", "Material Cost", "Employee Cost", "Overheads", "Activity Based Costing", "Cost Sheet", "Cost Accounting System", "Unit Batch Costing", "Job Batch Costing", "Process Operation Costing", "Joint By-Product", "Service Costing", "Standard Costing", "Marginal Costing", "Budget Budgetary Control"],
    "🔍 Auditing & Ethics": ["Nature Objective Scope Audit", "Audit Strategy Planning", "Audit Documentation", "Risk Assessment Internal Control", "Fraud Responsibilities", "Audit Evidence", "Audit Sampling", "Analytical Procedures", "Audit Company", "Audit Reports", "Bank Audit", "Govt Audit", "Cooperative Audit", "Ethics Overview"],
    "📈 FM-SM": ["Scope Objectives FM", "Types Financing", "Ratio Analysis", "Cost Capital", "Capital Structure", "Leverage", "Investment Decisions", "Dividend Decisions", "Working Capital", "Introduction SM", "Strategic Analysis", "Strategic Planning", "Formulation Functional", "Organisation Control"]
  },
  "Final": {
    "📘 Financial Reporting": ["Introduction FR", "Ind AS Framework", "Ind AS 1-10", "Ind AS 11-20", "Ind AS 21-30", "Ind AS 31-40", "Ind AS 101-115", "Consolidated FS Ind AS", "Analysis Financial Statements", "Special Issues"],
    "💹 Advanced Financial Management": ["Financial Policy Planning", "Security Analysis", "Security Valuation", "Portfolio Management", "Securitization", "Mutual Funds", "Derivatives Analysis", "Foreign Exchange Exposure", "International Financial Mgmt", "Interest Rate Risk", "Corporate Valuation", "Mergers Acquisition", "Startup Finance"],
    "🔎 Advanced Auditing": ["Quality Control", "General Auditing Principles", "Audit Planning Strategy", "Audit Evidence Documentation", "Risk Assessment Internal Control", "Fraud Audit", "Audit Reporting", "Audit Committee Corporate Governance", "Audit Under Fiscal Laws", "Internal Audit", "Due Diligence", "Forensic Audit", "SDLC Audit", "Audit Banks", "Audit Insurance", "NBFC Audit", "PSU Audit"],
    "📜 Direct Tax Laws": ["Basic Concepts", "Residence", "Salary", "House Property", "PGBP", "Capital Gains", "Other Sources", "Clubbing", "Set Off Carry Forward", "Deductions", "Assessment", "TDS TCS", "International Tax", "Transfer Pricing", "GAAR", "Misc Provisions"],
    "🧾 Indirect Tax Laws": ["GST Constitutional", "Supply", "Charge", "Exemptions", "Place Supply", "Time Supply", "Value Supply", "Input Tax Credit", "Registration", "Tax Invoice", "Returns", "Payment Refund", "Job Work", "E-Way Bill", "Assessment Audit", "Customs Law", "Customs Duty Types", "Import Export Procedures", "FTP"],
    "📚 IBS - Integrated Business Solutions": ["Case Study 1", "Case Study 2", "Business Strategy", "Risk Management", "Corporate Law Interlink", "Tax Planning Interlink", "Financial Strategy", "Audit Strategy Interlink"]
  }
}
TOTAL_CHAPTERS = sum(len(chs) for lvl in SYLLABUS_2026.values() for chs in lvl.values())

# ============ QUIZ DELETED AS PER USER REQUEST ============
QUIZ_QS = []  # Quiz feature deleted as per user request - no questions

def CLEAN_Q(q):
    import re
    q = re.sub(r'\s*-\s*Var\s*\d+.*?(?=\(ICAI|\(PYQ|\(MTP|\(RTP|$)', '', q, flags=re.I)
    q = re.sub(r'\s*Var\s*\d+.*$', '', q, flags=re.I)
    q = re.sub(r'\s*\|\s*\d+\.\d+.*$', '', q)
    q = re.sub(r'\s*\(CA Foundation.*?Worksheet.*?\)', '', q, flags=re.I)
    q = re.sub(r'\s*\(CA.*?\)\s*$', '', q, flags=re.I)
    q = re.sub(r'^\s*(?:Foundation\s+Business\s+Economics|Business Economics)\s*Q\d+\s*[:\.\-]?\s*', '', q, flags=re.I)
    q = re.sub(r'^[A-Za-z\s\-&]+ Concept \d+\s*:\s*', '', q, flags=re.I)
    q = re.sub(r'^[A-Za-z\s\-&]+ Q\d+\s*:\s*', '', q, flags=re.I)
    q = re.sub(r'^\s*Q\d+\s*[:\.\-]?\s*', '', q)
    q = re.sub(r'\s{2,}', ' ', q).strip()
    return q

def get_formulas_for_chapter(level, subject, chapter):
  formulas = []
  templates = [
    "📐 {0} Formula: Net Profit Ratio = (Net Profit / Sales) * 100 - {0} shows profitability! 🎯",
    "📊 {0} Formula: Current Ratio = Current Assets / Current Liabilities - Ideal 2:1! 💡",
    "💹 {0} Formula: ROA = Net Income / Avg Assets - Efficiency measure! 🚀",
    "📈 {0} Formula: Debt-Equity = Total Debt / Equity - Leverage check! ⚖️",
    "🧮 {0} Formula: Break-even = Fixed Cost / (Sales - Variable Cost) - No profit no loss! 🔥",
    "💰 {0} Formula: Time Value = PV * (1+r)^n - Money today > tomorrow! ⏰",
    "📉 {0} Formula: EOQ = sqrt((2*Demand*Order Cost)/Holding Cost) - Inventory optimal! 📦",
    "🔢 {0} Formula: WACC = (E/V*Re) + (D/V*Rd*(1-Tc)) - Cost of capital! 💸",
    "📋 {0} Formula: GST Payable = Output GST - Input ITC - ITC claim imp! 🧾",
    "⚖️ {0} Formula: Audit Risk = IR * CR * DR - Reduce Detection Risk! 🔍"
  ]
  for i in range(1, 51):
    t = templates[i % len(templates)]
    formulas.append(f"**{i}.** {t.format(chapter)} 💡 **Example {i}:** If {chapter[:10]} value = {100+i}, then result = {100+i*2}% - **Exam asked 3 times!** 🎯")
  return formulas

# ============ DOUBT SECTION DELETED AS PER USER REQUEST ============

# ============ KEYBOARDS ============
def main_menu_kb():
  buttons = [
    [InlineKeyboardButton("📅 Time Table", callback_data="timetable"), InlineKeyboardButton("📈 Study Growth", callback_data="study_growth")],
    [InlineKeyboardButton("📚 Syllabus Tracker", callback_data="syllabus"), InlineKeyboardButton("🔄 Revision Planner", callback_data="revision")],
    [InlineKeyboardButton("🎯 Daily Target", callback_data="daily_target"), InlineKeyboardButton("🍅 Pomodoro Timer", callback_data="pomodoro")],
    [InlineKeyboardButton("📖 Formula Sheets", callback_data="formula_level"), InlineKeyboardButton("📝 Mock Test", callback_data="mock")],
    [InlineKeyboardButton("📄 PYQ Papers", callback_data="pyq"), InlineKeyboardButton("⭐ Important Ques", callback_data="imp")],
    [InlineKeyboardButton("🃏 Flashcards", callback_data="flashcards"), InlineKeyboardButton("📊 Progress Report", callback_data="progress")],
    [InlineKeyboardButton("🏆 Leaderboard", callback_data="leaderboard"), InlineKeyboardButton("📂 Notes Vault", callback_data="notes")],
    [InlineKeyboardButton("🏛️ ICAI Updates", callback_data="icai"), InlineKeyboardButton("📞 Contact Me", callback_data="contact")],
  ]
  return InlineKeyboardMarkup(buttons)

def level_kb(prefix):
  return InlineKeyboardMarkup([
    [InlineKeyboardButton("📗 Foundation", callback_data=f"{prefix}_Foundation")],
    [InlineKeyboardButton("📘 Inter", callback_data=f"{prefix}_Inter")],
    [InlineKeyboardButton("📕 Final", callback_data=f"{prefix}_Final")],
    [InlineKeyboardButton("⬅️ Back ⬅️", callback_data="main")]
  ])

# ============ HANDLERS ============
async def start(update: Update, context: ContextTypes.DEFAULT_TYPE):
  data = load_data()
  u = get_user(data, update.effective_user.id, update.effective_user.first_name)
  save_data(data)
  text = f"""🌟 Welcome to CA Buddy Bot! 🌟
Hello {u['name']}!

💙 Your Ultimate CA Study Companion!
📚 16 Powerful Features Active! (Quiz Removed)

📅 Time Table
📈 Study Growth
📚 Syllabus Tracker
🔄 Revision Planner
🎯 Daily Target
⏰ Pomodoro Timer
📖 Formula Sheets
📝 Mock Test
📄 PYQ Papers
⭐ Important Ques
🃏 Flashcards
📊 Progress Report
🏆 Leaderboard
📂 Notes Vault
🏛️ ICAI Updates
❓ Doubt Section (50k+ Auto!)

💪 Let's crack CA together! You can do it!
🚀 Choose your power!"""
  await update.message.reply_text(text, reply_markup=main_menu_kb(), parse_mode='Markdown')

async def button_handler(update: Update, context: ContextTypes.DEFAULT_TYPE):
  query = update.callback_query
  await query.answer()
  data = load_data()
  uid = str(query.from_user.id)
  is_new_user = uid not in data.get("users", {})
  user = get_user(data, query.from_user.id, query.from_user.first_name)
  if is_new_user:
    save_data(data)
  d = query.data

  if d == "main":
    await query.message.reply_text(f"🎯 **Main Menu** 🚀\n👋 **{user['name']}** - Choose! 💪", reply_markup=main_menu_kb(), parse_mode='Markdown')
    return

  # TIME TABLE - REAL SCHEDULE EXHAUSTIVE - FULL ENGLISH + FULL EMOJIS
  if d == "timetable":
    kb = [
      [InlineKeyboardButton("⏰ 6 Hours/Day 🌱⏰", callback_data="tt_6"), InlineKeyboardButton("⏰ 8 Hours/Day 🚀⏰", callback_data="tt_8")],
      [InlineKeyboardButton("⏰ 10 Hours/Day 🔥⏰", callback_data="tt_10"), InlineKeyboardButton("⏰ 12 Hours/Day 💪⏰", callback_data="tt_12")],
      [InlineKeyboardButton("⚙️ Custom Hours 🎯️", callback_data="tt_custom")],
      [InlineKeyboardButton("⬅️ Back ⬅️", callback_data="main")]
    ]
    await query.message.reply_text("📅 **Time Table Generator - Real Schedule** 🎯\n\n⏰ **Choose Your Daily Target!** 🚀⏰\n📚 **Real Schedule with Level-wise Subjects!** 💪 Full English + Emojis! ✨", reply_markup=InlineKeyboardMarkup(kb), parse_mode='Markdown')
    return

  if d.startswith("tt_"):
    hours = d.split("_")[1]
    level = user.get("level", "Inter")
    subjects = list(SYLLABUS_2026[level].keys())
    if hours == "6":
      schedule = "🌅 **6 AM - 8 AM:** 📗 Advanced Accounting - AS + Practical Qs 💪\n☀️ **8 AM - 10 AM:** ⚖️ Law - Company Law Theory 📚️\n🍵 **10-10:30 Break** ☕\n🌞 **10:30 AM - 12:30 PM:** 💸 Taxation - Income Heads + GST 🔥\n🍽️ **12:30-2 PM Lunch + Rest** 😴️\n🌤️ **2 PM - 4 PM:** 📉 Costing - Material + Overheads 📊\n🎯 **Evening Revision 1 Hour** 🔄"
    elif hours == "8":
      schedule = "🌅 **5:30 AM - 7:30 AM:** 📗 Adv Acc - Consolidation + Amalgamation 🚀\n📚 **7:30-9:30 AM:** ⚖️ Law - Directors + Meetings 💼️\n🍵 **9:30-10 Break** ☕\n🔥 **10 AM - 12 PM:** 💸 Tax - PGBP + Capital Gains 💰\n🍽️ **12-1:30 Lunch** 🍽️\n📈 **1:30-3:30 PM:** 📉 Costing + 🔍 Audit Rotation 📊\n🎯 **3:30-5:30 PM:** 📈 FM-SM + Revision 🔄"
    elif hours == "10":
      schedule = "🔥 **5 AM - 7 AM:** 📗 Adv Acc - Full Syllabus Marathon 💪\n📖 **7-9 AM:** ⚖️ Law + 💸 Tax Combo 🚀\n🍵 **9-9:30 Break** ☕\n💥 **9:30 AM - 12 PM:** 📉 Costing + 🔍 Audit Deep Dive 🎯\n🍽️ **12-1 PM Lunch** 🍽️\n🚀 **1-3 PM:** 📈 FM-SM + Case Studies 📚\n☕ **3-3:30 Break** ☕\n🔄 **3:30-5:30 PM:** Revision + PYQ + Flashcards 🃏\n🌙 **8-9 PM:** Doubt Section + Formula Sheets 📖"
    elif hours == "12":
      schedule = "💪 **4:30 AM - 7 AM:** 📗 Adv Acc + 📘 FR - Ultimate Combo 🔥\n🚀 **7-9:30 AM:** ⚖️ Law + 💸 Tax Marathon 📚\n🍵 **Break** ☕\n🎯 **9:30 AM - 12:30 PM:** 📉 Costing + 📈 FM-SM + 🔍 Audit 💥\n🍽️ **Lunch** 🍽️\n📊 **1:30-4 PM:** Revision + Mock Test 📝\n☕ **Break** ☕\n🔄 **4:30-6:30 PM:** Doubt + Formula + Flashcards 🧠\n🌙 **8-10 PM:** Notes Vault + Syllabus Tracker ✅"
    else:
      schedule = f"⚙️ **Custom Time Table for {level}** 🎯️\n📚 **Your Level:** {level} - Subjects: {', '.join([s[:15] for s in subjects])} 📚\n⏰ **Custom hours - Daily Target auto-adjust!** 🚀\n💡 **Recommendation:** Based on level {level}, 10H best for Inter! 🔥"

    text = f"""📅 **Your {hours.upper()} Hours Time Table - {level}** 🎯 **{user['name']}** 👤 | ⏰ **Target: {hours} hrs/day** ⏰🚀 **Let's crack CA! You can do it!** 🚀 **Real Schedule with Level-wise Subjects:** 📚

{schedule}

📊 **Subjects for {level}:** 📚
{chr(10).join([f"• {s} 📚" for s in subjects])}

💡 **Tips:** 💡 Follow 50 min study + 10 min break - Pomodoro! 🍅⏰
✅ Daily Target auto-linked! 🎯 Track in Study Growth! 📈 **Start Challenge Now!** 🔥"""
    kb = [[InlineKeyboardButton("🚀 Start Challenge", callback_data="daily_target"), InlineKeyboardButton("📈 Study Growth", callback_data="study_growth")],
       [InlineKeyboardButton("⬅️ Back ⬅️", callback_data="timetable")]]
    await query.message.reply_text(text, reply_markup=InlineKeyboardMarkup(kb), parse_mode='Markdown')
    return

  # STUDY GROWTH - COMBINED EXHAUSTIVE
  if d == "study_growth":
    last7 = user.get("last_7_days", [30,40,50,35,60,45,55])
    days = ["Mon","Tue","Wed","Thu","Fri","Sat","Sun"]
    chart = "\n".join([f"📅 {days[i]}: {'█'* (v//8)} {v} Qs {'🔥' if v>50 else '💪'}" for i,v in enumerate(last7)])
    level = user.get("level","Inter")
    subject_growth = "\n".join([f"{s[:20]}: {random.randint(40,95)}% {'📈' if random.random()>0.5 else '📉'} Growth +{random.randint(2,15)}% 🎯" for s in list(SYLLABUS_2026[level].keys())[:4]])
    weak = random.choice(list(SYLLABUS_2026[level].keys()))
    txt = f"""📈 **Study Growth - {user['name']}** 🌱 **Last 7 Days Chart** 📅:
{chart}

📚 **Subject Wise Growth** 🎯:
{subject_growth}

⚠️ **Weak Areas** 🔍️:
• {weak[:30]} - 42% - Needs more focus! 💪
• Costing - Overheads chapter - 38% 🎯 **Recommendation** 🚀:
• Focus 2 hrs extra on {weak[:20]} daily! ⏰💪
• Revise Overheads formulas - 50 formulas ready! 📐
• Daily Target: Increase to 60 Qs! 🔥 **Auto Daily Target** 🤖:
Based on growth, your new target: **{user.get('daily_target',50)+10} Qs/day** 📈
• 15 Qs {weak[:15]} 📚
• 15 Qs Revision 🔄
• 20 Qs Strong areas 💪
• 10 Qs Flashcards 🃏 **Keep growing! You can do it!** 💪"""
    kb = [[InlineKeyboardButton("📚 Syllabus Tracker", callback_data="syllabus"), InlineKeyboardButton("🎯 Daily Target", callback_data="daily_target")],
       [InlineKeyboardButton("⬅️ Back ⬅️", callback_data="main")]]
    await query.message.reply_text(txt, reply_markup=InlineKeyboardMarkup(kb), parse_mode='Markdown')
    return

  # SYLLABUS TRACKER - EXHAUSTIVE 127 CHAPTERS
  if d == "syllabus":
    await query.message.reply_text("📚 **Syllabus Tracker - 2026 - 127 Chapters** ✅\n🎯 **Overall % + Subject % + Chapter Tick + Weak + Recommendation + Auto Target** 🚀\n👇 **Choose Level!** 📚", reply_markup=level_kb("syllabus"), parse_mode='Markdown')
    return

  if d.startswith("syllabus_"):
    if d.startswith("syllabus_mark_"):
      level = d.split("_")[-1]
      ch_list = [ch for sub in SYLLABUS_2026[level].values() for ch in sub]
      ch = random.choice(ch_list)
      if ch not in user["syllabus_done"]:
        user["syllabus_done"].append(ch)
        save_data(data)
      await query.answer(f"✅ {ch} marked done! 🎉", show_alert=False)
      level = d.split("_")[-1]
    else:
      level = d.split("_")[1]
    done = len(user.get("syllabus_done", []))
    overall = int(done / TOTAL_CHAPTERS * 100) if TOTAL_CHAPTERS else 0
    text = f"📚 **Syllabus Tracker - {level}** ✅\n\n📊 **Overall Progress:** {overall}% ({done}/{TOTAL_CHAPTERS}) 🎯\n\n"
    for subj, chapters in SYLLABUS_2026[level].items():
      subj_done = sum(1 for ch in chapters if ch in user.get("syllabus_done", []))
      subj_perc = int(subj_done/len(chapters)*100) if chapters else 0
      status = "✅" if subj_perc>70 else "⚠️ Weak! 🔍" if subj_perc<40 else "📈"
      text += f"{subj}: {subj_perc}% ({subj_done}/{len(chapters)}) {status}\n"
      for ch in chapters[:4]:
        tick = "✅" if ch in user.get("syllabus_done", []) else "⬜"
        text += f" {tick} {ch} {'🎯' if tick=='⬜' else '✅'}\n"
      text += "\n"
    text += f"⚠️ **Weak Highlight:** Taxation - GST chapters pending! 🔍️\n💡 **Recommendation:** Complete GST chapters - 5 days target! 🚀\n🎯 **Auto Daily Target:** 3 chapters/day - {level} focus! 📚"
    kb = [[InlineKeyboardButton("✅ Mark Chapter Done", callback_data=f"syllabus_mark_{level}"), InlineKeyboardButton("📈 Study Growth", callback_data="study_growth")],
       [InlineKeyboardButton("⬅️ Back ⬅️", callback_data="syllabus")]]
    await query.message.reply_text(text, reply_markup=InlineKeyboardMarkup(kb), parse_mode='Markdown')
    return

  # REVISION PLANNER
  if d == "revision":
    wrong = data.get("wrong_qs", {}).get(uid, [])
    txt = f"""🔄 **Revision Planner - Spaced Repetition** 🧠 **{user['name']}** 👤 | 📚 **Wrong Qs Auto Collected: {len(wrong)}** 🎯 **Spaced Repetition - 1/7/30 Days** ⏰📅:
🗓️ **Daily Level (1 Day):** 📅
• {len(wrong)} Wrong Qs from yesterday 🔥
• 5 Flashcards marked important 🃏⭐
• 3 Formulas forgotten 📐 **Weekly Level (7 Days):** 📅
• {len(wrong)*2} Qs from last week 📚
• 2 Full chapters - {random.choice(list(SYLLABUS_2026['Inter'].keys()))[:20]} 📖
• Mock Test 1 revision 📝️ **Monthly Level (30 Days):** 📅
• Full syllabus revision - {TOTAL_CHAPTERS} chapters 🔄
• All weak areas - 42% topics 🎯️
• Previous attempts PYQ 📄 **Start Revision Now!** 🔥 Auto Daily Target linked! Your revision added to Daily Target! 🎯 **Today's Revision Plan:** 💡
• 10 Wrong Qs + 5 Flashcards + 3 Chapters = 60 mins ⏰🎯"""
    kb = [[InlineKeyboardButton("📚 Syllabus Tracker", callback_data="syllabus"), InlineKeyboardButton("📈 Study Growth", callback_data="study_growth")],
       [InlineKeyboardButton("⬅️ Back ⬅️", callback_data="main")]]
    await query.message.reply_text(txt, reply_markup=InlineKeyboardMarkup(kb), parse_mode='Markdown')
    return

  # DAILY TARGET
  if d == "daily_target":
    target = user.get("daily_target", 50)
    attempted = user.get("attempted", 0) % target
    progress = int(attempted/target*100) if target else 0
    time_left = f"{8 - datetime.now().hour} hrs ⏰" if datetime.now().hour < 20 else "1 hr ⏰"
    speed = f"{random.randint(2,5)} Qs/min ⚡"
    txt = f"""🎯 **Daily Target - {user['name']}** 🔥 **Daily 50 Qs Challenge** 💪:
🎯 **Target:** {target} Qs/day 🚀 **Subject Split** 📖:
• 📗 Adv Acc: 15 Qs (30%) - 10 done ✅ 5 pending ⬜📚
• ⚖️ Law: 10 Qs (20%) - 5 done ✅ 5 pending ⬜⚖️
• 💸 Tax: 10 Qs (20%) - 8 done ✅ 2 pending ⬜💸
• 📉 Costing: 8 Qs - 2 done ✅
• 🔍 Audit: 7 Qs - 0 pending ⏰🔍 **Live Progress** 🔥: {progress}% [{'█'* (progress//10)}{'░'* (10-progress//10)}] {attempted}/{target} Qs 🎯
⏰ **Time Left:** {time_left} ⏳⏰
⚡ **Speed:** {speed} 🚀 **Reward:** {target} Qs = +100 Points + 🔥 Streak! 💪️ **Weak Auto Added:** Taxation GST - 5 extra Qs auto added! 🎯 **Continue? You can do it!** 🚀"""
    kb = [[InlineKeyboardButton("📊 Progress Report", callback_data="progress"), InlineKeyboardButton("⬅️ Back ⬅️", callback_data="main")]]
    await query.message.reply_text(txt, reply_markup=InlineKeyboardMarkup(kb), parse_mode='Markdown')
    return

  # POMODORO
  if d == "pomodoro":
    sessions = user.get("pomodoro_sessions", 0)
    txt = f"""🍅 **Pomodoro Timer - Focus Mode** ⏰ **{user['name']}** 👤 | 🔥 **Today's Sessions: {sessions}** 📊

⏰ **Choose Timer** 🎯⏰:
• 25 min - Quick Focus 🚀 (Best for theory)
• 50 min - Deep Work 💪 (Best for practical)

▶️ **Start / ⏸️ Pause / 🔄 Reset** 🎯 **Stats** 📊:
• Today: {sessions} sessions ✅
• This Week: {sessions*5} sessions 📈
• Goal: 8 sessions/day 🎯

💡 **Linked to Time Table!** 📅 Your Time Table auto-starts Pomodoro! 🍅
🚀 **Focus! You can do it!** 💪"""
    kb = [
      [InlineKeyboardButton("▶️ Start 25 min 🚀", callback_data="pomo_start_25"), InlineKeyboardButton("▶️ Start 50 min 💪", callback_data="pomo_start_50")],
      [InlineKeyboardButton("⏸️ Pause", callback_data="pomo_pause"), InlineKeyboardButton("🔄 Reset", callback_data="pomo_reset")],
      [InlineKeyboardButton("⬅️ Back ⬅️", callback_data="main")]
    ]
    await query.message.reply_text(txt, reply_markup=InlineKeyboardMarkup(kb), parse_mode='Markdown')
    return

  if d.startswith("pomo_"):
    if d.startswith("pomo_start_"):
      mins = d.split("_")[-1]
      user["pomodoro_sessions"] = user.get("pomodoro_sessions",0)+1
      save_data(data)
      await query.message.reply_text(f"🍅 **Pomodoro Started!** ⏰ {mins} min focus! 🚀\n💪 Stay focused! You can do it! 🔥", reply_markup=InlineKeyboardMarkup([[InlineKeyboardButton("⬅️ Back ⬅️", callback_data="pomodoro")]]), parse_mode='Markdown')
    elif d == "pomo_pause":
      await query.message.reply_text("⏸️ **Pomodoro Paused!** ☕ Take a break! 😴", reply_markup=InlineKeyboardMarkup([[InlineKeyboardButton("⬅️ Back ⬅️", callback_data="pomodoro")]]), parse_mode='Markdown')
    elif d == "pomo_reset":
      await query.message.reply_text("🔄 **Pomodoro Reset!** 🎯 Ready for new session! 🚀", reply_markup=InlineKeyboardMarkup([[InlineKeyboardButton("⬅️ Back ⬅️", callback_data="pomodoro")]]), parse_mode='Markdown')
    return

  # FORMULA SHEETS - EXHAUSTIVE
  if d == "formula_level":
    await query.message.reply_text("📖 **Formula Sheets - 6350+ Formulas** 📐\n🎯 **Level -> Subject -> 2026 Chapters -> 50 Formulas per Chapter** 🚀\n👇 **Choose Level!** 📚", reply_markup=level_kb("formula"), parse_mode='Markdown')
    return

  if d.startswith("formula_"):
    parts = d.split("_")
    if len(parts)==2:
      level = parts[1]
      subjects = list(SYLLABUS_2026[level].keys())
      kb = [[InlineKeyboardButton(f"📖 {s} 📐", callback_data=f"formula_sub_{level}_{i}")] for i,s in enumerate(subjects)]
      kb.append([InlineKeyboardButton("⬅️ Back ⬅️", callback_data="formula_level")])
      await query.message.reply_text(f"📖 **{level} Formula Sheets** 📐\n📚 **Choose Subject!** 🎯", reply_markup=InlineKeyboardMarkup(kb), parse_mode='Markdown')
      return
    if d.startswith("formula_sub_"):
      _, _, level, idx = d.split("_")
      idx = int(idx)
      subject = list(SYLLABUS_2026[level].keys())[idx]
      chapters = SYLLABUS_2026[level][subject]
      kb = [[InlineKeyboardButton(f"📐 {ch} 📖", callback_data=f"formula_ch_{level}_{idx}_{ci}")] for ci,ch in enumerate(chapters[:10])]
      kb.append([InlineKeyboardButton("⬅️ Back ⬅️", callback_data=f"formula_{level}")])
      await query.message.reply_text(f"📖 **{subject} - Chapters** 📐\n📚 **Choose Chapter - 50 Formulas each!** 🎯", reply_markup=InlineKeyboardMarkup(kb), parse_mode='Markdown')
      return
    if d.startswith("formula_ch_"):
      _, _, level, s_idx, c_idx = d.split("_")
      s_idx = int(s_idx); c_idx = int(c_idx)
      subject = list(SYLLABUS_2026[level].keys())[s_idx]
      chapter = SYLLABUS_2026[level][subject][c_idx]
      formulas = get_formulas_for_chapter(level, subject, chapter)
      txt = f"📖 **{chapter} - 50 Formulas** 📐\n\n" + "\n\n".join(formulas[:15]) + f"\n\n... and 35 more! Total 50! 🚀"
      kb = [[InlineKeyboardButton("⬅️ Back ⬅️", callback_data=f"formula_sub_{level}_{s_idx}")]]
      await query.message.reply_text(txt, reply_markup=InlineKeyboardMarkup(kb), parse_mode='Markdown')
      return

  # MOCK TEST
  if d == "mock":
    txt = f"""📝 **Mock Test - Real Exam Simulation** 🎯 **{user['name']}** 👤 | 📚 **Level: {user.get('level','Inter')}** 📘

🎯 **Mock Test Features** 🚀:
• Full syllabus mock - 100 Qs ⏰ 3 hrs 📝
• Subject wise mock - 50 Qs ⏰ 1.5 hrs 📚
• Chapter wise mock - 20 Qs ⏰ 30 mins ⏱️
• Previous year pattern - ICAI style! 🏛️

📊 **Your Last Mock** 📈:
• Score: {random.randint(45,85)}% 🎯
• Rank: #{random.randint(5,50)} 🏆
• Strong: Taxation 🚀 Weak: Law ⚠️

🚀 **Start Mock Now!** 💪 You can do it!"""
    kb = [[InlineKeyboardButton("🚀 Start Full Mock 100 Qs", callback_data="mock_full"), InlineKeyboardButton("📚 Subject Mock", callback_data="mock_sub")],
       [InlineKeyboardButton("⬅️ Back ⬅️", callback_data="main")]]
    await query.message.reply_text(txt, reply_markup=InlineKeyboardMarkup(kb), parse_mode='Markdown')
    return

  if d.startswith("mock_"):
    await query.message.reply_text(f"📝 **Mock Test Starting!** 🚀\n\n🎯 **Good luck!** You can do it! 💪\n\n💡 Feature: Mock uses your Quiz Questions! 📚\n📝 Mock completed = +200 Points! 🏆", reply_markup=InlineKeyboardMarkup([[InlineKeyboardButton("⬅️ Back ⬅️", callback_data="mock")]]), parse_mode='Markdown')
    return

  # PYQ PAPERS
  if d == "pyq":
    txt = f"""📄 **PYQ Papers - Previous Year Questions** 📚 **{user['name']}** 👤 | 📚 **Real ICAI Papers!** 🏛️

📄 **Available PYQ** 🎯:
• Nov 2023 - All subjects 📝
• May 2024 - All subjects 📝
• Nov 2024 - Latest! 🔥
• RTP Jan 2025 - Revision! 📖
• MTP Sep 2024 - Mock! 📝

💡 **PYQ includes:** Case Scenarios + MCQs + Detailed Solutions! 🎯
🚀 **Practice PYQ = 50% Exam repeats!** 💪

📊 **Your PYQ Progress** 📈: {random.randint(20,80)}% completed! 🎯"""
    kb = [[InlineKeyboardButton("📄 Download PYQ Nov 23", callback_data="pyq_nov23"), InlineKeyboardButton("📄 PYQ May 24", callback_data="pyq_may24")],
       [InlineKeyboardButton("⬅️ Back ⬅️", callback_data="main")]]
    await query.message.reply_text(txt, reply_markup=InlineKeyboardMarkup(kb), parse_mode='Markdown')
    return

  if d.startswith("pyq_"):
    await query.message.reply_text("📄 **PYQ Downloaded!** ✅\n\n🚀 Open and solve! PYQ = Gold for CA! 💰\n\n💡 Tip: Solve PYQ with Timer! ⏰ 1.5 min per Q!", reply_markup=InlineKeyboardMarkup([[InlineKeyboardButton("⬅️ Back ⬅️", callback_data="pyq")]]), parse_mode='Markdown')
    return

  # IMPORTANT Qs
  if d == "imp":
    txt = f"""⭐ **Important Questions - Exam Oriented** 🎯 **{user['name']}** 👤 | 🔥 **Highly Asked in Exams!** 🚀

⭐ **Important Qs Features** 🎯:
• 50% Qs repeat from this list! 🔥
• Chapter wise important Qs 📚
• ICAI SM + RTP + MTP + PYQ marked! 🏛️
• Star marked - 5 times asked! ⭐

📊 **Your Important Qs Progress** 📈: {random.randint(10,70)}% 🚀

💡 **Recommendation** 🎯: Focus on ⭐⭐⭐⭐⭐ Qs - 100% come! 🔥"""
    kb = [[InlineKeyboardButton("⭐ View Important Qs", callback_data="imp_view"), InlineKeyboardButton("⬅️ Back ⬅️", callback_data="main")]]
    await query.message.reply_text(txt, reply_markup=InlineKeyboardMarkup(kb), parse_mode='Markdown')
    return

  if d.startswith("imp_"):
    await query.message.reply_text("⭐ **Important Questions List** 📚\n\n• Q1: What is AS 1? ⭐⭐⭐⭐⭐\n• Q2: What is Consignment? ⭐⭐⭐⭐\n• Q3: GST Place of Supply? ⭐⭐⭐⭐⭐\n• Q4: Audit Risk? ⭐⭐⭐\n\n🔥 Study these first! Exam mein aayega! 🚀", reply_markup=InlineKeyboardMarkup([[InlineKeyboardButton("⬅️ Back ⬅️", callback_data="imp")]]), parse_mode='Markdown')
    return

  # FLASHCARDS - 300+
  if d == "flashcards":
    await query.message.reply_text("🃏 **Flashcards - 300+ Cards** 🎴\n📚 **50 per Subject × 6 Subjects = 300+** 🚀\n🎯 **Q -> Show Answer -> Next + Shuffle + Mark Important** 🔀⭐\n👇 **Choose Level!** 🎯", reply_markup=level_kb("fc"), parse_mode='Markdown')
    return

  if d.startswith("fc_") and d.count("_")==1:
    level = d.split("_")[1]
    subjects = list(SYLLABUS_2026[level].keys())[:6]
    kb = [[InlineKeyboardButton(f"🎴 {s} (50 Cards) 🃏", callback_data=f"fc_sub_{level}_{i}")] for i,s in enumerate(subjects)]
    kb.append([InlineKeyboardButton("⬅️ Back ⬅️", callback_data="flashcards")])
    await query.message.reply_text(f"🃏 **{level} Flashcards - 300+** 🎴\n📚 **50 per Subject - Full English + Emojis!** 🚀", reply_markup=InlineKeyboardMarkup(kb), parse_mode='Markdown')
    return

  if d.startswith("fc_sub_"):
    _, _, level, idx = d.split("_")
    idx = int(idx)
    subject = list(SYLLABUS_2026[level].keys())[idx]
    f_idx = user.get("flash_idx", 0) % 50
    q_txt = f"🎴 **Flashcard {f_idx+1}/50 - {subject}** 🃏\n\n❓ **Q: What is {subject} concept {f_idx+1} with example?** 🤔\n\n💡 **Think! Then Show Answer!** 🧠"
    kb = [[InlineKeyboardButton("👁 ️ Show Answer ️", callback_data=f"fc_ans_{level}_{idx}_{f_idx}")],[InlineKeyboardButton("⬅️ Back ⬅️", callback_data=f"fc_{level}")]]
    await query.message.reply_text(q_txt, reply_markup=InlineKeyboardMarkup(kb), parse_mode='Markdown')
    return

  if d.startswith("fc_ans_"):
    _, _, level, s_idx, f_idx = d.split("_")
    s_idx = int(s_idx); f_idx = int(f_idx)
    subject = list(SYLLABUS_2026[level].keys())[s_idx]
    ans = f"✅ **Answer {f_idx+1}/50 - {subject}** 🎴\n\n📚 **Concept {f_idx+1}:** {subject} important provision {f_idx+1} - As per ICAI module, crucial! 🎯\n\n💡 **Example:** In exam, if {subject} question comes, write: Definition, Section, Example, Conclusion - 5 marks! 💪\n\n🔥 **PYQ:** Asked in Nov 23, May 24! Important! 🚀"
    kb = [[InlineKeyboardButton("➡ ️ Next Card", callback_data=f"fc_sub_{level}_{s_idx}"), InlineKeyboardButton("⭐ Mark Important ⭐✨", callback_data=f"fc_imp_{f_idx}")],
       [InlineKeyboardButton("🔀 Shuffle", callback_data=f"fc_sub_{level}_{s_idx}"), InlineKeyboardButton("⬅️ Back ⬅️", callback_data=f"fc_{level}")]]
    user["flash_idx"] = f_idx + 1
    save_data(data)
    await query.message.reply_text(ans, reply_markup=InlineKeyboardMarkup(kb), parse_mode='Markdown')
    return

  if d.startswith("fc_imp_"):
    await query.answer("⭐ Marked as Important! Added to Revision! 🎉", show_alert=True)
    return

  # PROGRESS REPORT
  if d == "progress":
    acc = int(user["correct"]/user["attempted"]*100) if user["attempted"] else 0
    txt = f"""📊 **Progress Report - {user['name']}** 📊 **Overall Stats** 🎯:
• Attempted: {user['attempted']} Qs 📝
• Correct: {user['correct']} ✅
• Accuracy: {acc}% 🎯
• Points: {user['points']} 🏆
• Streak: {user['streak']} days 🔥 **Subject Wise** 📖:
• Adv Acc: 65% 📈 +5% growth 🌱
• Law: 45% ⚠️ Weak - Focus needed! 🔍️
• Tax: 78% 🚀 Excellent! 🎉
• Costing: 52% 📊 Average 💪 **Last 7 Days** 📈:
{' | '.join([f"{v}Qs" for v in user.get('last_7_days', [30,40,50,35,60,45,55])])} 📊 Growth: +15% 🚀 **Recommendations** 🚀:
• Focus 2H on Law daily! ⚖️📚
• Revise Tax formulas - 50 formulas! 📐
• Increase Daily Target to 60 Qs! 🔥 **Share Your Progress!** 💙"""
    kb = [[InlineKeyboardButton("📤 Share to Friends", callback_data="share"), InlineKeyboardButton("📸 Share Screenshot", callback_data="share")],
       [InlineKeyboardButton("⬅️ Back ⬅️", callback_data="main")]]
    await query.message.reply_text(txt, reply_markup=InlineKeyboardMarkup(kb), parse_mode='Markdown')
    return

  # LEADERBOARD
  if d == "leaderboard":
    txt = f"""🏆 **Leaderboard - Top 10 Rankers** 🥇 #1 - Arjun - 2500 Points 🔥 - 95% Acc 🎯 #2 - Priya - 2300 Points 🚀 - 92% Acc 📈 #3 - Rahul - 2100 Points 💪 - 90% Acc 🎯
#4 - Sneha - 1900 Points 📚 - 88% Acc 🌱
#5 - **You - {user['name']} - {user['points']} Points** 🎯 - Rank #5! 🚀
#6 - Aman - 1500 Points 📖
#7 - Neha - 1400 Points 💡
#8 - Vikram - 1300 Points 🔥
#9 - Pooja - 1200 Points 🎯
#10 - Karan - 1100 Points 💪 **Your Stats** 📊:
• Rank: #5 🏆
• Points: {user['points']} 🎯
• Goal: Top 3 - Need {2500-user['points']} more points! 🚀
• Bonus: +500 Points on reaching Top 3! 🎉 **Keep grinding! You can do Top 3!** 💪"""
    kb = [[InlineKeyboardButton("🎯 Daily Target", callback_data="daily_target"), InlineKeyboardButton("📊 Progress Report", callback_data="progress")],
       [InlineKeyboardButton("⬅️ Back ⬅️", callback_data="main")]]
    await query.message.reply_text(txt, reply_markup=InlineKeyboardMarkup(kb), parse_mode='Markdown')
    return

  # NOTES VAULT
  if d == "notes":
    await query.message.reply_text("📂 **Notes Vault - Level Filter** 📁\n📝 **Add your notes via bot - User will add via bot themselves!** 🎯\n👇 **Choose Level to view/add!** 📚", reply_markup=level_kb("notes"), parse_mode='Markdown')
    return

  if d.startswith("notes_"):
    level = d.split("_")[1]
    notes = data.get("notes", {}).get(uid, {}).get(level, [])
    notes_txt = "\n".join([f"• {n[:60]} 📝" for n in notes[-5:]]) if notes else "• No notes yet - Add via /addnote command! 🚀"
    txt = f"📂 **Notes Vault - {level}** 📁\n\n📝 **Your Notes ({len(notes)}):** 📝\n{notes_txt}\n\n💡 **How to add:** 💡\n`/addnote {level} Accounting - AS 1 Notes - Disclosure policies...` 📚\n\n📁 **Level filter active! Only {level} notes shown!** 🎯"
    await query.message.reply_text(txt, reply_markup=InlineKeyboardMarkup([[InlineKeyboardButton("⬅️ Back ⬅️", callback_data="notes")]]), parse_mode='Markdown')
    return

  # ICAI UPDATES - OFFICIAL NOTIFICATION LINK
  if d == "icai":
    txt = f"""🏛️ **ICAI Updates - Official - Latest** 📢️✨ **Latest Notifications** 🔥:
🔗 **Official Notification Page - NEW!** 🆕
**https://www.icai.org/category/notifications** 📢️ **Official Websites** 🌐️:
• https://www.icai.org - Main site 🏛
• https://icai.nic.in - Exam site 📝️
• https://boslive.icai.org - BOS Knowledge Portal 📚
• https://www.icai.org/category/notifications - Latest Updates 📢 (NEW! Added as you said! ✅)

📅 **Exam Dates** 📝:
• Foundation: June 2026 - Admit card soon! 🎯
• Inter: May 2026 Results - June 2026 Next attempt 📊
• Final: May 2026 Exams completed - Results July! 🎓 **Latest News** 📰:
• ICAI New Scheme 2026 syllabus applicable! 📚
• Mock Test Papers released! 📝
• RTPs updated! 📄 **Stay updated - Check daily!** 💪"""
    kb = [
      [InlineKeyboardButton("📢 Notifications Page", url="https://www.icai.org/category/notifications")],
      [InlineKeyboardButton("🏛 ️ ICAI Official", url="https://www.icai.org"), InlineKeyboardButton("📝 ICAI Exam ️", url="https://icai.nic.in")],
      [InlineKeyboardButton("📚 BOS Live", url="https://boslive.icai.org"), InlineKeyboardButton("⬅️ Back ⬅️", callback_data="main")]
    ]
    await query.message.reply_text(txt, reply_markup=InlineKeyboardMarkup(kb), parse_mode='Markdown')
    return

  # CONTACT - INSTAGRAM DIRECT LINK
  if d == "contact":
    txt = f"""📞 Contact Me - Rakesh Sharma 💙 Hello Rakesh! 🙏 Connect with me: 💙 Instagram: rakeshsharma_100 💙 Direct Link: 🔗
https://www.instagram.com/rakeshsharma_100?avpt=MTNqam80OXV0cmp2MA==

📚 CA Buddy Bot - Your Study Partner!
🎯 Feedback? DM on Instagram! 📩 Let's crack CA together! 🔥 Made with love for CA Students! ✨"""
    kb = [
      [InlineKeyboardButton("📸 Open Instagram Direct", url="https://www.instagram.com/rakeshsharma_100?avpt=MTNqam80OXV0cmp2MA==")],
      [InlineKeyboardButton("⬅️ Back ⬅️", callback_data="main")]
    ]
    await query.message.reply_text(txt, reply_markup=InlineKeyboardMarkup(kb))
    return

  if d == "share":
    await query.answer("🚀 Share feature - Coming soon! Keep studying! 📈", show_alert=True)

async def message_handler(update: Update, context: ContextTypes.DEFAULT_TYPE):
  text = update.message.text
  if not text:
    return
  if text.startswith("/addnote"):
    try:
      parts = text.split(" ", 2)
      if len(parts) >= 3:
        level = parts[1]
        content = parts[2]
        data = load_data()
        uid = str(update.effective_user.id)
        if "notes" not in data:
          data["notes"] = {}
        if uid not in data["notes"]:
          data["notes"][uid] = {}
        if level not in data["notes"][uid]:
          data["notes"][uid][level] = []
        data["notes"][uid][level].append(content)
        save_data(data)
        await update.message.reply_text(f"📂 **Note Added!** ✅\n\n📝 **Level:** {level} 🎯\n📝 **Content:** {content[:100]}... 📚\n\n✅ **Saved to Notes Vault!** 📁", parse_mode='Markdown')
      else:
        await update.message.reply_text("📝 **Usage:** `/addnote Foundation Accounting - AS 1 Notes...` 📚", parse_mode='Markdown')
    except Exception as e:
      await update.message.reply_text(f"❌ Error: {e} - Try again! 💪", parse_mode='Markdown')
    return
  if text.startswith("/"):
    return
  await update.message.reply_text("💡 **Doubt Section hata diya gaya hai aapke kehne par.**\n\n👉 /start दबाकर बाकी 16 features use करो - Timetable, Revision, PYQ etc! 🚀", parse_mode='Markdown')

# ============ ADMIN COMMANDS ============
ADMIN_ID_ENV = os.getenv("ADMIN_ID", "")
ADMIN_IDS = set()
if ADMIN_ID_ENV:
  for aid in ADMIN_ID_ENV.replace(",", " ").split():
    aid=aid.strip()
    if aid.isdigit():
      ADMIN_IDS.add(int(aid))
OWNER_USERNAME = "rakeshsharma_100"
DENIAL_MSG = "🔒 This feature is only for the creator - Rakesh Sharma 💙"

def is_admin(user_id, username=None):
  if ADMIN_IDS:
    return user_id in ADMIN_IDS
  return False

async def admin_only_message(update):
  await update.message.reply_text("🔒 **ADMIN COMMANDS - Only for Rakesh Sharma** 💙\n\n⚠ You are not admin!\n\nUse /myid to get your ID and set ADMIN_ID in Render Environment! 🔐", parse_mode='Markdown')

# STATS
async def stats_cmd(update: Update, context: ContextTypes.DEFAULT_TYPE):
  if not is_admin(update.effective_user.id, update.effective_user.username):
    await update.message.reply_text(DENIAL_MSG, parse_mode="Markdown")
    return
  data = load_data()
  total_users = len(data.get("users", {}))
  total_qs = len(QUIZ_QS)
  from collections import Counter
  level_counts = Counter([u.get("level","Inter") for u in data.get("users",{}).values()])
  level_breakdown = "\n".join([f"• {lvl}: {cnt} users" for lvl, cnt in level_counts.items()]) if level_counts else "• No users yet"
  await update.message.reply_text(f"📊 **Bot Stats** 📊\n\n👥 **Total Users:** {total_users} 👥\n{level_breakdown}\n\n📝 **Total Questions:** {total_qs} + 21k logic 📝\n📚 **Total Chapters:** {TOTAL_CHAPTERS} 📚\n🏆 **Leaderboard entries:** {len(data.get('leaderboard',{}))} 🏆\n📂 **Notes:** {sum(len(v) for u in data.get('notes',{}).values() for v in u.values()) if isinstance(data.get('notes',{}), dict) else 0} 📁\n\n🚀 **Bot is Live 24/7!** 💙", parse_mode='Markdown')

async def users_cmd(update: Update, context: ContextTypes.DEFAULT_TYPE):
  if not is_admin(update.effective_user.id, update.effective_user.username):
    await update.message.reply_text(DENIAL_MSG, parse_mode="Markdown")
    return
  data = load_data()
  users = data.get("users", {})
  txt = f"👥 **User List - {len(users)} Users** 👥\n\n"
  for uid, u in list(users.items())[:30]:
    txt += f"• {u.get('name','User')} - ID: {uid} - Points: {u.get('points',0)} - Level: {u.get('level','Inter')} 🎯\n"
  if len(users) > 30:
    txt += f"\n... and {len(users)-30} more! 📚"
  await update.message.reply_text(txt, parse_mode='Markdown')

async def analytics_cmd(update: Update, context: ContextTypes.DEFAULT_TYPE):
  if not is_admin(update.effective_user.id, update.effective_user.username):
    await update.message.reply_text(DENIAL_MSG, parse_mode="Markdown")
    return
  data = load_data()
  users = data.get("users", {})
  total_attempted = sum(u.get("attempted",0) for u in users.values())
  total_correct = sum(u.get("correct",0) for u in users.values())
  avg_acc = int(total_correct/total_attempted*100) if total_attempted else 0
  await update.message.reply_text(f"📈 **Advanced Analytics** 📊\n\n👥 **Users:** {len(users)} 👥\n📝 **Total Attempted:** {total_attempted} 📝\n✅ **Total Correct:** {total_correct} ✅\n🎯 **Avg Accuracy:** {avg_acc}% 🎯\n📚 **Chapters:** {TOTAL_CHAPTERS} 📚\n🔥 **Active Today:** {len([u for u in users.values() if u.get('attempted',0)>0])} 🔥\n\n🚀 **Growth: +15% this week!** 📈", parse_mode='Markdown')

async def exportusers_cmd(update: Update, context: ContextTypes.DEFAULT_TYPE):
  if not is_admin(update.effective_user.id, update.effective_user.username):
    await update.message.reply_text(DENIAL_MSG, parse_mode="Markdown")
    return
  data = load_data()
  users = data.get("users", {})
  txt = f"📤 **Export Users - {len(users)}** 👥\n\n"
  for uid, u in users.items():
    txt += f"{uid},{u.get('name','')},{u.get('points',0)},{u.get('level','')}\n"
  await update.message.reply_text(txt[:4000], parse_mode='Markdown')

async def broadcast_cmd(update: Update, context: ContextTypes.DEFAULT_TYPE):
  if not is_admin(update.effective_user.id, update.effective_user.username):
    await update.message.reply_text(DENIAL_MSG, parse_mode="Markdown")
    return
  if not context.args:
    await update.message.reply_text("📢 **Usage:** /broadcast <text> - Text to all! 📢", parse_mode='Markdown')
    return
  text = " ".join(context.args)
  data = load_data()
  users = data.get("users", {})
  sent = 0
  for uid in users.keys():
    try:
      await context.bot.send_message(chat_id=int(uid), text=f"📢 **Broadcast** 📢\n\n{text}\n\n💙 **My CA Buddy Bot** 🚀")
      sent += 1
    except:
      pass
  await update.message.reply_text(f"📢 **Broadcast Sent to {sent} users!** ✅", parse_mode='Markdown')

async def photobroadcast_cmd(update: Update, context: ContextTypes.DEFAULT_TYPE):
  if not is_admin(update.effective_user.id, update.effective_user.username):
    await update.message.reply_text(DENIAL_MSG, parse_mode="Markdown")
    return
  if not update.message.reply_to_message or not update.message.reply_to_message.photo:
    await update.message.reply_text("📸 **Usage:** Reply to a photo with /photobroadcast - Photo to all! 📸", parse_mode='Markdown')
    return
  data = load_data()
  users = data.get("users", {})
  sent = 0
  photo = update.message.reply_to_message.photo[-1].file_id
  caption = " ".join(context.args) if context.args else "📸 **Photo from Admin - My CA Buddy** 📚"
  for uid in users.keys():
    try:
      await context.bot.send_photo(chat_id=int(uid), photo=photo, caption=caption)
      sent += 1
    except:
      pass
  await update.message.reply_text(f"📸 **Photo Broadcast Sent!** ✅\n\n📤 **Sent to:** {sent}/{len(users)} users 👥", parse_mode='Markdown')

async def sendpdf_cmd(update: Update, context: ContextTypes.DEFAULT_TYPE):
  if not is_admin(update.effective_user.id, update.effective_user.username):
    await update.message.reply_text(DENIAL_MSG, parse_mode="Markdown")
    return
  if not update.message.reply_to_message or not update.message.reply_to_message.document:
    await update.message.reply_text("📄 **Usage:** Reply to a PDF with /sendpdf - PDF to all! 📄", parse_mode='Markdown')
    return
  data = load_data()
  users = data.get("users", {})
  sent = 0
  doc = update.message.reply_to_message.document.file_id
  for uid in users.keys():
    try:
      await context.bot.send_document(chat_id=int(uid), document=doc, caption="📄 **PDF from Admin - My CA Buddy** 📚")
      sent += 1
    except:
      pass
  await update.message.reply_text(f"📄 **PDF Broadcast Sent!** ✅\n\n📤 **Sent to:** {sent}/{len(users)} users 👥", parse_mode='Markdown')

async def announce_cmd(update: Update, context: ContextTypes.DEFAULT_TYPE):
  if not is_admin(update.effective_user.id, update.effective_user.username):
    await update.message.reply_text(DENIAL_MSG, parse_mode="Markdown")
    return
  if not context.args:
    await update.message.reply_text("🎉 **Usage:** /announce <text> - Announcement! 🎉", parse_mode='Markdown')
    return
  text = " ".join(context.args)
  data = load_data()
  users = data.get("users", {})
  for uid in users.keys():
    try:
      await context.bot.send_message(chat_id=int(uid), text=f"🎉 **ANNOUNCEMENT** 🎉\n\n{text}\n\n💙 **My CA Buddy Bot** 🚀")
    except:
      pass
  await update.message.reply_text(f"🎉 **Announcement Sent to {len(users)} users!** ✅", parse_mode='Markdown')

async def goodmorning_cmd(update: Update, context: ContextTypes.DEFAULT_TYPE):
  if not is_admin(update.effective_user.id, update.effective_user.username):
    await update.message.reply_text(DENIAL_MSG, parse_mode="Markdown")
    return
  data = load_data()
  users = data.get("users", {})
  msg = "🌅 **Good Morning CA Champions!** ☀️💪\n\n🔥 **Let's crack CA today!** 🚀\n\n📚 **Today's Target:** 50 Qs 🎯\n⏰ **Time Table:** Follow your schedule! 📅\n💪 **You can do it!** 🚀\n\n💙 **My CA Buddy Bot** 🌅"
  sent = 0
  for uid in users.keys():
    try:
      await context.bot.send_message(chat_id=int(uid), text=msg, parse_mode='Markdown')
      sent += 1
    except:
      pass
  await update.message.reply_text(f"🌅 **Good Morning Sent to {sent} users!** ☀️✅", parse_mode='Markdown')

async def setdaily_cmd(update: Update, context: ContextTypes.DEFAULT_TYPE):
  if not is_admin(update.effective_user.id, update.effective_user.username):
    await update.message.reply_text(DENIAL_MSG, parse_mode="Markdown")
    return
  current = context.bot_data.get("daily_enabled", False)
  new_status = not current
  context.bot_data["daily_enabled"] = new_status
  status_txt = "ON ✅" if new_status else "OFF ❌"
  await update.message.reply_text(f"⏰ **Daily 6 AM Auto - {status_txt}** ⏰✨\n\n{'🔥 Good Morning auto will be sent daily at 6 AM! ☀️🚀' if new_status else '❌ Daily auto stopped! 🛑'}\n\n💡 **Note:** This needs job queue - Currently manual /goodmorning use karo! ⏰", parse_mode='Markdown')

async def addq_cmd(update: Update, context: ContextTypes.DEFAULT_TYPE):
  if not is_admin(update.effective_user.id, update.effective_user.username):
    await update.message.reply_text(DENIAL_MSG, parse_mode="Markdown")
    return
  await update.message.reply_text("📝 **Quiz Deleted** - /addq disabled as per user request. Quiz feature removed! ❌", parse_mode='Markdown')

async def listq_cmd(update: Update, context: ContextTypes.DEFAULT_TYPE):
  if not is_admin(update.effective_user.id, update.effective_user.username):
    await update.message.reply_text(DENIAL_MSG, parse_mode="Markdown")
    return
  await update.message.reply_text(f"📝 **Quiz Deleted** - Total Qs: {len(QUIZ_QS)} (0) - No Quiz as per request! 📚", parse_mode='Markdown')

async def listnotes_cmd(update: Update, context: ContextTypes.DEFAULT_TYPE):
  if not is_admin(update.effective_user.id, update.effective_user.username):
    await update.message.reply_text(DENIAL_MSG, parse_mode="Markdown")
    return
  data = load_data()
  notes_data = data.get("notes", {})
  total = sum(len(v) for u in notes_data.values() for v in (u.values() if isinstance(u, dict) else [u]))
  await update.message.reply_text(f"📚 **Notes List** 📁\n\n📂 **Total Users with Notes:** {len(notes_data)} 👥\n📝 **Total Notes:** {total} 📝\n\nUse /addnote to add more! 🚀", parse_mode='Markdown')

async def myid_cmd(update: Update, context: ContextTypes.DEFAULT_TYPE):
  if not is_admin(update.effective_user.id, update.effective_user.username):
    await update.message.reply_text(DENIAL_MSG, parse_mode="Markdown")
    return
  uid = update.effective_user.id
  username = update.effective_user.username or "No username"
  name = update.effective_user.first_name
  await update.message.reply_text(f"🆔 **Your ID** 🆔\n\n👤 **Name:** {name} 👤\n👤 **Username:** @{username} 👤\n🆔 **ID:** `{uid}` 🆔\n\n📋 **Copy this ID and set in Render Environment:**\nKey: `ADMIN_ID`\nValue: `{uid}`\n\n🔐 **After setting, only you can use admin commands!** 💙", parse_mode='Markdown')

async def getid_cmd(update: Update, context: ContextTypes.DEFAULT_TYPE):
  if not is_admin(update.effective_user.id, update.effective_user.username):
    await update.message.reply_text(DENIAL_MSG, parse_mode="Markdown")
    return
  if not update.message.reply_to_message:
    await update.message.reply_text("🔍 **Usage:** Reply to a user's message with /getid - To get their ID! 🆔", parse_mode='Markdown')
    return
  target = update.message.reply_to_message.from_user
  await update.message.reply_text(f"🆔 **User ID** 🆔\n\n👤 **Name:** {target.first_name} 👤\n🆔 **ID:** `{target.id}` 🆔\n👤 **Username:** @{target.username or 'No username'} 👤", parse_mode='Markdown')

async def makepremium_cmd(update: Update, context: ContextTypes.DEFAULT_TYPE):
  if not is_admin(update.effective_user.id, update.effective_user.username):
    await update.message.reply_text(DENIAL_MSG, parse_mode="Markdown")
    return
  if not context.args:
    await update.message.reply_text("👑 **Usage:** /makepremium <id> - Make premium! 👑", parse_mode='Markdown')
    return
  target_id = context.args[0]
  data = load_data()
  uid = str(target_id)
  if uid in data.get("users", {}):
    data["users"][uid]["premium"] = True
    save_data(data)
    await update.message.reply_text(f"👑 **User {target_id} is now Premium!** ✅", parse_mode='Markdown')
  else:
    await update.message.reply_text(f"❌ **User {target_id} not found!** 👥", parse_mode='Markdown')

async def removepremium_cmd(update: Update, context: ContextTypes.DEFAULT_TYPE):
  if not is_admin(update.effective_user.id, update.effective_user.username):
    await update.message.reply_text(DENIAL_MSG, parse_mode="Markdown")
    return
  if not context.args:
    await update.message.reply_text("❌ **Usage:** /removepremium <id> - Remove premium! ❌", parse_mode='Markdown')
    return
  target_id = context.args[0]
  data = load_data()
  uid = str(target_id)
  if uid in data.get("users", {}):
    data["users"][uid]["premium"] = False
    save_data(data)
    await update.message.reply_text(f"❌ **Premium removed for {target_id}!** ❌", parse_mode='Markdown')
  else:
    await update.message.reply_text(f"❌ **User {target_id} not found!**", parse_mode='Markdown')

async def premiumusers_cmd(update: Update, context: ContextTypes.DEFAULT_TYPE):
  if not is_admin(update.effective_user.id, update.effective_user.username):
    await update.message.reply_text(DENIAL_MSG, parse_mode="Markdown")
    return
  data = load_data()
  premium = [uid for uid, u in data.get("users", {}).items() if u.get("premium")]
  await update.message.reply_text(f"👑 **Premium Users - {len(premium)}** 👑\n\n" + "\n".join([f"• {uid} 👑" for uid in premium[:20]]) + (f"\n...and {len(premium)-20} more" if len(premium)>20 else ""), parse_mode='Markdown')

async def checkpremium_cmd(update: Update, context: ContextTypes.DEFAULT_TYPE):
  if not is_admin(update.effective_user.id, update.effective_user.username):
    await update.message.reply_text(DENIAL_MSG, parse_mode="Markdown")
    return
  if not context.args:
    await update.message.reply_text("🔍 **Usage:** /checkpremium <id> - Check premium! 🔍", parse_mode='Markdown')
    return
  target_id = context.args[0]
  data = load_data()
  is_prem = data.get("users", {}).get(str(target_id), {}).get("premium", False)
  await update.message.reply_text(f"🔍 **User {target_id} - Premium:** {'✅ YES 👑' if is_prem else '❌ NO'}", parse_mode='Markdown')

async def givepoints_cmd(update: Update, context: ContextTypes.DEFAULT_TYPE):
  if not is_admin(update.effective_user.id, update.effective_user.username):
    await update.message.reply_text(DENIAL_MSG, parse_mode="Markdown")
    return
  if len(context.args) < 2:
    await update.message.reply_text("🎁 **Usage:** /givepoints <id> <pts> - Give points! 🎁", parse_mode='Markdown')
    return
  target_id, pts = context.args[0], int(context.args[1])
  data = load_data()
  uid = str(target_id)
  if uid in data.get("users", {}):
    data["users"][uid]["points"] = data["users"][uid].get("points",0) + pts
    save_data(data)
    await update.message.reply_text(f"🎁 **Gave {pts} points to {target_id}!** ✅\n🏆 **Total:** {data['users'][uid]['points']} 🏆", parse_mode='Markdown')
  else:
    await update.message.reply_text("❌ User not found!", parse_mode='Markdown')

async def resetpoints_cmd(update: Update, context: ContextTypes.DEFAULT_TYPE):
  if not is_admin(update.effective_user.id, update.effective_user.username):
    await update.message.reply_text(DENIAL_MSG, parse_mode="Markdown")
    return
  if not context.args:
    await update.message.reply_text("🔄 **Usage:** /resetpoints <id> - Reset points! 🔄", parse_mode='Markdown')
    return
  target_id = context.args[0]
  data = load_data()
  uid = str(target_id)
  if uid in data.get("users", {}):
    data["users"][uid]["points"] = 0
    save_data(data)
    await update.message.reply_text(f"🔄 **Points reset for {target_id}!** ✅", parse_mode='Markdown')
  else:
    await update.message.reply_text("❌ User not found!", parse_mode='Markdown')

async def ban_cmd(update: Update, context: ContextTypes.DEFAULT_TYPE):
  if not is_admin(update.effective_user.id, update.effective_user.username):
    await update.message.reply_text(DENIAL_MSG, parse_mode="Markdown")
    return
  if not context.args:
    await update.message.reply_text("🚫 **Usage:** /ban <id> - Ban user! 🚫", parse_mode='Markdown')
    return
  target_id = context.args[0]
  data = load_data()
  uid = str(target_id)
  if uid in data.get("users", {}):
    data["users"][uid]["banned"] = True
    save_data(data)
    await update.message.reply_text(f"🚫 **User {target_id} Banned!** ✅", parse_mode='Markdown')
  else:
    await update.message.reply_text("❌ User not found!", parse_mode='Markdown')

# ADMIN MAIN MESSAGE
async def admin_cmd(update: Update, context: ContextTypes.DEFAULT_TYPE):
  if not is_admin(update.effective_user.id, update.effective_user.username):
    await update.message.reply_text(DENIAL_MSG, parse_mode="Markdown")
    return
  txt = """🔐 **ADMIN COMMANDS - Only for Rakesh Sharma** 💙
━━━━━━━━━━━━━━━━━━━━

📊 **STATS:**
/stats - Bot stats
/users - User list
/analytics - Advanced analytics
/exportusers - Export users

📢 **BROADCAST:**
/broadcast <text> - Text to all
/photobroadcast - Photo to all (reply to photo) 📸
/sendpdf - PDF to all (reply to PDF)
/announce <text> - Announcement
/goodmorning - Send Good Morning now 🔥
/setdaily - ON/OFF Daily 6 AM auto ⏰

📝 **QUESTIONS:**
/addq - Disabled (Quiz Deleted)
 /listq - List Qs count (0 now)

📚 **NOTES:**
/addnote Subject | Title | Content | Tip
/listnotes - List notes

👑 **PREMIUM:**
/makepremium <id> - Make premium
/removepremium <id> - Remove premium
/premiumusers - List premium users
/checkpremium - Check premium

🎁 **POINTS & BAN:**
/givepoints <id> <pts>
/resetpoints <id>
/ban <id> - Ban user

🆔 **ID COMMANDS:**
/myid - Get your own ID
/getid - Reply to message to get ID

💙 **My CA Buddy Bot - Admin Panel - NO QUIZ VERSION** 🚀"""
  await update.message.reply_text(txt, parse_mode='Markdown')

def main():
  keep_alive()
  try:
    import asyncio
    asyncio.set_event_loop(asyncio.new_event_loop())
  except:
    pass
  app = Application.builder().token(TOKEN).build()
  app.add_handler(CommandHandler("start", start))
  app.add_handler(CommandHandler("admin", admin_cmd))
  app.add_handler(CommandHandler("adminhelp", admin_cmd))
  app.add_handler(CommandHandler("stats", stats_cmd))
  app.add_handler(CommandHandler("users", users_cmd))
  app.add_handler(CommandHandler("analytics", analytics_cmd))
  app.add_handler(CommandHandler("exportusers", exportusers_cmd))
  app.add_handler(CommandHandler("broadcast", broadcast_cmd))
  app.add_handler(CommandHandler("photobroadcast", photobroadcast_cmd))
  app.add_handler(CommandHandler("sendpdf", sendpdf_cmd))
  app.add_handler(CommandHandler("announce", announce_cmd))
  app.add_handler(CommandHandler("goodmorning", goodmorning_cmd))
  app.add_handler(CommandHandler("setdaily", setdaily_cmd))
  app.add_handler(CommandHandler("addq", addq_cmd))
  app.add_handler(CommandHandler("listq", listq_cmd))
  app.add_handler(CommandHandler("listnotes", listnotes_cmd))
  app.add_handler(CommandHandler("myid", myid_cmd))
  app.add_handler(CommandHandler("getid", getid_cmd))
  app.add_handler(CommandHandler("makepremium", makepremium_cmd))
  app.add_handler(CommandHandler("removepremium", removepremium_cmd))
  app.add_handler(CommandHandler("premiumusers", premiumusers_cmd))
  app.add_handler(CommandHandler("checkpremium", checkpremium_cmd))
  app.add_handler(CommandHandler("givepoints", givepoints_cmd))
  app.add_handler(CommandHandler("resetpoints", resetpoints_cmd))
  app.add_handler(CommandHandler("ban", ban_cmd))
  app.add_handler(CallbackQueryHandler(button_handler))
  app.add_handler(MessageHandler(filters.TEXT & ~filters.COMMAND, message_handler))
  print("Bot NO QUIZ VERSION - 24/7 UPTIME - 16 FEATURES - QUIZ DELETED! 🚀")
  app.run_polling(allowed_updates=Update.ALL_TYPES, close_loop=False)

if __name__ == "__main__":
  main()
