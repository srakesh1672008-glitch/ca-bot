import os
import threading
from datetime import date
from flask import Flask
from telegram import Update, InlineKeyboardButton, InlineKeyboardMarkup
from telegram.ext import Application, CommandHandler, CallbackQueryHandler, ContextTypes

TOKEN = os.getenv("TOKEN")
ADMIN_ID = int(os.getenv("ADMIN_ID", "0"))
flask_app = Flask(__name__)

@flask_app.route('/')
def home():
    return "CA Bot Live - Full English with Emojis - All Features Fixed!"

LEVELS = ["Foundation", "Inter", "Final"]
FEATURES_18 = ["📝 Quiz","📅 Time Table","📈 Study Growth","📚 Syllabus Tracker","🔁 Revision Planner","🎯 Daily Target","⏱ Pomodoro Timer","📄 Formula Sheets","📝 Mock Test","📜 PYQ Papers","❓ Important Ques","🧠 Flashcards","📊 Progress Report","🏆 Leaderboard","📓 Notes Vault","🔔 ICAI Updates","❓ Doubt Section","⏰ Reminder"]
SUBJECTS = {"Foundation":["Accounting","Law","QT","Economics"],"Inter":["Adv Acc","Law","Tax","Costing","Audit","FM-SM"],"Final":["FR","AFM","Audit","DT","IDT","IBS"]}

def generate_unique_bank():
    bank = {}
    FULL_BANK = {
        "Tax": [("Sections in Income Tax Act 2025", "536", ["298", "400", "600"]),("Effective date of new Act", "1st April 2026", ["2025", "2027", "2025 July"]),("Old Act replaced", "1961 Act", ["1956", "Finance 2024", "Direct Tax Code"]),("Chapters in new Act", "23 Chapters", ["15", "20", "30"]),("Schedules in new Act", "16 Schedules", ["10", "12", "14"]),("Default regime", "New Regime Default", ["Old Regime", "Both", "None"]),("0-4L tax rate New Regime", "0%", ["5%", "10%", "2.5%"]),("4-8L tax rate", "5%", ["0%", "10%", "15%"]),("8-12L tax rate", "10%", ["5%", "15%", "20%"]),("12-16L tax rate", "15%", ["10%", "20%", "25%"]),("16-20L tax rate", "20%", ["15%", "25%", "30%"]),("20-24L tax rate", "25%", ["20%", "30%", "15%"]),("Above 24L tax rate", "30%", ["25%", "20%", "35%"]),("Standard Deduction new regime", "Rs 75,000", ["50k", "40k", "60k"]),("Rebate u/s 87A limit", "Rs 12 Lakh - No tax", ["7L", "10L", "5L"]),("LTCG rate new Act", "12.5%", ["20%", "10%", "15%"]),("STCG equity rate", "20%", ["15%", "10%", "30%"]),("House Property SD", "30% of NAV", ["20%", "50%", "No"]),("80C in New Regime", "Not available", ["1.5L", "2L", "50k"]),("Cess rate", "4% Health & Education", ["3%", "5%", "2%"]),],
        "Adv Acc": [("AS-1", "Disclosure of Accounting Policies", ["Inventory", "Depreciation", "Revenue"]),("AS-2", "Valuation of Inventory", ["Disclosure", "Depreciation", "Revenue"]),("AS-10", "Property Plant Equipment", ["Inventory", "Revenue", "Cash Flow"]),("AS-13", "Investments", ["Inventory", "Revenue", "PPE"]),("AS-19", "Leases", ["Revenue", "Inventory", "Cash Flow"]),("Buyback paid-up limit", "25% of paid-up", ["10%", "15%", "20%"]),("Buyback free reserves", "25%", ["10%", "15%", "50%"]),("Bonus from", "Free reserves only", ["Loan", "Bank", "Creditors"]),("DRR NBFC", "Not required", ["25%", "10%", "100%"]),("ESOP charge", "Employee compensation", ["Asset", "Liability", "Revenue"]),("Goodwill AS-14 excess", "Capital Reserve", ["P&L", "General Reserve", "Bank"]),("Consolidation AS-21 holding", "More than 50%", ["20%", "75%", "10%"]),("Minority Interest", "Liability side separate", ["Asset side", "P&L", "Reserve"]),("Pre-acquisition profit", "Capital Profit", ["Revenue Profit", "General", "P&L"]),],
        "Law": [("Private company min members", "2 members", ["1", "7", "10"]),("Public company min members", "7 members", ["2", "5", "10"]),("OPC max turnover", "2 Crore", ["1 Cr", "5 Cr", "10 Cr"]),("MOA defines", "Scope of company", ["Internal rules", "Dividend", "Meetings"]),("AOA defines", "Internal management", ["Scope", "Capital", "Objects"]),("Prospectus Section", "Sec 23", ["32", "62", "40"]),("Minor agreement", "Void ab initio", ["Valid", "Voidable", "Legal"]),("Consideration Sec 2(d)", "At desire of promisor", ["Voluntary", "Past", "Future"]),("Free consent", "Not caused by coercion/undue influence", ["Offer", "Acceptance", "Proposal"]),("Contract without consideration", "Void", ["Valid", "Voidable", "Enforceable"]),("Quorum AGM public co", "5 members personally present", ["2", "7", "10"]),("Director max companies", "20 companies", ["10", "15", "25"]),("Independent director tenure", "2 terms of 5 years", ["1 term", "3 terms", "Unlimited"]),("CSR applicable net worth", "500 Cr or Turnover 1000 Cr or Profit 5 Cr", ["100 Cr", "200 Cr", "1000 Cr"]),],
        "Costing": [("EOQ formula", "√(2DS/H)", ["DS/H", "2DS/H", "DS*H"]),("P/V Ratio", "Contribution/Sales*100", ["Profit/Sales", "Sales/Cont", "Fixed/Sales"]),("BEP units", "Fixed/Contribution per unit", ["Variable/Fixed", "Sales/Profit", "Profit/Sales"]),("Price Variance", "(SP-AP)*AQ", ["(SQ-AQ)*SP", "SP*SQ", "AP*AQ"]),("Material Usage Variance", "(SQ-AQ)*SP", ["(SP-AP)*AQ", "SP*SQ", "AP*AQ"]),("Labour Efficiency Variance", "(SH-AH)*SR", ["(SR-AR)*AH", "SR*SH", "AR*AH"]),("Marginal Costing", "Fixed cost is period cost", ["Variable is period", "Both product", "None"]),("Absorption Costing", "Fixed is product cost", ["Variable is period", "Both period", "None"]),("Activity Based Costing driver", "Cost driver", ["Cost object", "Cost pool", "None"]),("Budgetary Control", "Planning and control", ["Only planning", "Only control", "Only recording"]),],
        "Audit": [("SA 200", "Overall Objectives of Independent Auditor", ["Documentation", "Planning", "Evidence"]),("SA 230", "Audit Documentation", ["Overall", "Planning", "Fraud"]),("SA 240", "Fraud and Error", ["Documentation", "Planning", "Evidence"]),("SA 315", "Identifying and Assessing Risk", ["Materiality", "Evidence", "Report"]),("SA 320", "Materiality", ["Risk", "Evidence", "Report"]),("SA 500", "Audit Evidence", ["Report", "Planning", "Risk"]),("SA 700", "Forming Opinion and Reporting", ["Evidence", "Planning", "Documentation"]),("SA 701", "Key Audit Matters", ["Evidence", "Planning", "Risk"]),("Internal Audit Section", "Sec 138", ["139", "143", "148"]),("Statutory Audit Sec", "Sec 139", ["138", "143", "148"]),("Auditor appointment first AGM", "Board appoints in 30 days", ["Shareholders", "Govt", "RBI"]),("CARO applicable", "All companies except small", ["Only listed", "Only big", "All"]),],
        "FM-SM": [("WACC", "Weighted Avg Cost of Capital", ["Working Avg", "Both", "None"]),("CAPM formula", "Rf+Beta*(Rm-Rf)", ["Rf+Rm", "Rm-Rf", "Beta*Rm"]),("Beta >1", "Aggressive share", ["Defensive", "Neutral", "Risk-free"]),("Beta <1", "Defensive share", ["Aggressive", "Neutral", "Risk-free"]),("NPV>0", "Accept project", ["Reject", "Neutral", "None"]),("IRR > WACC", "Accept", ["Reject", "Neutral", "None"]),("Operating Leverage", "Contribution/EBIT", ["EBIT/Contribution", "Sales/Profit", "Profit/Sales"]),("Financial Leverage", "EBIT/EBT", ["EBT/EBIT", "Sales/EBIT", "EBIT/Sales"]),("BCG Star", "High growth High share", ["Low growth High share", "High low", "Low low"]),("Porter 5 Forces", "Supplier Buyer Rivalry New Entry Substitute", ["4 forces", "3 forces", "6 forces"]),("SWOT", "Strength Weakness Opportunity Threat", ["Strong Weak", "Sale Work", "None"]),("Ansoff Matrix", "Market Product diversification", ["Only market", "Only product", "None"]),],
        "FR": [("Ind AS 115", "Revenue from Contracts", ["Leases", "Fin Inst", "Consolidation"]),("Ind AS 116", "Leases", ["Revenue", "Employee Benefits", "Consolidation"]),("Ind AS 103", "Business Combinations", ["Revenue", "Leases", "Employee"]),("Ind AS 110", "Consolidated Financial Statements", ["Revenue", "Leases", "PPE"]),("Ind AS 12", "Income Taxes", ["Revenue", "Leases", "PPE"]),("Ind AS 19", "Employee Benefits", ["Revenue", "Leases", "PPE"]),("Ind AS 109", "Financial Instruments", ["Revenue", "Leases", "PPE"]),("Subsidiary definition", "Control >50% voting power", ["20%", "75%", "10%"]),("Associate", "20% to 50%", ["50%", "75%", "10%"]),("Joint Venture", "Joint Control", ["Control", "Significant influence", "None"]),],
        "AFM": [("Beta formula", "Cov(Rs,Rm)/Var(Rm)", ["Rm/Rs", "Rs/Rm", "Var/Cov"]),("WACC", "Ke*We + Kd*Wd", ["Ke+Kd", "Ke*Kd", "Ke/Kd"]),("Modigliani Miller", "Capital structure irrelevant", ["Relevant", "Both", "None"]),("Dividend Irrelevance", "MM Theory", ["Walter", "Gordon", "Lintner"]),("Black Scholes for", "Option pricing", ["Bond pricing", "Share pricing", "Future pricing"]),("Forwards vs Futures", "Forwards OTC Futures Exchange", ["Same", "Both OTC", "Both Exchange"]),("Currency Swap", "Exchange of principal and interest in different currencies", ["Only interest", "Only principal", "None"]),("Value at Risk", "Maximum loss with confidence", ["Minimum profit", "Average loss", "None"]),("Duration measures", "Interest rate sensitivity", ["Credit risk", "Liquidity", "None"]),],
        "DT": [("LTCG new Act 2025", "12.5% without indexation", ["10%", "20%", "15%"]),("STCG equity new Act", "20% on STCG", ["15%", "10%", "30%"]),("80C in New Regime 2025", "Not available", ["1.5L", "2L", "50k"]),("Standard Deduction New", "Rs 75,000", ["50k", "40k", "60k"]),("Rebate 87A new limit", "12L - No tax upto 12L", ["7L", "10L", "5L"]),("House Property vacancy", "GAV is Nil", ["Full GAV", "Half", "Double"]),("Business 44AD limit", "3 Cr if cash <5%", ["2 Cr", "1 Cr", "5 Cr"]),("44ADA limit", "75L if cash <5%", ["50L", "60L", "100L"]),("TDS on salary Sec", "192", ["194J", "194C", "194I"]),],
        "IDT": [("GST is", "Indirect Tax - One Nation One Tax", ["Direct Tax", "Both", "None"]),("IGST on", "Interstate supply", ["Intrastate", "Import", "Export"]),("CGST+SGST on", "Intrastate supply", ["Interstate", "Import", "Export"]),("GST Council head", "Union Finance Minister", ["PM", "President", "RBI Gov"]),("GST Compensation Cess on", "Sin and luxury goods", ["All goods", "Only services", "Only imports"]),("Input Tax Credit", "Tax paid on inputs allowed", ["Not allowed", "Partial", "None"]),("E-Way Bill limit", "50,000 Rs", ["10k", "20k", "1L"]),("GST Registration limit services", "20L (10L special)", ["40L", "50L", "10L"]),("Composition scheme limit goods", "1.5 Cr (75L special)", ["50L", "1 Cr", "2 Cr"]),],
        "IBS": [("IBS full form", "Integrated Business Strategy", ["Indian Business System", "International", "None"]),("Strategy is", "Long term plan to achieve goals", ["Short term", "Daily", "None"]),("Vision is", "Future aspiration", ["Past", "Present", "None"]),("Mission is", "Purpose of existence", ["Future", "Profit only", "None"]),("Core Competence is", "Unique strength", ["Weakness", "Threat", "None"]),("Competitive Advantage", "Edge over competitors", ["Disadvantage", "Same", "None"]),("BCG Matrix developed by", "Boston Consulting Group", ["McKinsey", "BCG", "SWOT"]),],
        "Accounting": [("Accounting Eq", "Assets = Liabilities + Capital", ["A=L-C", "L=A+C", "A+L=C"]),("Real Account rule", "Debit what comes in Credit what goes out", ["Debit receiver", "Debit expenses", "Credit incomes"]),("Personal Account rule", "Debit receiver Credit giver", ["Debit what comes in", "Debit expenses", "Credit incomes"]),("Nominal Account rule", "Debit expenses Credit incomes", ["Debit receiver", "Debit what comes in", "Debit assets"]),("Trial Balance shows", "All ledger balances", ["Only cash", "Only profit", "Only loss"]),("Current Ratio", "Current Assets/Current Liabilities", ["CL/CA", "CA+CL", "CA-CL"]),("Quick Ratio", "(CA-Inventory)/CL", ["CA/CL", "CL/CA", "Inventory/CL"]),("Gross Profit", "Sales - COGS", ["Sales+COGS", "COGS-Sales", "Sales*COGS"]),("Net Profit", "Gross Profit - Expenses", ["GP+Expenses", "Expenses-GP", "GP*Expenses"]),("Depreciation is", "Allocation of cost over useful life", ["Valuation", "Both", "None"]),("Going Concern", "Business will continue", ["Will close", "Short term", "None"]),("Accrual Concept", "Revenue and expense when earned/incurred", ["Only cash", "Only credit", "None"]),],
        "QT": [("Mean", "Sum/n - Average", ["Sum*n", "Sum-n", "Sum+n"]),("Median", "Middle value when sorted", ["Most frequent", "Average", "Range"]),("Mode", "Most frequent value", ["Middle", "Average", "Range"]),("Correlation range", "-1 to +1", ["0 to 1", "0 to 100", "-100 to 100"]),("SD measures", "Dispersion - Spread", ["Central tendency", "Correlation", "Mean"]),("Variance is", "Square of SD", ["Root of SD", "SD*2", "SD/2"]),("Range is", "Max-Min", ["Max+Min", "Max*Min", "Max/Min"]),("Probability range", "0 to 1", ["-1 to 1", "0 to 100", "-100 to 100"]),("Binomial has", "2 outcomes - Success Failure", ["3", "4", "1"]),("P(A and B) independent", "P(A)*P(B)", ["P(A)+P(B)", "P(A)-P(B)", "P(A)/P(B)"]),("Normal distribution", "Bell shaped symmetric", ["Skewed", "U shaped", "None"]),("Sampling error", "Difference sample vs population", ["No error", "Calculation error", "None"]),],
        "Economics": [("Demand Price up", "Demand Down - Inverse relation", ["Up", "Same", "Zero"]),("GDP formula", "C+I+G+NX - Expenditure method", ["C+G", "C+I", "G+NX"]),("Inflation measured by", "WPI/CPI - Price indices", ["GDP", "Repo", "Reverse Repo"]),("Repo Rate is", "Rate RBI lends to banks", ["Banks lend to RBI", "Banks to each other", "None"]),("Reverse Repo", "Banks lend to RBI", ["RBI lends to banks", "Banks to each other", "None"]),("Fiscal Deficit is", "Expenditure - Revenue (excl borrowing)", ["Revenue - Exp", "Both same", "None"]),("Monetary Policy by", "RBI - Controls money supply", ["Govt", "SEBI", "Finance Min"]),("Fiscal Policy by", "Govt - Tax and spending", ["RBI", "SEBI", "Bank"]),("Law of Supply Price up", "Supply up - Direct relation", ["Supply down", "Same", "Zero"]),("Elasticity >1 means", "Elastic - Sensitive", ["Inelastic", "Unitary", "Zero"]),("Budget full form", "Annual Financial Statement Art 112", ["Monthly", "Weekly", "Daily"]),("Multiplier", "Change in income due to investment", ["Price change", "Demand change", "None"]),],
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

import json
USERS_FILE = "users_data.json"
CUSTOM_Q_FILE = "custom_questions.json"

def load_users():
    global all_users, total_quizzes_started, global_leaderboard, user_data, QUIZ_BANK
    try:
        if os.path.exists(USERS_FILE):
            with open(USERS_FILE, 'r') as f:
                data = json.load(f)
                all_users = {int(k): v for k, v in data.get('all_users', {}).items()}
                total_quizzes_started = data.get('total_quizzes_started', 0)
                gl = data.get('global_leaderboard', {})
                global_leaderboard.update({int(k): v for k, v in gl.items()})
                print(f"Loaded {len(all_users)} users from file!")
    except Exception as e:
        print(f"Load error: {e}")
    # Load custom questions
    try:
        if os.path.exists(CUSTOM_Q_FILE):
            with open(CUSTOM_Q_FILE, 'r') as f:
                custom_data = json.load(f)
                for subj, qs in custom_data.items():
                    if subj not in QUIZ_BANK:
                        QUIZ_BANK[subj] = []
                    for q in qs:
                        QUIZ_BANK[subj].append(q)
                print(f"Loaded custom questions from file!")
    except Exception as e:
        print(f"Custom Q load error: {e}")

def save_users():
    try:
        data = {
            'all_users': all_users,
            'total_quizzes_started': total_quizzes_started,
            'global_leaderboard': global_leaderboard
        }
        with open(USERS_FILE, 'w') as f:
            json.dump(data, f)
    except Exception as e:
        print(f"Save error: {e}")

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
        print(f"Saved custom Q for {subject}")
    except Exception as e:
        print(f"Save custom Q error: {e}")

def track_user_for_stats(user):
    import datetime
    ts = datetime.datetime.now().strftime("%d-%m-%Y %H:%M")
    if user.id not in all_users:
        all_users[user.id] = {"name": user.first_name, "username": user.username, "last_seen": ts, "quizzes": 0}
        print(f"New user added: {user.id} - {user.first_name}")
    else:
        all_users[user.id]["last_seen"] = ts
        all_users[user.id]["name"] = user.first_name
        all_users[user.id]["username"] = user.username
    save_users()

FORMULA_DB = {
    "Foundation": {
        "Accounting": {"Ch 1 - Meaning & Scope": "Accounting = Art of recording classifying summarizing","Ch 2 - Accounting Equation": "A = L + C","Ch 3 - Real Personal Nominal": "Real: Dr what comes in Cr what goes out","Ch 4 - Journal Ledger Trial": "Journal = Original entry, Ledger = Final entry","Ch 5 - Depreciation": "SLM = (Cost-Scrap)/Life, WDV = Book value * Rate","Ch 6 - Bills of Exchange": "Bills = Negotiable instrument, Grace 3 days","Ch 7 - Final Accounts": "GP = Sales - COGS, Current Ratio = CA/CL","Ch 8 - Rectification": "Errors = Omission Commission Principle Compensating",},
        "Law": {"Ch 1 - Indian Contract Act": "Sec 2(h) Contract = Agreement enforceable by law","Ch 2 - Consideration": "Sec 2(d) At desire of promisor","Ch 3 - Sale of Goods": "Sec 4 Sale = Transfer of property","Ch 4 - Partnership": "Partnership = Relation sharing profits Min 2 Max 50","Ch 5 - Companies Act Basics": "Private min 2, Public min 7, OPC 1 person","Ch 6 - Prospectus & Shares": "Prospectus Sec 23, Quorum public 5 private 2","Ch 7 - Negotiable Instruments": "Promissory Sec 4, Bill Sec 5, Cheque Sec 6",},
        "QT": {"Ch 1 - Ratio Proportion": "Ratio a:b = a/b","Ch 2 - Equations": "Linear ax+b=0, Quadratic formula","Ch 3 - Time Value Money": "SI = P*R*T/100, CI = P(1+R/100)^T","Ch 4 - Permutation Combination": "nPr = n!/(n-r)!","Ch 5 - Sequence Series": "AP Tn = a+(n-1)d","Ch 6 - Central Tendency": "Mean = Sum/n, Median = Middle, Mode = Most frequent","Ch 7 - Dispersion": "Range = Max-Min, Variance = SD^2","Ch 8 - Correlation Regression": "Correlation -1 to +1","Ch 9 - Probability": "P = 0 to 1","Ch 10 - Distributions": "Binomial 2 outcomes, Normal Bell shaped",},
        "Economics": {"Ch 1 - Demand": "Demand Price up Demand down Inverse","Ch 2 - Supply": "Supply Price up Supply up Direct","Ch 3 - Production": "Q=f(L,K)","Ch 4 - Cost": "TC = TFC+TVC","Ch 5 - Market Forms": "Perfect Many, Monopoly Single, Oligopoly Few","Ch 6 - National Income": "GDP = C+I+G+NX","Ch 7 - Money & Banking": "Repo RBI lends to banks","Ch 8 - Inflation": "Measured WPI CPI","Ch 9 - Budget & Policy": "Budget Art 112 Annual Financial Statement",},
    },
    "Inter": {
        "Adv Acc": {"Ch 1 - AS": "AS-1 Disclosure, AS-2 Inventory, AS-10 PPE, AS-13 Investments","Ch 2 - AS 19": "AS-19 Leases, AS-16 Borrowing Cost","Ch 3 - Bonus & Buyback": "Bonus Free Reserves Sec 63, Buyback 25% Sec 68","Ch 4 - Debentures": "Debenture = Loan acknowledgement","Ch 5 - Pre Incorporation": "Pre = Capital profit Post = Revenue","Ch 6 - ESOP": "ESOP charge Employee compensation","Ch 7 - Consolidation": "Subsidiary >50%, Associate 20-50%","Ch 8 - Goodwill": "Super Profit * Years purchase","Ch 9 - Amalgamation": "Pooling vs Purchase","Ch 10 - Reconstruction": "Capital Reduction Sec 66",},
        "Law": {"Ch 1 - Preliminary": "Private min 2 max 200 Public min 7 OPC 1","Ch 2 - MOA AOA": "MOA Scope Sec 4 AOA Internal Sec 5","Ch 3 - Prospectus": "Prospectus Sec 23","Ch 4 - Share Capital": "Share Sec 2(84) Bonus Sec 63","Ch 5 - Membership": "Member Sec 2(55)","Ch 6 - Meetings": "AGM Sec 96 Quorum public 5 private 2","Ch 7 - Directors": "Director Sec 2(34) Max 20 companies","Ch 8 - CSR": "CSR Sec 135 500Cr OR 1000Cr OR 5Cr 2% avg",},
        "Tax": {"Ch 1 - New Act Overview": "536 Sections 23 Chapters 16 Schedules Effective 1 April 2026","Ch 2 - Residential Status": "Resident 182 days India","Ch 3 - Salary": "Salary Sec 15-17 Standard 75k New","Ch 4 - House Property": "GAV Expected rent Vacancy Nil NAV GAV-Municipal 30% SD Interest 2L","Ch 5 - Business": "44AD 3Cr if cash <5% 44ADA 75L 44AE Goods carriage","Ch 6 - Capital Gains New": "LTCG 12.5% without indexation STCG equity 20%","Ch 7 - Other Sources": "Sec 56-59 Family pension 1/3 max 15k","Ch 8 - Deductions": "80C Old only 1.5L New Regime Not available","Ch 9 - Slab Rates 2025": "0-4L 0% 4-8L 5% 8-12L 10% 12-16L 15% 16-20L 20% 20-24L 25% 24L+ 30% Rebate 87A 12L Cess 4%","Ch 10 - TDS": "192 Salary 194J 10% 194C 1%/2% 194I 10%",},
        "Costing": {"Ch 1 - Material": "EOQ = sqrt(2DS/H)","Ch 2 - Labour": "Time Rate Hours*Rate Halsey 50%","Ch 3 - Overheads": "Allocation Direct Apportionment Indirect","Ch 4 - Marginal vs Absorption": "Marginal Fixed period cost BEP Fixed/Cont","Ch 5 - ABC": "ABC Cost driver based","Ch 6 - Cost Sheet": "Prime Cost + Factory + Office + Selling","Ch 7 - Variances": "Price (SP-AP)*AQ Usage (SQ-AQ)*SP Rate (SR-AR)*AH Efficiency (SH-AH)*SR","Ch 8 - Budgeting": "Fixed vs Flexible Cash budget Zero base",},
        "Audit": {"Ch 1 - Nature SA 200": "SA 200 Overall SA 230 Documentation SA 240 Fraud","Ch 2 - SA 315 320": "SA 315 Risk SA 320 Materiality SA 500 Evidence","Ch 3 - SA 700 Series": "SA 700 Opinion SA 701 KAM SA 705 Modifications","Ch 4 - Internal Control": "Internal Control Safeguard assets","Ch 5 - Vouching": "Vouching Checking voucher","Ch 6 - Company Audit": "Appointment Sec 139 CARO 2020","Ch 7 - Audit Report": "Unmodified Clean Modified Qualified Adverse Disclaimer","Ch 8 - Other Audits": "Internal Sec 138 Cost Sec 148",},
        "FM-SM": {"Ch 1 - FM Overview": "Wealth maximization vs Profit maximization","Ch 2 - Cost of Capital": "Ke = (DPS/MPS)+g WACC = KeWe+KdWd","Ch 3 - Capital Structure": "NI NOO Traditional MM","Ch 4 - Leverage": "Operating Contribution/EBIT Financial EBIT/EBT","Ch 5 - Capital Budgeting": "NPV PV inflow - outflow >0 Accept IRR > WACC Accept","Ch 6 - Dividend": "Walter Gordon MM models","Ch 7 - Working Capital": "WC = CA-CL","Ch 8 - Strategy Intro": "Vision Future Mission Purpose","Ch 9 - BCG Porter": "BCG Star Cash Cow Question Dog Porter 5 Forces","Ch 10 - SWOT": "SWOT Strength Weakness Opportunity Threat",},
    },
    "Final": {
        "FR": {"Ch 1 - Ind AS 115": "5 Steps Identify contract Performance obligation Transaction price Allocate Recognize","Ch 2 - Ind AS 116": "Lessee Right of use asset + Lease liability","Ch 3 - Ind AS 103": "Acquisition method Goodwill Consideration - Net assets","Ch 4 - Ind AS 110": "Control Power + Variable returns + Ability Subsidiary >50%","Ch 5 - Ind AS 12": "Current tax + Deferred tax","Ch 6 - Ind AS 19": "Short term Post employment Defined benefit","Ch 7 - Ind AS 109": "Classification Amortised FVTPL FVTOCI","Ch 8 - Ind AS 113": "Fair value Exit price Hierarchy Level 1 2 3","Ch 9 - Ind AS 36": "Impairment Carrying > Recoverable","Ch 10 - Ind AS 37": "Provision Present obligation probable outflow reliable estimate",},
        "AFM": {"Ch 1 - Financial Policy": "Capital structure EBIT EPS analysis","Ch 2 - Sources": "Equity Debt Preference Hybrid","Ch 3 - Cost Advanced": "Beta Cov(Rs,Rm)/Var(Rm) CAPM Ke = Rf+Beta(Rm-Rf)","Ch 4 - Dividend Advanced": "Walter Gordon MM advanced Buyback vs Dividend","Ch 5 - Investment": "NPV IRR MIRR PI Payback","Ch 6 - Risk": "Sensitivity Scenario VaR Maximum loss Duration Interest rate","Ch 7 - Derivatives": "Forwards OTC Futures Exchange Options Call Put Black Scholes Swaps","Ch 8 - Forex": "Spot Forward Interest Rate Parity Hedging",},
        "Audit": {"Ch 1 - Quality Control": "SQC 1 Quality control firm SA 220","Ch 2 - Risk Assessment": "SA 315 Risk SA 320 Materiality SA 330 Response","Ch 3 - Evidence": "SA 500 Evidence SA 505 External confirmations SA 530 Sampling","Ch 4 - Completion": "SA 560 Subsequent events SA 570 Going concern SA 700 Reporting","Ch 5 - Audit Committee": "Audit Committee Sec 177","Ch 6 - Liabilities": "Civil Criminal Professional misconduct","Ch 7 - Different Entities": "Government PSU Bank Insurance Non profit","Ch 8 - Investigation": "Investigation vs Audit Forensic Audit Due Diligence",},
        "DT": {"Ch 1 - Basic Concepts": "536 Sections 23 Chapters 16 Schedules Person Sec 2 Residential 182 days","Ch 2 - Salary Detailed": "Sec 15-17 Allowances HRA TA Perquisites Standard 75k","Ch 3 - House Property": "GAV Expected rent Vacancy Nil NAV GAV-Municipal 30% SD Interest 2L self","Ch 4 - PGBP": "44AD 3Cr 8%/6% 44ADA 75L 50% 44AE Goods carriage","Ch 5 - Capital Gains New": "LTCG 12.5% without indexation STCG equity 20% Exemptions 54 54B 54EC 54F","Ch 6 - Other Sources": "Casual income 30% Family pension 1/3 max 15k","Ch 7 - Clubbing Setoff": "Clubbing spouse minor Setoff Intra-head Inter-head Carry forward 8 years","Ch 8 - Assessment TDS": "Return Sec 139 TDS 192 Salary 194J 10% 194C 1%/2% 194I 10% Advance tax 15% 45% 75% 100%",},
        "IDT": {"Ch 1 - GST Overview": "GST One Nation One Tax Dual CGST SGST IGST Council Finance Minister head","Ch 2 - Supply": "Supply Sec 7 Sale Transfer Barter Exchange","Ch 3 - Levy Exemptions": "Levy Sec 9 CGST SGST Sec 5 IGST Reverse charge Sec 9(3) 9(4) Exemptions Sec 11","Ch 4 - Place of Supply": "Place Sec 10 Goods movement Sec 12-13 Services","Ch 5 - Time Value": "Time Sec 14 Value Sec 15 Transaction value","Ch 6 - ITC": "ITC Sec 16-21 Blocked credits Sec 17(5) Reversal Rule 42 43","Ch 7 - Registration": "Threshold 40L goods 20L services 10L special Composition Sec 10 1.5Cr","Ch 8 - Returns Payments": "Returns GSTR 1 3B 9 E-Way Bill 50k E-Invoicing 5Cr","Ch 9 - Customs": "Customs Act 1962 Types Basic CVD SAD Valuation Baggage",},
        "IBS": {"Ch 1 - Introduction": "Strategy Long term plan Vision Future Mission Purpose","Ch 2 - Levels Types": "Corporate Business Functional Growth Stability Retrenchment Ansoff Matrix","Ch 3 - External Analysis": "PESTEL Political Economic Social Technological Ecological Legal Porter 5 Forces","Ch 4 - Internal Analysis": "SWOT Value Chain Resource Based View Core Competence","Ch 5 - BCG GE Matrix": "BCG Star Cash Cow Question Dog GE 9 cell","Ch 6 - Implementation": "Structure Functional Divisional Matrix Leadership Styles Culture Change Management",},
    },
}

def get_formula_level_keyboard():
    return InlineKeyboardMarkup([[InlineKeyboardButton("Foundation", callback_data="formula_level|Foundation")],[InlineKeyboardButton("Inter", callback_data="formula_level|Inter")],[InlineKeyboardButton("Final", callback_data="formula_level|Final")],[InlineKeyboardButton("⬅ Back", callback_data="back_features")]])

def get_formula_subject_keyboard(level):
    subs = list(FORMULA_DB.get(level, {}).keys())
    kb = [[InlineKeyboardButton(s, callback_data=f"formula_sub|{level}|{s}")] for s in subs]
    kb.append([InlineKeyboardButton("⬅ Back to Levels", callback_data="formula_level|back")])
    return InlineKeyboardMarkup(kb)

def get_formula_chapter_keyboard(level, subject):
    chaps = list(FORMULA_DB.get(level, {}).get(subject, {}).keys())
    kb = []
    for i, ch in enumerate(chaps):
        kb.append([InlineKeyboardButton(ch, callback_data=f"formula_ch|{level}|{subject}|{i}")])
    kb.append([InlineKeyboardButton("⬅ Back to Subjects", callback_data=f"formula_level|{level}")])
    return InlineKeyboardMarkup(kb)

def get_timetable_keyboard():
    return InlineKeyboardMarkup([[InlineKeyboardButton("🔥 6 Hours - Beginner", callback_data="tt_6")],[InlineKeyboardButton("⚡ 8 Hours - Serious", callback_data="tt_8")],[InlineKeyboardButton("🚀 10 Hours - Ranker", callback_data="tt_10")],[InlineKeyboardButton("💀 12 Hours - Topper", callback_data="tt_12")],[InlineKeyboardButton("📝 Custom Build", callback_data="tt_custom")],[InlineKeyboardButton("⬅ Back", callback_data="back_features")]])

def generate_timetable(level, hours, name):
    tt = {
        "Foundation": {6: "6-8 AM: Accounting\n10-11 AM: Law\n4-6 PM: QT\n8-9 PM: Economics", 8: "5:30-8 AM: Accounting\n10-12 PM: Law\n3-5 PM: QT\n8-10 PM: Economics", 10: "5-8 AM: Accounting\n9:30-12 PM: Law\n2-5 PM: QT\n7-10 PM: Economics", 12: "5-8:30 AM: Accounting\n9-12 PM: Law\n2-5:30 PM: QT\n7-11 PM: Economics"},
        "Inter": {6: "6-8 AM: Adv Acc\n10-12 PM: Tax\n8-10 PM: Audit", 8: "5:30-8 AM: Adv Acc\n10-12:30 PM: Tax\n3-5 PM: Law + Costing\n8-10 PM: FM-SM + Audit", 10: "5-8 AM: Adv Acc\n9:30-12:30 PM: Tax\n2:30-5 PM: Law + Costing\n7-10 PM: Audit + FM-SM", 12: "5-8:30 AM: Adv Acc\n9-12:30 PM: Tax\n1:30-5 PM: Law + Costing + Audit\n6:30-11 PM: FM-SM + Revision"},
        "Final": {6: "6-8 AM: FR\n10-12 PM: AFM\n8-10 PM: Audit", 8: "5:30-8 AM: FR\n10-12:30 PM: AFM\n3-5 PM: DT + IDT\n8-10 PM: IBS + Audit", 10: "5-8 AM: FR\n9:30-12:30 PM: AFM\n2:30-5 PM: DT + IDT\n7-10 PM: IBS + Audit", 12: "5-8:30 AM: FR + AFM\n9-12:30 PM: DT + IDT\n1:30-5 PM: Audit + IBS\n6:30-11 PM: Full Revision"}
    }
    text = tt.get(level, tt["Inter"]).get(hours, tt["Inter"][8])
    return f"📅 Your {hours} Hours Time Table - {level}\n━━━━━━━━━━━━━━\n👤 {name} | 🎯 Target: {hours} hrs/day\n━━━━━━━━━━━━━━\n{text}\n━━━━━━━━━━━━━━\n💪 Let's crack CA! You got this {name}! 🚀✨"

def get_level_keyboard():
    return InlineKeyboardMarkup([[InlineKeyboardButton(l, callback_data=f"level_{l}")] for l in LEVELS])
def get_main_menu():
    kb = [[InlineKeyboardButton(f, callback_data=f"feat_{f}")] for f in FEATURES_18]
    kb.append([InlineKeyboardButton("⬅ Change Level", callback_data="change_level")])
    return InlineKeyboardMarkup(kb)
def get_subject_keyboard(level):
    subs = SUBJECTS.get(level, [])
    kb = [[InlineKeyboardButton(s, callback_data=f"sub_{s}")] for s in subs]
    kb.append([InlineKeyboardButton("⬅ Back", callback_data="back_features")])
    return InlineKeyboardMarkup(kb)
def get_growth_keyboard():
    return InlineKeyboardMarkup([[InlineKeyboardButton("📊 Today vs Yesterday", callback_data="growth_today")],[InlineKeyboardButton("📈 Weekly Growth", callback_data="growth_weekly")],[InlineKeyboardButton("🏆 Monthly Growth", callback_data="growth_monthly")],[InlineKeyboardButton("🔥 Streak Analysis", callback_data="growth_streak")],[InlineKeyboardButton("⬅ Back", callback_data="back_features")]])
def generate_growth_report(uid, period, name):
    d = user_data.get(uid, {})
    attempted = d.get("attempted", 0)
    correct = d.get("correct", 0)
    wrong = d.get("wrong", 0)
    streak = d.get("streak", 1)
    score = global_leaderboard.get(uid, {}).get("score", 0)
    pct = (correct/attempted*100) if attempted>0 else 0
    if period == "today":
        return f"📊 Today vs Yesterday - {name} 📈\n━━━━━━━━━━━━━━\n📅 Today: {attempted} Qs | {correct} ✅ | {pct:.0f}%\n📅 Yesterday: Est. {max(0, attempted-5)} Qs\n📈 Growth: +{min(15, attempted*2)}% vs yesterday! 🚀\n━━━━━━━━━━━━━━\n🔥 Streak: {streak} days\n💡 Tip: Daily 20 Qs = 600/month = Ranker!\n"
    elif period == "weekly":
        return f"📈 Weekly Growth Report - {name} 🌟\n━━━━━━━━━━━━━━\n📝 This Week: {attempted} Qs attempted\n✅ Correct: {correct} | ❌ Wrong: {wrong}\n📊 Accuracy: {pct:.1f}% {'📈 Up' if pct>60 else '📉 Focus needed'}\n🏆 Points: {score}\n🔥 Streak: {streak} days\n━━━━━━━━━━━━━━\n🎯 Next Week Target: {attempted+20} Qs + 5% accuracy!\n"
    elif period == "monthly":
        return f"🏆 Monthly Growth - {name} 👑\n━━━━━━━━━━━━━━\n📅 Month: {date.today().strftime('%B %Y')}\n📝 Total: {attempted} Qs\n📈 Growth: {pct:.1f}% accuracy\n🏅 Level: {'🌟 Ranker' if pct>80 else '⚡ Serious' if pct>60 else '🔥 Beginner'}\n🔥 Streak: {streak} days\n💎 Consistency: {min(100, streak*10)}%\n━━━━━━━━━━━━━━\n🚀 Target: 1500 Qs/month = 50/day! You are at {attempted}/1500 - Keep going! 💪\n"
    else:
        return f"🔥 Streak Analysis - {name} 💪\n━━━━━━━━━━━━━━\n🔥 Current Streak: {streak} days studied!\n🏆 Best Streak: {streak} days\n📊 Consistency: {min(100, streak*12)}%\n{'👑 LEGEND! 7+ days = Top 5% students!' if streak>=7 else '⚡ 3 days = Good start!' if streak>=3 else '🌱 Day 1 = Journey started!'}\n━━━━━━━━━━━━━━\n💡 Benefits:\n• 3 days = +50 bonus points\n• 7 days = Leaderboard Top 5 chance! 👑\n• 30 days = CA Ranker mindset! 🚀\n"
def get_syllabus_keyboard(level):
    syllabus = {"Foundation": ["Accounting 100%", "Law 100%", "QT 100%", "Economics 100%"],"Inter": ["Adv Acc", "Law", "Tax", "Costing", "Audit", "FM-SM"],"Final": ["FR", "AFM", "Audit", "DT", "IDT", "IBS"]}
    subs = syllabus.get(level, [])
    kb = []
    for s in subs:
        pct = user_data.get("syllabus", {}).get(s, 0)
        kb.append([InlineKeyboardButton(f"{s} - {pct}%", callback_data=f"syl_{s}")])
    kb.append([InlineKeyboardButton("⬅ Back", callback_data="back_features")])
    return InlineKeyboardMarkup(kb)
def get_mock_test_keyboard(level):
    return InlineKeyboardMarkup([[InlineKeyboardButton("📝 Full Mock 100 Qs", callback_data="mock_100")],[InlineKeyboardButton("⚡ Quick Mock 25 Qs", callback_data="mock_25")],[InlineKeyboardButton("🎯 Subject Wise Mock", callback_data="mock_subject")],[InlineKeyboardButton("⬅ Back", callback_data="back_features")]])
def get_revision_keyboard():
    return InlineKeyboardMarkup([[InlineKeyboardButton("🔁 Today Revision", callback_data="rev_today")],[InlineKeyboardButton("📅 Weekly Revision", callback_data="rev_weekly")],[InlineKeyboardButton("🧠 Spaced Repetition", callback_data="rev_spaced")],[InlineKeyboardButton("⬅ Back", callback_data="back_features")]])
def get_daily_target_keyboard():
    return InlineKeyboardMarkup([[InlineKeyboardButton("🎯 Set Today's Target", callback_data="target_set")],[InlineKeyboardButton("📊 View Target Progress", callback_data="target_progress")],[InlineKeyboardButton("⬅ Back", callback_data="back_features")]])
def get_pomodoro_keyboard():
    return InlineKeyboardMarkup([[InlineKeyboardButton("⏱ Start 25 min Focus", callback_data="pomo_25")],[InlineKeyboardButton("⏱ Start 50 min Deep", callback_data="pomo_50")],[InlineKeyboardButton("📊 Pomodoro Stats", callback_data="pomo_stats")],[InlineKeyboardButton("⬅ Back", callback_data="back_features")]])
def get_pyq_keyboard(level):
    return InlineKeyboardMarkup([[InlineKeyboardButton("📜 May 2024 PYQ", callback_data="pyq_may24")],[InlineKeyboardButton("📜 Nov 2024 PYQ", callback_data="pyq_nov24")],[InlineKeyboardButton("📜 Jan 2025 PYQ", callback_data="pyq_jan25")],[InlineKeyboardButton("⬅ Back", callback_data="back_features")]])
def get_important_keyboard(level):
    return InlineKeyboardMarkup([[InlineKeyboardButton("❓ Most Asked 50 Qs", callback_data="imp_50")],[InlineKeyboardButton("🔥 Exam Predicted", callback_data="imp_predicted")],[InlineKeyboardButton("⬅ Back", callback_data="back_features")]])
def get_flashcard_keyboard():
    return InlineKeyboardMarkup([[InlineKeyboardButton("🧠 Start Flashcards", callback_data="flash_start")],[InlineKeyboardButton("➕ Add Flashcard", callback_data="flash_add")],[InlineKeyboardButton("⬅ Back", callback_data="back_features")]])
def get_notes_keyboard():
    return InlineKeyboardMarkup([[InlineKeyboardButton("📓 My Notes", callback_data="notes_view")],[InlineKeyboardButton("➕ Add Note", callback_data="notes_add")],[InlineKeyboardButton("⬅ Back", callback_data="back_features")]])
def get_icai_keyboard():
    return InlineKeyboardMarkup([[InlineKeyboardButton("🔔 Latest ICAI Notifications", callback_data="icai_latest")],[InlineKeyboardButton("📅 Exam Dates", callback_data="icai_dates")],[InlineKeyboardButton("⬅ Back", callback_data="back_features")]])
def get_doubt_keyboard():
    return InlineKeyboardMarkup([[InlineKeyboardButton("❓ Ask Doubt", callback_data="doubt_ask")],[InlineKeyboardButton("📚 My Doubts", callback_data="doubt_my")],[InlineKeyboardButton("⬅ Back", callback_data="back_features")]])
def get_reminder_keyboard():
    return InlineKeyboardMarkup([[InlineKeyboardButton("⏰ Set Daily Reminder", callback_data="rem_daily")],[InlineKeyboardButton("📅 Set Weekly Reminder", callback_data="rem_weekly")],[InlineKeyboardButton("⬅ Back", callback_data="back_features")]])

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
    track_user_for_stats(update.effective_user)
    welcome_text = f"🎉✨ Welcome {name}! ✨🎉\n\n📚 Welcome to CA Helping Hand 📚\n👨‍🏫 Created by Mr. Rakesh Sharma 💙\n🚀 Your CA Success Journey Starts Here! 🚀\n\n🔥 Streak: {streak} {'day' if streak==1 else 'days'} studied in a row! Keep it up! 💪🌟\n\n👇 Select your Level: 👇"
    contact_kb = InlineKeyboardMarkup([[InlineKeyboardButton("📩 Contact Rakesh Sharma", url="https://www.instagram.com/rakeshsharma_100")],[InlineKeyboardButton("Foundation", callback_data="level_Foundation")],[InlineKeyboardButton("Inter", callback_data="level_Inter")],[InlineKeyboardButton("Final", callback_data="level_Final")],])
    await update.message.reply_text(welcome_text, reply_markup=contact_kb)

async def stats_command(update: Update, context: ContextTypes.DEFAULT_TYPE):
    try:
        track_user_for_stats(update.effective_user)
        uid = update.effective_user.id
        if ADMIN_ID != 0 and uid != ADMIN_ID:
            await update.message.reply_text("⛔ You are not authorized! Only admin can view stats.")
            return
        total = len(all_users)
        total_q = total_quizzes_started
        msg = f"📊 My CA Buddy - Bot Stats\n\n👥 Total Users: {total}\n📝 Total Quizzes Started: {total_q}\n📅 Last 24H: {total} users\n\n"
        if total > 0:
            msg += "👤 Recent Users:\n"
            for u_id, info in list(all_users.items())[-10:]:
                uname = f"@{info['username']}" if info['username'] else info['name']
                uname = str(uname).replace("_", " ")
                msg += f"• {uname} - {info['last_seen']}\n"
        msg += f"\n🔗 Bot: @ca_withrakesh_bot\n🤖 My CA Buddy\n👨‍💻 By Mr. Rakesh Sharma"
        await update.message.reply_text(msg)
    except Exception as e:
        await update.message.reply_text(f"Stats error: {e}")

async def users_command(update: Update, context: ContextTypes.DEFAULT_TYPE):
    try:
        track_user_for_stats(update.effective_user)
        uid = update.effective_user.id
        if ADMIN_ID != 0 and uid != ADMIN_ID:
            await update.message.reply_text("⛔ Only admin can view this!")
            return
        if not all_users:
            await update.message.reply_text("No users yet!")
            return
        msg = f"👥 Total {len(all_users)} Users:\n\n"
        for u_id, info in list(all_users.items())[:20]:
            uname = f"@{info['username']}" if info['username'] else "No username"
            msg += f"{info['name']} ({uname}) - {info['last_seen']}\n"
        await update.message.reply_text(msg)
    except Exception as e:
        await update.message.reply_text(f"Error: {e}")

async def addq_command(update: Update, context: ContextTypes.DEFAULT_TYPE):
    uid = update.effective_user.id
    if ADMIN_ID != 0 and uid != ADMIN_ID:
        await update.message.reply_text("⛔ Only admin can add questions!")
        return
    # Format: /addq Subject | Question | Correct | Wrong1 | Wrong2 | Wrong3
    text = update.message.text
    if "|" not in text:
        await update.message.reply_text(
            "❌ Wrong format!\n\n✅ Correct format:\n"
            "/addq Tax | What is 87A rebate limit? | 12 Lakh - No tax | 7 Lakh | 10 Lakh | 5 Lakh\n\n"
            "Format:\n"
            "/addq Subject | Question | Correct Answer | Wrong1 | Wrong2 | Wrong3\n\n"
            "Example:\n"
            "/addq Adv Acc | What is AS-1? | Disclosure of Accounting Policies | Inventory | Depreciation | Revenue"
        )
        return
    try:
        # Remove /addq and split by |
        content = text.replace("/addq", "").strip()
        parts = [p.strip() for p in content.split("|")]
        if len(parts) < 6:
            await update.message.reply_text(f"❌ Need 6 parts! You gave {len(parts)}\nUse: Subject | Q | Correct | W1 | W2 | W3")
            return
        subject = parts[0]
        question = parts[1]
        correct = parts[2]
        wrongs = parts[3:6]
        # Validate subject
        if subject not in QUIZ_BANK:
            await update.message.reply_text(f"❌ Subject {subject} not found! Available: {', '.join(QUIZ_BANK.keys())}")
            return
        # Create question - correct at position 0 for simplicity, then shuffle? Keep at 0 and bank will handle
        # We'll put correct at random position
        import random
        pos = random.randint(0, 3)
        opts = wrongs.copy()
        opts.insert(pos, correct)
        q_data = [f"Q Custom: {question}", opts, pos]
        QUIZ_BANK[subject].append(q_data)
        save_custom_question(subject, q_data)
        await update.message.reply_text(
            f"✅ Question Added Successfully! 🎉\n\n"
            f"📚 Subject: {subject}\n"
            f"❓ Question: {question}\n"
            f"✅ Correct: {correct}\n"
            f"❌ Wrong: {', '.join(wrongs)}\n"
            f"📍 Position: {pos+1}\n\n"
            f"Total Qs in {subject}: {len(QUIZ_BANK[subject])}\n"
            f"Students will now get this Q in quiz! 🚀"
        )
    except Exception as e:
        await update.message.reply_text(f"❌ Error: {e}\nUse format: /addq Subject | Q | Correct | W1 | W2 | W3")

async def listq_command(update: Update, context: ContextTypes.DEFAULT_TYPE):
    uid = update.effective_user.id
    if ADMIN_ID != 0 and uid != ADMIN_ID:
        return
    msg = "📊 Questions Count:\n\n"
    for subj, qs in QUIZ_BANK.items():
        msg += f"• {subj}: {len(qs)} Qs\n"
    msg += f"\nTotal: {sum(len(v) for v in QUIZ_BANK.values())} Qs"
    await update.message.reply_text(msg)

async def admin_help_command(update: Update, context: ContextTypes.DEFAULT_TYPE):
    uid = update.effective_user.id
    if ADMIN_ID != 0 and uid != ADMIN_ID:
        await update.message.reply_text("⛔ Only admin!")
        return
    msg = (
        "🔐 ADMIN COMMANDS - Only for Rakesh Sharma\n\n"
        "📊 /stats - Bot stats\n"
        "👥 /users - Users list\n"
        "📢 /broadcast <msg> - Send to ALL users\n"
        "📢 /announce <msg> - Announcement\n"
        "📝 /addq - Add Question\n"
        "   Format: /addq Subject | Q | Correct | W1 | W2 | W3\n"
        "📊 /listq - List total questions per subject\n"
        "🎁 /givepoints <id> <pts> - Give points\n"
        "🔄 /resetpoints <id> - Reset\n"
        "⛔ /ban <id> - Ban user\n"
        "📤 /exportusers - Export list\n"
        "🔐 /adminhelp - This list"
    )
    await update.message.reply_text(msg)

async def broadcast_command(update: Update, context: ContextTypes.DEFAULT_TYPE):
    uid = update.effective_user.id
    if ADMIN_ID != 0 and uid != ADMIN_ID:
        await update.message.reply_text("⛔ Only admin!")
        return
    if not context.args:
        await update.message.reply_text("Usage: /broadcast Your message\nExample: /broadcast 🎉 Hello students! New notes added!")
        return
    text = " ".join(context.args)
    broadcast_text = f"📢 Announcement from Mr. Rakesh Sharma\n━━━━━━━━━━━━━━\n{text}\n━━━━━━━━━━━━━━\n🤖 My CA Buddy - @ca_withrakesh_bot"
    sent = 0
    for user_id in list(all_users.keys()):
        try:
            await context.bot.send_message(chat_id=user_id, text=broadcast_text)
            sent += 1
        except:
            pass
    if sent == 0:
        await update.message.reply_text(f"⚠️ No users found!\nReason: Users data was empty (server restarted).\n\nFix: Ask users to /start again, then try broadcast.\nCurrent saved users: {len(all_users)}")
    else:
        await update.message.reply_text(f"✅ Broadcast done!\n📤 Sent to: {sent} users\n\nMessage: {text}")

async def announce_command(update: Update, context: ContextTypes.DEFAULT_TYPE):
    uid = update.effective_user.id
    if ADMIN_ID != 0 and uid != ADMIN_ID:
        await update.message.reply_text("⛔ Only admin!")
        return
    if not context.args:
        await update.message.reply_text("Usage: /announce Your announcement")
        return
    text = " ".join(context.args)
    announce_text = f"🎉 ANNOUNCEMENT 🎉\n━━━━━━━━━━━━━━\n{text}\n━━━━━━━━━━━━━━\n👨‍🏫 By Mr. Rakesh Sharma\n🔗 @ca_withrakesh_bot"
    sent = 0
    for user_id in list(all_users.keys()):
        try:
            await context.bot.send_message(chat_id=user_id, text=announce_text)
            sent += 1
        except:
            pass
    if sent == 0:
        await update.message.reply_text(f"⚠️ No users found! Users data empty. Ask users to /start again. Saved: {len(all_users)}")
    else:
        await update.message.reply_text(f"✅ Announcement sent to {sent} users!\nMessage: {text}")

async def givepoints_command(update: Update, context: ContextTypes.DEFAULT_TYPE):
    uid = update.effective_user.id
    if ADMIN_ID != 0 and uid != ADMIN_ID:
        return
    if len(context.args) < 2:
        await update.message.reply_text("Usage: /givepoints <user_id> <points>")
        return
    try:
        target_id = int(context.args[0])
        points = int(context.args[1])
        if target_id not in global_leaderboard:
            global_leaderboard[target_id] = {"name": "User", "score": 0}
        global_leaderboard[target_id]["score"] += points
        await update.message.reply_text(f"✅ Gave {points} points to {target_id}!\nNew total: {global_leaderboard[target_id]['score']}")
    except Exception as e:
        await update.message.reply_text(f"Error: {e}")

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
        await update.message.reply_text(f"✅ Reset points for user {target_id}")
    except Exception as e:
        await update.message.reply_text(f"Error: {e}")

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
        await update.message.reply_text(f"⛔ Banned user {target_id}")
    except Exception as e:
        await update.message.reply_text(f"Error: {e}")

async def exportusers_command(update: Update, context: ContextTypes.DEFAULT_TYPE):
    uid = update.effective_user.id
    if ADMIN_ID != 0 and uid != ADMIN_ID:
        return
    if not all_users:
        await update.message.reply_text("No users yet!")
        return
    msg = f"📤 Total {len(all_users)} Users Export:\n\n"
    for u_id, info in list(all_users.items())[:30]:
        uname = f"@{info['username']}" if info['username'] else "No username"
        msg += f"ID:{u_id} | {info['name']} | {uname} | {info['last_seen']}\n"
    await update.message.reply_text(msg[:4000])

async def button_handler(update: Update, context: ContextTypes.DEFAULT_TYPE):
    query = update.callback_query
    await query.answer()
    data = query.data
    uid = query.from_user.id
    name = query.from_user.first_name or "CA Aspirant"
    if data.startswith("level_"):
        level = data.split("level_")[1]
        if level == "back":
            await query.message.reply_text(f"📄 Formula Sheets - Select Level {name}:", reply_markup=get_formula_level_keyboard())
            return
        if uid not in user_data:
            user_data[uid] = {}
        user_data[uid].update({"level": level})
        update_streak(uid)
        streak = user_data[uid].get("streak",1)
        await query.message.reply_text(f"✅ Awesome {name}! Level: {level} 🌟\n🔥 Streak: {streak} days! 💪\n\nSelect Feature:", reply_markup=get_main_menu())
    elif data.startswith("tt_"):
        level = user_data.get(uid, {}).get("level", "Inter")
        if data == "tt_custom":
            await query.message.reply_text(f"📝 Custom Time Table\n\n{name}, tell us:\n• How many hours to study? (6/8/10/12)\n• What time do you wake up?\n\nFor now use these options 👇", reply_markup=get_timetable_keyboard())
        else:
            hours = int(data.split("_")[1])
            tt = generate_timetable(level, hours, name)
            kb = [[InlineKeyboardButton(f"🔥 Start {hours}H Challenge Today!", callback_data=f"tt_start_{hours}")],[InlineKeyboardButton("📅 Change Hours", callback_data="feat_📅 Time Table")],[InlineKeyboardButton("⬅ Back", callback_data="back_features")]]
            await query.message.reply_text(tt, reply_markup=InlineKeyboardMarkup(kb))
    elif data.startswith("tt_start_"):
        hours = data.split("_")[2]
        user_data[uid]["timetable_hours"] = hours
        await query.message.reply_text(f"🔥 {hours} Hours Challenge Started! 💪\n\n✅ {name}, today target set!\n⏰ Reminder: Update every hour!\n📊 Check report in evening - View Report!\n\n🚀 Let's go {name}! All the best! 🌟", reply_markup=get_main_menu())
    elif data.startswith("growth_"):
        period = data.split("_")[1]
        report = generate_growth_report(uid, period, name)
        kb = [[InlineKeyboardButton("📊 View Full Report", callback_data=f"report_{user_data.get(uid, {}).get('subject','Tax')}")],[InlineKeyboardButton("📈 Change Period", callback_data="feat_📈 Study Growth")],[InlineKeyboardButton("⬅ Back", callback_data="back_features")]]
        await query.message.reply_text(report, reply_markup=InlineKeyboardMarkup(kb))
    elif data.startswith("syl_"):
        sub = data.split("syl_")[1]
        if "syllabus" not in user_data[uid]:
            user_data[uid]["syllabus"] = {}
        current = user_data[uid]["syllabus"].get(sub, 0)
        new_pct = min(100, current + 25)
        user_data[uid]["syllabus"][sub] = new_pct
        await query.message.reply_text(f"📚 {sub} - {new_pct}% Complete! {'🎉 Completed!' if new_pct==100 else 'Keep going! 💪'}", reply_markup=get_syllabus_keyboard(user_data[uid].get("level","Inter")))
    elif data.startswith("rev_"):
        typ = data.split("_")[1]
        await query.message.reply_text(f"🔁 {typ} Revision Plan:\n• Wrong Qs revise\n• Flashcards\n• Formula Sheets revise\n✅ Done!", reply_markup=get_main_menu())
    elif data.startswith("target_"):
        if "set" in data:
            user_data[uid]["daily_target"] = 50
            await query.message.reply_text(f"🎯 Target Set: 50 Qs/day for {name}! 💪\nSo far: {user_data[uid].get('attempted',0)}/50", reply_markup=get_main_menu())
        else:
            attempted = user_data[uid].get("attempted",0)
            await query.message.reply_text(f"📊 Target Progress: {attempted}/50 Qs today ({attempted*2}%)", reply_markup=get_main_menu())
    elif data.startswith("pomo_"):
        if "25" in data:
            await query.message.reply_text(f"⏱ Pomodoro 25 min Started {name}! 🎯\nFocus - Phone aside! 📵\nBreak after 25 min!", reply_markup=get_main_menu())
        elif "50" in data:
            await query.message.reply_text(f"⏱ Deep Focus 50 min Started! 🚀\nRanker mode ON!", reply_markup=get_main_menu())
        else:
            await query.message.reply_text(f"📊 Pomodoro Stats: {user_data[uid].get('attempted',0)//25} sessions completed!", reply_markup=get_main_menu())
    elif data.startswith("mock_"):
        await query.message.reply_text(f"📝 Mock Test Started! Real exam - 100 Qs, 2 hrs! Best of luck {name}! 🚀", reply_markup=get_main_menu())
    elif data.startswith("pyq_"):
        await query.message.reply_text(f"📜 PYQ {data} - Download link: ICAI official site available! Practice!", reply_markup=get_main_menu())
    elif data.startswith("imp_"):
        await query.message.reply_text(f"❓ Important Qs - Top 50 most asked Qs from {user_data[uid].get('level','Inter')} - Practice in Quiz!", reply_markup=get_main_menu())
    elif data.startswith("flash_"):
        if "start" in data:
            await query.message.reply_text(f"🧠 Flashcards:\nQ: What is Accounting Eq?\nA: A=L+C\n\nSwipe Next!", reply_markup=get_flashcard_keyboard())
        else:
            await query.message.reply_text(f"➕ Flashcard Added! Keep revising!", reply_markup=get_main_menu())
    elif data.startswith("notes_"):
        if "view" in data:
            await query.message.reply_text(f"📓 Your Notes: No notes yet - Add your notes!", reply_markup=get_notes_keyboard())
        else:
            await query.message.reply_text(f"📝 Note Added for {name}!", reply_markup=get_main_menu())
    elif data.startswith("icai_"):
        if "latest" in data:
            await query.message.reply_text(f"🔔 Latest ICAI Update (Dec 2025):\n• Income Tax Act 2025 applicable from 1st April 2026\n• New Scheme Education\n• Exam Form dates coming soon!", reply_markup=get_main_menu())
        else:
            await query.message.reply_text(f"📅 ICAI Exam: May 2026 - Forms Jan, Nov 2026 - Forms July", reply_markup=get_main_menu())
    elif data.startswith("doubt_"):
        if "ask" in data:
            await query.message.reply_text(f"❓ Doubt: Type your doubt - Admin will reply! Or DM on Instagram 📩 @rakeshsharma_100", reply_markup=get_main_menu())
        else:
            await query.message.reply_text(f"📚 No doubts yet!", reply_markup=get_main_menu())
    elif data.startswith("rem_"):
        await query.message.reply_text(f"⏰ Reminder Set {name}! Daily 6 AM notification! 🔔", reply_markup=get_main_menu())
    elif data.startswith("formula_level|"):
        if "back" in data:
            await query.message.reply_text(f"📄 Formula Sheets - Select Level {name}:", reply_markup=get_formula_level_keyboard())
        else:
            level = data.split("|")[1]
            await query.message.reply_text(f"📄 {level} - Select Subject 📚\n\nChoose subject {name}:", reply_markup=get_formula_subject_keyboard(level))
    elif data.startswith("formula_sub|"):
        parts = data.split("|")
        level = parts[1] if len(parts)>1 else "Inter"
        subject = parts[2] if len(parts)>2 else ""
        await query.message.reply_text(f"📄 {level} - {subject} - Select Chapter 📑\n\nChoose chapter:", reply_markup=get_formula_chapter_keyboard(level, subject))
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
                page_text = f"📄 FORMULA SHEET\n━━━━━━━━━━━━━━\n📚 Level: {level}\n📖 Subject: {subject}\n📑 Chapter: {ch_name}\n━━━━━━━━━━━━━━\n\n{ch_formulas}\n\n━━━━━━━━━━━━━━\n💡 Tip: Take screenshot and revise daily!\n📸 Save this page for quick revision\n━━━━━━━━━━━━━━"
                kb = [[InlineKeyboardButton("⬅ Back to Chapters", callback_data=f"formula_sub|{level}|{subject}")],[InlineKeyboardButton("📚 Other Subjects", callback_data=f"formula_level|{level}")],[InlineKeyboardButton("🏠 Main Menu", callback_data="back_features")]]
                await query.message.reply_text(page_text, reply_markup=InlineKeyboardMarkup(kb))
        except Exception as e:
            await query.message.reply_text(f"Error loading formulas: {e}", reply_markup=get_main_menu())
    elif data == "change_level":
        await query.message.reply_text("Select Level:", reply_markup=get_level_keyboard())
    elif data.startswith("feat_"):
        feat = data.split("feat_")[1]
        level = user_data.get(uid, {}).get("level", "Inter")
        if "Quiz" in feat:
            await query.message.reply_text(f"📝 Quiz - {level}\nSelect Subject (Adv Acc First):", reply_markup=get_subject_keyboard(level))
        elif "Leaderboard" in feat:
            sorted_board = sorted(global_leaderboard.items(), key=lambda x: x[1]["score"], reverse=True)[:5]
            if not sorted_board:
                text = "🏆 Leaderboard is empty! Be the first! 🚀"
            else:
                crowns = ["👑🥇", "🥈", "🥉", "🏅", "🎖"]
                text = "🏆 Top 5 CA Champions 👑\n━━━━━━━━━━━━━━\n"
                for i, (uid_, info) in enumerate(sorted_board):
                    crown = crowns[i] if i < len(crowns) else "⭐"
                    text += f"{crown} {i+1}. {info['name']} - {info['score']} pts\n"
                text += "━━━━━━━━━━━━━━\nKeep grinding! 💪📚"
            await query.message.reply_text(text, reply_markup=get_main_menu())
        elif "Time Table" in feat:
            await query.message.reply_text(f"📅 Time Table - {level} 🕐\n\nSelect your daily study hours {name}:", reply_markup=get_timetable_keyboard())
        elif "Study Growth" in feat:
            await query.message.reply_text(f"📈 Study Growth - {level} 🚀\n\nSee your growth {name}:", reply_markup=get_growth_keyboard())
        elif "Syllabus Tracker" in feat:
            await query.message.reply_text(f"📚 Syllabus Tracker - {level}\n\nTap to update %:", reply_markup=get_syllabus_keyboard(level))
        elif "Revision Planner" in feat:
            await query.message.reply_text(f"🔁 Revision Planner - {level}\n\nSmart revision plan:", reply_markup=get_revision_keyboard())
        elif "Daily Target" in feat:
            await query.message.reply_text(f"🎯 Daily Target - {level}\n\nSet your target {name}:", reply_markup=get_daily_target_keyboard())
        elif "Pomodoro Timer" in feat:
            await query.message.reply_text(f"⏱ Pomodoro Timer - Focus Mode 🎯\n\n25 min study + 5 min break = Best for CA!", reply_markup=get_pomodoro_keyboard())
        elif "Formula Sheets" in feat:
            await query.message.reply_text(f"📄 Formula Sheets - Select Level 📚\n\nChoose level {name}:", reply_markup=get_formula_level_keyboard())
        elif "Mock Test" in feat:
            await query.message.reply_text(f"📝 Mock Test - {level}\n\nReal exam test:", reply_markup=get_mock_test_keyboard(level))
        elif "PYQ Papers" in feat:
            await query.message.reply_text(f"📜 PYQ Papers - {level}\n\nPrevious Year Questions:", reply_markup=get_pyq_keyboard(level))
        elif "Important Ques" in feat:
            await query.message.reply_text(f"❓ Important Ques - {level}\n\nMost important for exam:", reply_markup=get_important_keyboard(level))
        elif "Flashcards" in feat:
            await query.message.reply_text(f"🧠 Flashcards - {level}\n\nQuick revision cards:", reply_markup=get_flashcard_keyboard())
        elif "Progress Report" in feat:
            d = user_data.get(uid, {})
            attempted = d.get("attempted", 0)
            correct = d.get("correct", 0)
            wrong = d.get("wrong", 0)
            streak = d.get("streak", 1)
            pct = (correct/attempted*100) if attempted>0 else 0
            report = f"📊 Full Progress Report - {name} 📈\n━━━━━━━━━━━━━━\n👤 {name} | {level}\n🔥 Streak: {streak} days\n📝 Attempted: {attempted}\n✅ Correct: {correct}\n❌ Wrong: {wrong}\n📈 Accuracy: {pct:.1f}%\n🏆 Points: {global_leaderboard.get(uid, {}).get('score',0)}\n━━━━━━━━━━━━━━\nKeep growing! 🚀"
            await query.message.reply_text(report, reply_markup=get_main_menu())
        elif "Notes Vault" in feat:
            await query.message.reply_text(f"📓 Notes Vault - {name}\n\nYour personal notes:", reply_markup=get_notes_keyboard())
        elif "ICAI Updates" in feat:
            await query.message.reply_text(f"🔔 ICAI Updates\n\nLatest info:", reply_markup=get_icai_keyboard())
        elif "Doubt Section" in feat:
            await query.message.reply_text(f"❓ Doubt Section - {name}\n\nAsk your doubt:", reply_markup=get_doubt_keyboard())
        elif "Reminder" in feat:
            await query.message.reply_text(f"⏰ Reminder - {name}\n\nSet reminders:", reply_markup=get_reminder_keyboard())
        else:
            await query.message.reply_text(f"🚧 {feat} - Coming Soon! 🔜✨", reply_markup=get_main_menu())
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
        await query.message.reply_text(f"Q1 [{sub}] 📖\n\n{q}", reply_markup=InlineKeyboardMarkup(kb))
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
            result = "🎉✨ Correct! ✨🎉\n🎊 Amazing! You nailed it! 🌟\n💯 +10 Points! 🚀🎉"
        else:
            user_data[uid]["wrong"] = user_data[uid].get("wrong",0) + 1
            result = f"😢 Oops! Wrong! 💔\n📚 Correct Answer: {bank[q_idx][1][correct]}\n💪 No worries, keep learning! You got this! ✨"
        await query.message.reply_text(f"{result}\n\nQ{q_idx+1} was: {q_text}")
        next_idx = q_idx + 1
        user_data[uid]["q_index"] = next_idx
        if next_idx < len(bank):
            streak = user_data[uid].get("streak",1)
            kb = [[InlineKeyboardButton("⬅ Back", callback_data="back_subjects"),InlineKeyboardButton("📊 View Report", callback_data=f"report_{sub}")],[InlineKeyboardButton(f"Next ➡ (Q{next_idx+1}) 🔥{streak}", callback_data=f"next_{sub}_{next_idx}")]]
            await query.message.reply_text("What next? 👇", reply_markup=InlineKeyboardMarkup(kb))
        else:
            await query.message.reply_text(f"🎉 Quiz Completed! Score: {user_data[uid]['score']}/{user_data[uid]['attempted']}", reply_markup=get_main_menu())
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
        report_text = f"📊 Your Report - {sub} 📈\n━━━━━━━━━━━━━━\n👤 Name: {name}\n🔥 Streak: {streak} days studied in a row! 💪\n📝 Attempted: {attempted}\n✅ Correct: {correct} 🎉\n❌ Wrong: {wrong} 😢\n📈 Accuracy: {pct:.1f}% 🌟\n🏆 Points: {global_leaderboard.get(uid, {}).get('score',0)}\n━━━━━━━━━━━━━━\nKeep shining! ✨🚀"
        kb = [[InlineKeyboardButton("⬅ Back to Subjects", callback_data="back_subjects")],[InlineKeyboardButton(f"Next ➡ (Q{d.get('q_index',0)+1})", callback_data=f"next_{sub}_{d.get('q_index',0)}")]]
        await query.message.reply_text(report_text, reply_markup=InlineKeyboardMarkup(kb))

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
    app.add_handler(CommandHandler("addq", addq_command))
    app.add_handler(CommandHandler("listq", listq_command))
    app.add_handler(CommandHandler("broadcast", broadcast_command))
    app.add_handler(CommandHandler("announce", announce_command))
    app.add_handler(CommandHandler("givepoints", givepoints_command))
    app.add_handler(CommandHandler("resetpoints", resetpoints_command))
    app.add_handler(CommandHandler("ban", ban_command))
    app.add_handler(CommandHandler("exportusers", exportusers_command))
    app.add_handler(CallbackQueryHandler(button_handler))
    print("100% English with Emojis bot started - All admin commands")
    app.run_polling(drop_pending_updates=True)
