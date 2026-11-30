from telegram import InlineKeyboardButton, InlineKeyboardMarkup, Update
from telegram.ext import ApplicationBuilder, CommandHandler, CallbackQueryHandler, ContextTypes

TOKEN = "8851535812:AAHxJSyUU4MCdQ223fTlsFVxExHhrdFWqvg"

questions = [
    {"q": "Q1. Accounting Standard 1 deals with?", "options": ["Disclosure of Accounting Policies", "Valuation of Inventories", "Cash Flow", "Revenue Recognition"], "ans": "Disclosure of Accounting Policies"},
    {"q": "Q2. Buyback of shares cannot exceed ___ of paid up capital?", "options": ["25%", "20%", "15%", "10%"], "ans": "25%"},
    {"q": "Q3. ESOP stands for?", "options": ["Employee Stock Option Plan", "Employee Stock Offer Price", "Equity Stock Option Plan", "None"], "ans": "Employee Stock Option Plan"},
    {"q": "Q4. Branch Account under Debtors System is?", "options": ["Nominal Account", "Real Account", "Personal Account", "None"], "ans": "Nominal Account"},
    {"q": "Q5. Departmental Accounting helps to know?", "options": ["Profit of each dept", "Total profit only", "Loss only", "None"], "ans": "Profit of each dept"},
    {"q": "Q6. AS-2 deals with?", "options": ["Valuation of Inventories", "Fixed Assets", "Revenue", "Cash Flow"], "ans": "Valuation of Inventories"},
    {"q": "Q7. Goodwill as per AS-14 is?", "options": ["Capital Reserve", "Asset", "Liability", "Expense"], "ans": "Asset"},
    {"q": "Q8. Investment Account is?", "options": ["Real Account", "Nominal", "Personal", "None"], "ans": "Real Account"},
    {"q": "Q9. Hire Purchase price includes?", "options": ["Cash Price + Interest", "Only Cash Price", "Only Interest", "None"], "ans": "Cash Price + Interest"},
    {"q": "Q10. Royalty is?", "options": ["Revenue Expense", "Capital", "Deferred", "None"], "ans": "Revenue Expense"},
    {"q": "Q11. Consignment stock is stock of?", "options": ["Consignor", "Consignee", "Both", "None"], "ans": "Consignor"},
    {"q": "Q12. Joint Venture is?", "options": ["Temporary Partnership", "Permanent", "Company", "None"], "ans": "Temporary Partnership"},
    {"q": "Q13. Amalgamation as per AS-14 can be in nature of?", "options": ["Merger and Purchase", "Only Merger", "Only Purchase", "None"], "ans": "Merger and Purchase"},
    {"q": "Q14. Bonus shares can be issued out of?", "options": ["Securities Premium", "Revaluation Reserve", "Both", "Only P&L"], "ans": "Securities Premium"},
    {"q": "Q15. Profit prior to incorporation is?", "options": ["Capital Profit", "Revenue Profit", "Both", "None"], "ans": "Capital Profit"},
    {"q": "Q16. Underwriting commission max for shares is?", "options": ["5%", "2.5%", "10%", "2%"], "ans": "5%"},
    {"q": "Q17. Debenture Redemption Reserve is required for?", "options": ["NCD only", "All Debentures", "Convertible", "None"], "ans": "NCD only"},
    {"q": "Q18. AS-11 deals with?", "options": ["Foreign Exchange", "Borrowing Cost", "Leases", "Revenue"], "ans": "Foreign Exchange"},
    {"q": "Q19. Liquidation - Preferential creditors include?", "options": ["Workmen dues", "Unsecured", "Secured", "None"], "ans": "Workmen dues"},
    {"q": "Q20. Stock and Debtors method of Branch is used when goods sent at?", "options": ["Invoice Price", "Cost Price", "Market Price", "None"], "ans": "Invoice Price"},
    {"q": "Q21. Inter-department transfer at profit is adjusted by?", "options": ["Stock Reserve", "Provision", "Reserve", "None"], "ans": "Stock Reserve"},
    {"q": "Q22. AS-16 deals with?", "options": ["Borrowing Cost", "Leases", "Intangible", "Fixed Assets"], "ans": "Borrowing Cost"},
    {"q": "Q23. Pre-acquisition dividend is deducted from?", "options": ["Cost of Investment", "P&L", "Goodwill", "None"], "ans": "Cost of Investment"},
    {"q": "Q24. Internal Reconstruction includes?", "options": ["Reduction of Capital", "Issue of Shares", "Both", "None"], "ans": "Reduction of Capital"},
    {"q": "Q25. Bank Reconciliation is prepared by?", "options": ["Bank", "Customer", "Both", "RBI"], "ans": "Customer"},
    {"q": "Q26. Company as per Companies Act 2013 is?", "options": ["Artificial Person", "Natural Person", "Both", "None"], "ans": "Artificial Person"},
    {"q": "Q27. MOA stands for?", "options": ["Memorandum of Association", "Memorandum of Agreement", "Main Object Articles", "None"], "ans": "Memorandum of Association"},
    {"q": "Q28. Minimum members in Private Company?", "options": ["2", "3", "7", "1"], "ans": "2"},
    {"q": "Q29. DIN stands for?", "options": ["Director Identification Number", "Direct Identification Number", "Director Identity Number", "None"], "ans": "Director Identification Number"},
    {"q": "Q30. AoA can be altered by?", "options": ["Special Resolution", "Ordinary Resolution", "Board Resolution", "None"], "ans": "Special Resolution"},
    {"q": "Q31. Prospectus must be filed with?", "options": ["ROC", "SEBI", "RBI", "NCLT"], "ans": "ROC"},
    {"q": "Q32. Shelf Prospectus validity?", "options": ["1 Year", "2 Years", "6 Months", "3 Months"], "ans": "1 Year"},
    {"q": "Q33. Red Herring Prospectus does not contain?", "options": ["Price", "Objects", "Company Details", "None"], "ans": "Price"},
    {"q": "Q34. Minimum paid up capital for OPC?", "options": ["No limit", "1 Lakh", "5 Lakh", "2 Lakh"], "ans": "No limit"},
    {"q": "Q35. Small Company paid up capital limit?", "options": ["4 Cr", "2 Cr", "10 Cr", "5 Cr"], "ans": "4 Cr"},
    {"q": "Q36. Charge to be registered within?", "options": ["30 Days", "60 Days", "90 Days", "15 Days"], "ans": "30 Days"},
    {"q": "Q37. Dividend must be declared within?", "options": ["30 Days of AGM", "60 Days", "90 Days", "45 Days"], "ans": "30 Days of AGM"},
    {"q": "Q38. Unpaid Dividend transferred to IEPF after?", "options": ["7 Years", "5 Years", "3 Years", "1 Year"], "ans": "7 Years"},
    {"q": "Q39. Board Meeting gap max?", "options": ["120 Days", "90 Days", "60 Days", "180 Days"], "ans": "120 Days"},
    {"q": "Q40. Quorum for Public Company AGM minimum?", "options": ["5 Members", "2 Members", "3 Members", "7 Members"], "ans": "5 Members"},
    {"q": "Q41. Proxy can be appointed by?", "options": ["Member", "Director", "Auditor", "ROC"], "ans": "Member"},
    {"q": "Q42. CSR applicable if Turnover exceeds?", "options": ["1000 Cr", "500 Cr", "100 Cr", "2000 Cr"], "ans": "1000 Cr"},
    {"q": "Q43. Auditor appointed in AGM for?", "options": ["5 Years", "1 Year", "3 Years", "10 Years"], "ans": "5 Years"},
    {"q": "Q44. NCLT stands for?", "options": ["National Company Law Tribunal", "National Corporate Law Tribunal", "National Company Legal Tribunal", "None"], "ans": "National Company Law Tribunal"},
    {"q": "Q45. Insider Trading regulated by?", "options": ["SEBI", "RBI", "ROC", "NCLT"], "ans": "SEBI"},
    {"q": "Q46. Debenture Trustee is mandatory if debentures >", "options": ["500", "100", "200", "1000"], "ans": "500"},
    {"q": "Q47. Voting by poll demanded by at least?", "options": ["5 Members", "2 Members", "10 Members", "1 Member"], "ans": "5 Members"},
    {"q": "Q48. Annual Return filed in form?", "options": ["MGT-7", "AOC-4", "MGT-8", "ADT-1"], "ans": "MGT-7"},
    {"q": "Q49. KMP includes?", "options": ["CFO", "Manager", "Director", "All"], "ans": "CFO"},
    {"q": "Q50. Independent Director max tenure?", "options": ["10 Years (2 terms)", "5 Years", "15 Years", "Unlimited"], "ans": "10 Years (2 terms)"},
    {"q": "Q51. Income Tax Act enacted in?", "options": ["1961", "1962", "1956", "1932"], "ans": "1961"},
    {"q": "Q52. Previous Year means?", "options": ["Year in which income earned", "Assessment Year", "Financial Year", "Calendar Year"], "ans": "Year in which income earned"},
    {"q": "Q53. Residential Status determined u/s?", "options": ["Sec 6", "Sec 2", "Sec 10", "Sec 5"], "ans": "Sec 6"},
    {"q": "Q54. Basic Exemption for Individual below 60?", "options": ["3 Lakh New Regime", "2.5 Lakh Old", "5 Lakh", "4 Lakh"], "ans": "3 Lakh New Regime"},
    {"q": "Q55. Agricultural Income is?", "options": ["Exempt u/s 10(1)", "Taxable", "Partially Taxable", "None"], "ans": "Exempt u/s 10(1)"},
    {"q": "Q56. HRA exemption u/s?", "options": ["10(13A)", "10(14)", "10(13)", "80GG"], "ans": "10(13A)"},
    {"q": "Q57. Standard Deduction for Salary is?", "options": ["50000", "40000", "75000 New Regime", "50000"], "ans": "50000"},
    {"q": "Q58. Gratuity exemption limit?", "options": ["20 Lakh", "10 Lakh", "25 Lakh", "30 Lakh"], "ans": "20 Lakh"},
    {"q": "Q59. Leave Encashment exemption for Govt?", "options": ["Fully Exempt", "10 Lakh", "3 Lakh", "None"], "ans": "Fully Exempt"},
    {"q": "Q60. Pension is taxable under?", "options": ["Salary", "Other Sources", "PGBP", "House Property"], "ans": "Salary"},
    {"q": "Q61. House Property Income - Municipal Tax deduction allowed if?", "options": ["Paid by Owner", "Due", "Both", "None"], "ans": "Paid by Owner"},
    {"q": "Q62. 30% Standard Deduction u/s 24 for?", "options": ["Let Out Property", "Self Occupied", "Both", "None"], "ans": "Let Out Property"},
    {"q": "Q63. Business Income - Depreciation u/s?", "options": ["32", "35", "28", "30"], "ans": "32"},
    {"q": "Q64. Additional Depreciation for new machinery is?", "options": ["20%", "15%", "10%", "30%"], "ans": "20%"},
    {"q": "Q65. Section 44AD turnover limit?", "options": ["2 Cr", "1 Cr", "3 Cr", "5 Cr"], "ans": "2 Cr"},
    {"q": "Q66. Capital Gain - Short Term for shares if held <", "options": ["12 Months", "24 Months", "36 Months", "6 Months"], "ans": "12 Months"},
    {"q": "Q67. LTCG on Listed Shares taxable @?", "options": ["10% above 1.25L", "20%", "15%", "12.5%"], "ans": "10% above 1.25L"},
    {"q": "Q68. STCG on Shares u/s 111A is?", "options": ["20%", "15%", "10%", "30%"], "ans": "20%"},
    {"q": "Q69. Deduction u/s 80C limit?", "options": ["1.5 Lakh", "2 Lakh", "1 Lakh", "2.5 Lakh"], "ans": "1.5 Lakh"},
    {"q": "Q70. 80D - Mediclaim for Senior Citizen?", "options": ["50000", "25000", "75000", "1 Lakh"], "ans": "50000"},
    {"q": "Q71. TDS on Salary u/s?", "options": ["192", "194J", "194C", "194I"], "ans": "192"},
    {"q": "Q72. GST - Standard Rate?", "options": ["18%", "12%", "5%", "28%"], "ans": "18%"},
    {"q": "Q73. GST Registration threshold for Services?", "options": ["20 Lakh", "40 Lakh", "10 Lakh", "50 Lakh"], "ans": "20 Lakh"},
    {"q": "Q74. Input Tax Credit can be availed if?", "options": ["Tax Invoice + Goods Received", "Only Invoice", "Only Payment", "None"], "ans": "Tax Invoice + Goods Received"},
    {"q": "Q75. Due Date of GSTR-3B?", "options": ["20th of Next Month", "11th", "15th", "30th"], "ans": "20th of Next Month"},
    {"q": "Q76. Cost Accounting is part of?", "options": ["Management Accounting", "Financial Accounting", "Both", "None"], "ans": "Management Accounting"},
    {"q": "Q77. Variable Cost per unit?", "options": ["Constant", "Increases", "Decreases", "Fluctuates"], "ans": "Constant"},
    {"q": "Q78. Fixed Cost per unit with production increase?", "options": ["Decreases", "Increases", "Constant", "None"], "ans": "Decreases"},
    {"q": "Q79. Prime Cost =?", "options": ["Direct Material + Direct Labour + Direct Exp", "Material + Labour", "Material + Overhead", "None"], "ans": "Direct Material + Direct Labour + Direct Exp"},
    {"q": "Q80. Works Cost = Prime Cost +?", "options": ["Factory Overhead", "Office Overhead", "Selling Overhead", "None"], "ans": "Factory Overhead"},
    {"q": "Q81. EOQ formula =?", "options": ["√2AB/C", "√AB/C", "√2AC/B", "None"], "ans": "√2AB/C"},
    {"q": "Q82. Bin Card is maintained by?", "options": ["Storekeeper", "Cost Dept", "Purchase Dept", "Accounts"], "ans": "Storekeeper"},
    {"q": "Q83. Reorder Level =?", "options": ["Max Usage * Max Lead Time", "Min Usage * Min Time", "Average", "None"], "ans": "Max Usage * Max Lead Time"},
    {"q": "Q84. Labour Turnover measured by?", "options": ["Separation Method", "Flux Method", "Both", "None"], "ans": "Both"},
    {"q": "Q85. Idle Time is?", "options": ["Abnormal if avoidable", "Always Normal", "Always Abnormal", "None"], "ans": "Abnormal if avoidable"},
    {"q": "Q86. Overtime Premium is?", "options": ["Indirect Labour", "Direct Labour", "Both", "None"], "ans": "Indirect Labour"},
    {"q": "Q87. Machine Hour Rate is method of?", "options": ["Absorption of Overheads", "Valuation", "Both", "None"], "ans": "Absorption of Overheads"},
    {"q": "Q88. Under-absorption of overhead means?", "options": ["Actual > Absorbed", "Actual < Absorbed", "Equal", "None"], "ans": "Actual > Absorbed"},
    {"q": "Q89. Job Costing is used in?", "options": ["Printing Press", "Chemical Industry", "Oil Refinery", "Sugar"], "ans": "Printing Press"},
    {"q": "Q90. Process Costing is used in?", "options": ["Oil Refinery", "Construction", "Printing", "Furniture"], "ans": "Oil Refinery"},
    {"q": "Q91. Equivalent Production is used in?", "options": ["Process Costing", "Job Costing", "Batch Costing", "None"], "ans": "Process Costing"},
    {"q": "Q92. Normal Loss is?", "options": ["Part of Cost", "Abnormal", "Not Part", "None"], "ans": "Part of Cost"},
    {"q": "Q93. Abnormal Gain is credited to?", "options": ["P&L", "Costing P&L", "Process A/c", "None"], "ans": "Costing P&L"},
    {"q": "Q94. Contract Costing - Notional Profit =?", "options": ["Value of Work Certified - Cost", "Total Profit", "Cash Received", "None"], "ans": "Value of Work Certified - Cost"},
    {"q": "Q95. Retention Money is?", "options": ["Part of Contract Price Held", "Advance", "Profit", "None"], "ans": "Part of Contract Price Held"},
    {"q": "Q96. Service Costing used for?", "options": ["Transport", "Job", "Process", "Contract"], "ans": "Transport"},
    {"q": "Q97. Marginal Costing =?", "options": ["Variable Costing", "Absorption", "Both", "None"], "ans": "Variable Costing"},
    {"q": "Q98. Break Even Point =?", "options": ["Fixed Cost / Contribution per unit", "Fixed / P/V Ratio", "Both", "None"], "ans": "Fixed Cost / Contribution per unit"},
    {"q": "Q99. P/V Ratio =?", "options": ["Contribution / Sales", "Profit / Sales", "Fixed / Sales", "None"], "ans": "Contribution / Sales"},
    {"q": "Q100. Margin of Safety =?", "options": ["Actual Sales - BEP Sales", "Profit / P/V", "Both", "None"], "ans": "Actual Sales - BEP Sales"},
]

async def start(update: Update, context: ContextTypes.DEFAULT_TYPE):
    context.user_data["score"] = 0
    context.user_data["current"] = 0
    keyboard = [[InlineKeyboardButton("📝 CA Inter 100 Quiz Start", callback_data="quiz_0")]]
    await update.message.reply_text(f"CA Inter - 100 MCQs Ready!\nTotal {len(questions)} Questions.\n\nAccounts(25) + Law(25) + Tax(25) + Costing(25)\nReady ho?", reply_markup=InlineKeyboardMarkup(keyboard))

async def handle_quiz(update: Update, context: ContextTypes.DEFAULT_TYPE):
    query = update.callback_query
    await query.answer()
    data = query.data
    if data.startswith("quiz_"):
        idx = int(data.split("_")[1])
        if idx >= len(questions):
            score = context.user_data.get("score",0)
            await query.edit_message_text(f"🎉 Quiz Khatam!\n\nTumhara Score: {score}/{len(questions)}\n\nDubara khelne ke liye /start bhejo")
            return
        context.user_data["current"] = idx
        q = questions[idx]
        keyboard = []
        for opt in q["options"]:
            keyboard.append([InlineKeyboardButton(opt, callback_data=f"ans_{idx}_{opt}")])
        await query.edit_message_text(f"{q['q']}\n\n({idx+1}/{len(questions)})", reply_markup=InlineKeyboardMarkup(keyboard))
    elif data.startswith("ans_"):
        parts = data.split("_", 2)
        idx = int(parts[1])
        selected = parts[2]
        q = questions[idx]
        correct = q["ans"]
        if selected == correct:
            context.user_data["score"] = context.user_data.get("score",0)+1
            txt = f"✅ Sahi!\n\n{q['q']}\nSahi Jawab: {correct}"
        else:
            txt = f"❌ Galat!\n\n{q['q']}\nTumne chuna: {selected}\nSahi hai: {correct}"
        keyboard = [[InlineKeyboardButton("Next Question >>", callback_data=f"quiz_{idx+1}")]]
        await query.edit_message_text(txt, reply_markup=InlineKeyboardMarkup(keyboard))

app = ApplicationBuilder().token(TOKEN).build()
app.add_handler(CommandHandler("start", start))
app.add_handler(CallbackQueryHandler(handle_quiz))
print(f"CA Inter Bot Started with {len(questions)} Questions")
print("Bot chal raha hai... Is window ko band mat karo")
app.run_polling()