from telegram import InlineKeyboardButton, InlineKeyboardMarkup
async def handle_timetable(q, context):
    kb = [[InlineKeyboardButton("6 Hours Plan", callback_data="main")],[InlineKeyboardButton("8 Hours Plan", callback_data="main")],[InlineKeyboardButton("10 Hours Plan", callback_data="main")],[InlineKeyboardButton("⬅️ Back", callback_data="main")]]
    await q.edit_message_text("📅 *Time Table*\nAapka plan yaha hai.", reply_markup=InlineKeyboardMarkup(kb))
