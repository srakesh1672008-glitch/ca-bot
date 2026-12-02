# -*- coding: utf-8 -*-
"""
CA Buddy Bot — single-file Telegram bot
Runtime: Python 3.10+
Dependency: python-telegram-bot==20.7

IMPORTANT DATA NOTES
--------------------
* Existing bot_data.json is loaded and migrated without intentionally clearing
  existing users, leaderboard entries, wrong questions, syllabus progress, or notes.
* The supplied chapter counts total 213, not 127. The syllabus below follows the
  chapter counts exactly and uses neutral chapter labels where chapter names were
  not supplied.
* Quiz and doubt fallback content is illustrative/generated. Import verified ICAI
  question and answer datasets for authoritative educational content.
* No reminder feature is implemented.
"""

import os
import json
import time
import math
import random
import hashlib
import logging
import threading
from datetime import datetime, date, timedelta
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple

from telegram import (
    Update,
    InlineKeyboardButton,
    InlineKeyboardMarkup,
)
from telegram.constants import ParseMode
from telegram.ext import (
    Application,
    CallbackQueryHandler,
    CommandHandler,
    ContextTypes,
    MessageHandler,
    filters,
)

# ---------------------------------------------------------------------------
# Configuration
# ---------------------------------------------------------------------------

TOKEN = os.getenv("BOT_TOKEN") or os.getenv("TOKEN") or "YOUR_BOT_TOKEN_HERE"
DATA_FILE = Path(os.getenv("DATA_FILE", "bot_data.json"))
QUESTION_FILE = Path(os.getenv("QUESTION_FILE", "questions.json"))
DOUBT_FILE = Path(os.getenv("DOUBT_FILE", "doubts.json"))
PORT = int(os.getenv("PORT", "10000"))

logging.basicConfig(
    level=os.getenv("LOG_LEVEL", "INFO"),
    format="%(asctime)s | %(levelname)s | %(name)s | %(message)s",
)
logger = logging.getLogger("ca_buddy_bot")

INSTAGRAM_URL = (
    "https://www.instagram.com/rakeshsharma_100"
    "?lqvp=MTNqam80OXV0cmp2MA=="
)

LEVELS = ("Foundation", "Inter", "Final")

# The chapter totals below sum to 213. This follows the individual counts
# specified in the request, rather than the contradictory TOTAL_CHAPTERS=127.
SYLLABUS_2026 = {
    "Foundation": {
        "Accounting": [f"Chapter {i}" for i in range(1, 11)],
        "Business Law": [f"Chapter {i}" for i in range(1, 11)],
        "Quantitative Aptitude": [f"Chapter {i}" for i in range(1, 14)],
        "Business Economics": [f"Chapter {i}" for i in range(1, 11)],
    },
    "Inter": {
        "Advanced Accounting": [f"Chapter {i}" for i in range(1, 11)],
        "Corporate Laws": [f"Chapter {i}" for i in range(1, 16)],
        "Taxation": [f"Chapter {i}" for i in range(1, 22)],
        "Costing": [f"Chapter {i}" for i in range(1, 16)],
        "Auditing": [f"Chapter {i}" for i in range(1, 15)],
        "FM-SM": [f"Chapter {i}" for i in range(1, 15)],
    },
    "Final": {
        "Financial Reporting": [f"Chapter {i}" for i in range(1, 11)],
        "AFM": [f"Chapter {i}" for i in range(1, 14)],
        "Advanced Auditing": [f"Chapter {i}" for i in range(1, 18)],
        "Direct Tax": [f"Chapter {i}" for i in range(1, 17)],
        "Indirect Tax": [f"Chapter {i}" for i in range(1, 20)],
        "IBS": [f"Chapter {i}" for i in range(1, 7)],
    },
}
TOTAL_CHAPTERS = sum(
    len(chapters)
    for level_data in SYLLABUS_2026.values()
    for chapters in level_data.values()
)
TOTAL_FORMULAS = TOTAL_CHAPTERS * 50

# ---------------------------------------------------------------------------
# Render health-check server
# ---------------------------------------------------------------------------

class HealthHandler(BaseHTTPRequestHandler):
    """Minimal HTTP endpoint so Render detects an open listening port."""

    def do_GET(self):
        body = b"CA Buddy Bot is running."
        self.send_response(200)
        self.send_header("Content-Type", "text/plain; charset=utf-8")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def log_message(self, fmt, *args):
        logger.debug("HTTP health check: " + fmt, *args)


def start_health_server():
    """Start the health server at import time, as required for Render."""
    try:
        server = ThreadingHTTPServer(("0.0.0.0", PORT), HealthHandler)
        thread = threading.Thread(
            target=server.serve_forever,
            name="render-health-server",
            daemon=True,
        )
        thread.start()
        logger.info("Health server listening on 0.0.0.0:%s", PORT)
        return server
    except OSError as exc:
        logger.exception("Could not bind health server on PORT=%s: %s", PORT, exc)
        return None


HEALTH_SERVER = start_health_server()

# ---------------------------------------------------------------------------
# Persistent data and safe migration
# ---------------------------------------------------------------------------

DEFAULT_DATA = {
    "users": {},
    "leaderboard": {},
    "wrong_qs": {},
    "syllabus_done": {},
    "notes": {},
}


def load_data() -> Dict[str, Any]:
    """Load existing data and add missing top-level keys without wiping data."""
    if not DATA_FILE.exists():
        return json.loads(json.dumps(DEFAULT_DATA))
    try:
        with DATA_FILE.open("r", encoding="utf-8") as handle:
            data = json.load(handle)
        if not isinstance(data, dict):
            raise ValueError("Root JSON value must be an object")
        for key, default in DEFAULT_DATA.items():
            if key not in data or not isinstance(data[key], dict):
                data[key] = json.loads(json.dumps(default))
        return data
    except Exception:
        logger.exception("Could not read %s; preserving a backup if possible", DATA_FILE)
        backup = DATA_FILE.with_suffix(".corrupt.json")
        try:
            DATA_FILE.replace(backup)
            logger.error("Moved unreadable data file to %s", backup)
        except OSError:
            pass
        return json.loads(json.dumps(DEFAULT_DATA))


DATA = load_data()
DATA_LOCK = threading.RLock()


def save_data() -> None:
    """Atomic JSON write to reduce the chance of corrupting user progress."""
    with DATA_LOCK:
        temp = DATA_FILE.with_suffix(".tmp")
        with temp.open("w", encoding="utf-8") as handle:
            json.dump(DATA, handle, ensure_ascii=False, indent=2)
            handle.flush()
            os.fsync(handle.fileno())
        temp.replace(DATA_FILE)


def ensure_user(user_id: int, name: str) -> Dict[str, Any]:
    uid = str(user_id)
    with DATA_LOCK:
        user = DATA["users"].setdefault(uid, {})
        user.setdefault("name", name or "CA Student")
        user.setdefault("points", 0)
        user.setdefault("streak", 0)
        user.setdefault("attempted", 0)
        user.setdefault("correct", 0)
        user.setdefault("daily_target", 50)
        user.setdefault("daily_attempted", 0)
        user.setdefault("daily_date", date.today().isoformat())
        user.setdefault("level", "Inter")
        user.setdefault("subject", "Advanced Accounting")
        user.setdefault("history", [])
        user.setdefault("pomodoro_sessions", 0)
        user.setdefault("pomodoro_minutes", 0)
        user.setdefault("flash_idx", 0)
        user.setdefault("important_flashcards", [])
        user.setdefault("created_at", datetime.now().isoformat(timespec="seconds"))
        DATA["leaderboard"].setdefault(uid, {
            "name": user["name"],
            "points": user["points"],
            "attempted": user["attempted"],
            "correct": user["correct"],
        })
    return user


def sync_leaderboard(uid: str) -> None:
    user = DATA["users"].get(uid, {})
    DATA["leaderboard"][uid] = {
        "name": user.get("name", "CA Student"),
        "points": int(user.get("points", 0)),
        "attempted": int(user.get("attempted", 0)),
        "correct": int(user.get("correct", 0)),
    }


def reset_daily_if_needed(user: Dict[str, Any]) -> None:
    today = date.today().isoformat()
    if user.get("daily_date") != today:
        user["daily_date"] = today
        user["daily_attempted"] = 0
        user["daily_correct"] = 0


# ---------------------------------------------------------------------------
# Keyboard helpers and main menu
# ---------------------------------------------------------------------------

def button(text: str, callback: str) -> InlineKeyboardButton:
    return InlineKeyboardButton(text, callback_data=callback)


def back_keyboard() -> InlineKeyboardMarkup:
    return InlineKeyboardMarkup([[button("⬅️ Back to Menu", "menu")]])


def main_menu_keyboard() -> InlineKeyboardMarkup:
    rows = [
        [button("📝 Quiz Master", "quiz"), button("⏰ Time Table", "timetable")],
        [button("📈 Study Growth", "growth"), button("📚 Syllabus Tracker", "syllabus")],
        [button("🔄 Revision Planner", "revision"), button("🎯 Daily Target", "target")],
        [button("🍅 Pomodoro Timer", "pomodoro"), button("📐 Formula Sheets", "formula")],
        [button("📝 Mock Test (Under Dev)", "mock"), button("📄 PYQ Papers (Under Dev)", "pyq")],
        [button("❓ Important Ques (Under Dev)", "important"), button("🃏 Flashcards", "flash")],
        [button("📊 Progress Report", "report"), button("🏆 Leaderboard", "leaderboard")],
        [button("📂 Notes Vault", "notes"), button("📢 ICAI Updates", "icai")],
        [button("🤖 Doubt Section", "doubt"), button("📞 Contact Me", "contact")],
    ]
    return InlineKeyboardMarkup(rows)


def level_keyboard(prefix: str) -> InlineKeyboardMarkup:
    return InlineKeyboardMarkup([
        [button(f"📘 {level}", f"{prefix}_level:{level}")]
        for level in LEVELS
    ] + [[button("⬅️ Back", "menu")]])


def subject_keyboard(level: str, prefix: str) -> InlineKeyboardMarkup:
    rows = []
    subjects = list(SYLLABUS_2026[level].keys())
    for start in range(0, len(subjects), 2):
        rows.append([
            button(f"📖 {subject}", f"{prefix}_subject:{level}:{subject}")
            for subject in subjects[start:start + 2]
        ])
    rows.append([button("⬅️ Back", prefix)])
    return InlineKeyboardMarkup(rows)


async def safe_edit(query, text: str, reply_markup=None):
    try:
        await query.edit_message_text(
            text,
            reply_markup=reply_markup,
            parse_mode=ParseMode.HTML,
            disable_web_page_preview=True,
        )
    except Exception as exc:
        logger.debug("Edit failed; sending new message: %s", exc)
        await query.message.reply_text(
            text,
            reply_markup=reply_markup,
            parse_mode=ParseMode.HTML,
            disable_web_page_preview=True,
        )


# ---------------------------------------------------------------------------
# Question bank: load verified data when supplied; otherwise small demo bank
# ---------------------------------------------------------------------------

DEMO_QUESTIONS = [
    {
        "id": "demo-001",
        "level": "Inter",
        "subject": "Advanced Accounting",
        "question": "Which accounting standard deals with cash flow statements?",
        "options": {
            "A": "AS 2",
            "B": "AS 3",
            "C": "AS 10",
            "D": "AS 16",
        },
        "answer": "B",
        "explanation": "AS 3 deals with Cash Flow Statements.",
    },
    {
        "id": "demo-002",
        "level": "Inter",
        "subject": "Taxation",
        "question": "Input tax credit is primarily governed by which GST law section?",
        "options": {
            "A": "Section 16",
            "B": "Section 9",
            "C": "Section 22",
            "D": "Section 35",
        },
        "answer": "A",
        "explanation": "CGST Act Section 16 contains eligibility and conditions for ITC.",
    },
    {
        "id": "demo-003",
        "level": "Foundation",
        "subject": "Accounting",
        "question": "Which concept assumes the business will continue operating?",
        "options": {
            "A": "Matching",
            "B": "Going concern",
            "C": "Prudence",
            "D": "Consistency",
        },
        "answer": "B",
        "explanation": "The going concern assumption presumes continuing operations.",
    },
    {
        "id": "demo-004",
        "level": "Final",
        "subject": "Financial Reporting",
        "question": "Ind AS 110 primarily deals with which subject?",
        "options": {
            "A": "Consolidated Financial Statements",
            "B": "Leases",
            "C": "Revenue",
            "D": "Financial Instruments",
        },
        "answer": "A",
        "explanation": "Ind AS 110 sets principles for consolidated financial statements.",
    },
]


def load_questions() -> List[Dict[str, Any]]:
    if QUESTION_FILE.exists():
        try:
            with QUESTION_FILE.open("r", encoding="utf-8") as handle:
                raw = json.load(handle)
            if isinstance(raw, list) and raw:
                valid = [
                    item for item in raw
                    if all(key in item for key in ("question", "options", "answer"))
                ]
                if valid:
                    logger.info("Loaded %s questions from %s", len(valid), QUESTION_FILE)
                    return valid
        except Exception:
            logger.exception("Question dataset could not be loaded")
    logger.warning("Using demo question bank; no 21k verified dataset was supplied.")
    return DEMO_QUESTIONS


QUESTIONS = load_questions()


def get_filtered_questions(level: str, subject: Optional[str] = None) -> List[Dict[str, Any]]:
    items = [q for q in QUESTIONS if q.get("level") == level]
    if subject:
        items = [q for q in items if q.get("subject") == subject]
    return items


def choose_question(user: Dict[str, Any], context: ContextTypes.DEFAULT_TYPE):
    level = user.get("level", "Inter")
    subject = user.get("subject")
    candidates = get_filtered_questions(level, subject)
    if not candidates:
        candidates = get_filtered_questions(level)
    if not candidates:
        candidates = QUESTIONS
    if not candidates:
        return None
    question = random.choice(candidates)
    context.user_data["current_question"] = question
    context.user_data["question_answered"] = False
    return question


def question_keyboard(question: Dict[str, Any]) -> InlineKeyboardMarkup:
    rows = []
    options = question.get("options", {})
    for key in ("A", "B", "C", "D"):
        if key in options:
            rows.append([button(f"{key}. {options[key]}", f"answer:{key}")])
    rows.append([button("📊 View Report", "report"), button("🏠 Menu", "menu")])
    return InlineKeyboardMarkup(rows)


async def send_question(update_or_query, user, context, question_number: int = 1):
    question = choose_question(user, context)
    if not question:
        text = "⚠️ No questions are available for this filter. Import questions.json."
        if hasattr(update_or_query, "message") and update_or_query.message:
            await update_or_query.message.reply_text(text)
        else:
            await update_or_query.edit_message_text(text)
        return
    subject = question.get("subject", user.get("subject", "CA"))
    text = (
        f"📝 <b>Q{question_number} [{subject}]</b> ❓\n\n"
        f"{question['question']}\n\n"
        f"Choose the correct option:"
    )
    if hasattr(update_or_query, "message") and update_or_query.message:
        await update_or_query.message.reply_text(
            text, reply_markup=question_keyboard(question), parse_mode=ParseMode.HTML
        )
    else:
        await update_or_query.edit_message_text(
            text, reply_markup=question_keyboard(question), parse_mode=ParseMode.HTML
        )


# ---------------------------------------------------------------------------
# Analytics helpers
# ---------------------------------------------------------------------------

def accuracy(user: Dict[str, Any]) -> float:
    attempted = int(user.get("attempted", 0))
    correct = int(user.get("correct", 0))
    return round((correct / attempted) * 100, 1) if attempted else 0.0


def last_seven_days(user: Dict[str, Any]) -> List[Tuple[str, int]]:
    today = date.today()
    history = user.get("history", [])
    output = []
    for offset in range(6, -1, -1):
        day = today - timedelta(days=offset)
        count = sum(
            1 for item in history
            if item.get("date") == day.isoformat()
        )
        output.append((day.strftime("%a"), count))
    return output


def subject_stats(user: Dict[str, Any]) -> Dict[str, Tuple[int, int]]:
    stats = {}
    for item in user.get("history", []):
        subject = item.get("subject", "Other")
        attempted, correct = stats.get(subject, (0, 0))
        stats[subject] = (attempted + 1, correct + int(item.get("correct", False)))
    return stats


def weak_subject(user: Dict[str, Any]) -> Optional[str]:
    stats = subject_stats(user)
    candidates = [
        (correct / attempted, subject)
        for subject, (attempted, correct) in stats.items()
        if attempted >= 3
    ]
    return min(candidates)[1] if candidates else None


def growth_text(user: Dict[str, Any]) -> str:
    daily = last_seven_days(user)
    lines = ["📈 <b>Last 7 Days — Questions Attempted</b>"]
    lines.extend(f"{day}: {count} Qs" for day, count in daily)
    stats = subject_stats(user)
    lines.append("\n📚 <b>Subject-wise performance</b>")
    if not stats:
        lines.append("Start quizzes to build subject-wise statistics.")
    else:
        for subject, (attempted, correct) in sorted(stats.items()):
            pct = round(correct / attempted * 100) if attempted else 0
            label = "Needs more focus" if pct < 50 else "Building well"
            lines.append(f"• {subject}: {pct}% — {label} ({attempted} Qs)")
    weak = weak_subject(user)
    if weak:
        lines.append(f"\n⚠️ Weak area: <b>{weak}</b>")
        lines.append(f"Recommendation: Focus 2 extra hours on {weak} daily.")
    target = max(50, min(100, int(user.get("daily_target", 50))))
    lines.append(f"\n🎯 Suggested daily target: {target} Qs")
    return "\n".join(lines)


# ---------------------------------------------------------------------------
# Feature screens
# ---------------------------------------------------------------------------

async def show_menu(target, user):
    name = user.get("name", "CA Student")
    text = (
        f"🎓 <b>Welcome to CA Buddy Bot!</b>\n"
        f"Hello {name}!\n"
        "Your Ultimate CA Study Companion!\n\n"
        "17 Powerful Features Active!\n"
        "📝 Quiz | ⏰ Time Table | 📈 Growth | 📚 Syllabus\n"
        "🔄 Revision | 🎯 Target | 🍅 Pomodoro | 📐 Formulas\n"
        "📝 Mock (Under Dev) | 📄 PYQ (Under Dev) | ❓ Important (Under Dev)\n"
        "🃏 Flashcards | 📊 Progress | 🏆 Leaderboard\n"
        "📂 Notes | 📢 ICAI | 🤖 Doubts | 📞 Contact\n\n"
        "Let's crack CA together! You can do it! 💪\n"
        "Choose your power:"
    )
    if hasattr(target, "edit_message_text"):
        await safe_edit(target, text, main_menu_keyboard())
    else:
        await target.reply_text(
            text, reply_markup=main_menu_keyboard(), parse_mode=ParseMode.HTML
        )


async def show_timetable(target, user):
    schedules = {
        "6H": (
            "6 AM - 8 AM: Advanced Accounting\n"
            "8 AM - 10 AM: Law\n"
            "10 AM - 10:30 AM: Break\n"
            "10:30 AM - 12:30 PM: Taxation\n"
            "12:30 PM - 2 PM: Lunch\n"
            "2 PM - 4 PM: Costing\n"
            "Evening Revision: 1 Hour"
        ),
        "8H": (
            "5:30 AM - 7:30 AM: Advanced Accounting\n"
            "7:30 AM - 9:30 AM: Law\n"
            "10 AM - 12 PM: Tax\n"
            "12 PM - 1:30 PM: Lunch\n"
            "1:30 PM - 3:30 PM: Costing + Audit\n"
            "3:30 PM - 5:30 PM: FM-SM + Revision"
        ),
        "10H": (
            "5 AM - 7 AM: Advanced Accounting Marathon\n"
            "7 AM - 9 AM: Law + Tax Combo\n"
            "9:30 AM - 12 PM: Costing + Audit Deep Dive\n"
            "12 PM - 1 PM: Lunch\n"
            "1 PM - 3 PM: FM-SM + Case Studies\n"
            "3:30 PM - 5:30 PM: Revision + PYQ + Flashcards\n"
            "8 PM - 9 PM: Doubt + Formula"
        ),
        "12H": (
            "4:30 AM - 7 AM: Advanced Accounting + FR\n"
            "7 AM - 9:30 AM: Law + Tax Marathon\n"
            "9:30 AM - 12:30 PM: Costing + FM-SM + Audit\n"
            "12:30 PM - 1:30 PM: Lunch\n"
            "1:30 PM - 4 PM: Revision + Mock Test\n"
            "4:30 PM - 6:30 PM: Doubt + Formula + Flashcards\n"
            "8 PM - 10 PM: Notes Vault + Syllabus Tracker"
        ),
    }
    context_text = (
        "⏰ <b>CA Study Time Table</b>\n\n"
        "Choose your daily study duration. Select Custom Hours to set your own target."
    )
    keyboard = InlineKeyboardMarkup([
        [button("6H / Day", "schedule:6H"), button("8H / Day", "schedule:8H")],
        [button("10H / Day", "schedule:10H"), button("12H / Day", "schedule:12H")],
        [button("✏️ Custom Hours", "schedule:custom")],
        [button("🎯 Start Challenge", "target"), button("📈 Study Growth", "growth")],
        [button("🏠 Back", "menu")],
    ])
    if hasattr(target, "edit_message_text"):
        await safe_edit(target, context_text, keyboard)
    else:
        await target.reply_text(context_text, reply_markup=keyboard, parse_mode=ParseMode.HTML)


async def show_growth(target, user):
    text = growth_text(user)
    keyboard = InlineKeyboardMarkup([
        [button("📚 Syllabus Tracker", "syllabus"), button("🎯 Daily Target", "target")],
        [button("📊 Progress Report", "report"), button("⬅️ Back", "menu")],
    ])
    await safe_edit(target, text, keyboard)


async def show_syllabus(target, user):
    done_map = DATA["syllabus_done"].setdefault(str(user["_id"]), {})
    done = sum(1 for value in done_map.values() if value)
    pct = round(done / TOTAL_CHAPTERS * 100, 1)
    lines = [
        "📚 <b>Syllabus Tracker — 2026</b>",
        f"Overall: <b>{done}/{TOTAL_CHAPTERS}</b> chapters ({pct}%)",
        "",
    ]
    for level, subjects in SYLLABUS_2026.items():
        lines.append(f"🎓 <b>{level}</b>")
        for subject, chapters in subjects.items():
            completed = sum(
                1 for chapter in chapters
                if done_map.get(f"{level}|{subject}|{chapter}", False)
            )
            subject_pct = round(completed / len(chapters) * 100)
            lines.append(f"• {subject}: {completed}/{len(chapters)} ({subject_pct}%)")
    pending = [
        key for key in all_chapter_keys()
        if not done_map.get(key, False)
    ]
    if pending:
        lines.append(f"\n⚠️ Pending chapter example: {pending[0].split('|')[-1]}")
    lines.append(f"🎯 Suggested pace: {math.ceil((TOTAL_CHAPTERS - done) / 30)} chapters/day over 30 days.")
    keyboard = InlineKeyboardMarkup([
        [button("✅ Mark Chapter Done", "syllabus_mark")],
        [button("📈 Study Growth", "growth"), button("🏠 Back", "menu")],
    ])
    await safe_edit(target, "\n".join(lines), keyboard)


def all_chapter_keys() -> List[str]:
    return [
        f"{level}|{subject}|{chapter}"
        for level, subjects in SYLLABUS_2026.items()
        for subject, chapters in subjects.items()
        for chapter in chapters
    ]


async def mark_random_chapter(target, user):
    uid = str(user["_id"])
    done_map = DATA["syllabus_done"].setdefault(uid, {})
    pending = [key for key in all_chapter_keys() if not done_map.get(key, False)]
    if not pending:
        await safe_edit(target, "🎉 All listed chapters are marked complete!", back_keyboard())
        return
    chosen = random.choice(pending)
    done_map[chosen] = True
    save_data()
    await safe_edit(
        target,
        f"✅ Marked as done:\n<b>{chosen.replace('|', ' → ')}</b>\n\n"
        "For accuracy, use the chapter selector in the syllabus view to verify your progress.",
        InlineKeyboardMarkup([[button("📚 Refresh Syllabus", "syllabus")],
                              [button("🏠 Menu", "menu")]]),
    )


async def show_revision(target, user):
    wrong = DATA["wrong_qs"].setdefault(str(user["_id"]), [])
    today = date.today()
    daily = [
        item for item in wrong
        if item.get("due") and item["due"] <= today.isoformat()
    ]
    weekly = [
        item for item in wrong
        if item.get("created", today.isoformat()) >=
        (today - timedelta(days=7)).isoformat()
    ]
    text = (
        "🔄 <b>Revision Planner</b>\n\n"
        f"📅 Daily Review (1 Day): {len(daily)} due wrong questions\n"
        f"🗓️ Weekly Review (7 Days): {len(weekly)} questions\n"
        f"📆 Monthly Review (30 Days): Full syllabus review — {TOTAL_CHAPTERS} chapters\n\n"
        "Wrong answers are collected automatically. Review intervals: 1 / 7 / 30 days."
    )
    keyboard = InlineKeyboardMarkup([
        [button("🚀 Start Revision Now", "revision_quiz")],
        [button("📚 Syllabus Tracker", "syllabus"), button("🎯 Daily Target", "target")],
        [button("⬅️ Back", "menu")],
    ])
    await safe_edit(target, text, keyboard)


async def show_target(target, user):
    reset_daily_if_needed(user)
    attempted = int(user.get("daily_attempted", 0))
    target_count = int(user.get("daily_target", 50))
    pct = min(100, round(attempted / max(1, target_count) * 100))
    hours_left = max(0, 24 - datetime.now().hour)
    text = (
        "🎯 <b>Daily Target Challenge</b>\n\n"
        f"Target: <b>{target_count} Questions</b>\n"
        "Split: Advanced Accounting 15 | Law 10 | Tax 10 | Costing 8 | Audit 7\n\n"
        f"📊 Live Progress: {attempted}/{target_count} Qs ({pct}%)\n"
        f"⏳ Approx. hours left today: {hours_left}\n"
        "⚡ Practice pace: 2–5 Qs/min (illustrative estimate)\n\n"
        "🏆 Reward: Complete 50 Qs = +100 bonus points and a streak day.\n"
        "🔥 Weak areas can be added to your extra practice queue."
    )
    keyboard = InlineKeyboardMarkup([
        [button("▶️ Continue Challenge", "quiz")],
        [button("📊 Progress Report", "report"), button("⬅️ Back", "menu")],
    ])
    await safe_edit(target, text, keyboard)


async def show_pomodoro(target, user):
    sessions = int(user.get("pomodoro_sessions", 0))
    minutes = int(user.get("pomodoro_minutes", 0))
    text = (
        "🍅 <b>Pomodoro Focus Timer</b>\n\n"
        "Choose a focus block. The bot records completed sessions when you tap Finish.\n"
        f"📊 Today's/recorded sessions: {sessions}\n"
        f"⏱️ Total recorded focus time: {minutes} minutes\n"
        "🎯 Goal: 8 sessions = 200 minutes (3.3 hours at 25 minutes each)\n\n"
        "Use Start, then Finish when the session is complete. Pause and Reset are available."
    )
    keyboard = InlineKeyboardMarkup([
        [button("▶️ Start 25 Min", "pomo_start:25"),
         button("▶️ Start 50 Min", "pomo_start:50")],
        [button("⏸️ Pause", "pomo_pause"), button("🔄 Reset", "pomo_reset")],
        [button("✅ Finish Session", "pomo_finish")],
        [button("⏰ Time Table", "timetable"), button("⬅️ Back", "menu")],
    ])
    await safe_edit(target, text, keyboard)


async def show_formula(target, user):
    text = (
        "📐 <b>Formula Sheets</b>\n\n"
        "Choose Level → Subject → Chapter.\n"
        f"📚 {TOTAL_CHAPTERS} listed chapters × 50 formula prompts = "
        f"{TOTAL_FORMULAS:,} generated formula prompts.\n\n"
        "⚠️ Formula prompts are templates, not verified ICAI formulas. "
        "Use your official study material to validate every formula."
    )
    await safe_edit(target, text, level_keyboard("formula"))


async def show_under_development(target):
    text = (
        "🚧 <b>Feature — Under Development</b>\n\n"
        "We are building something amazing!\n\n"
        "Coming Soon:\n"
        "• Full mock tests as per ICAI pattern\n"
        "• PYQ 10 years with solutions\n"
        "• Important questions with exam-focused analysis\n\n"
        "Stay tuned! Keep studying with other features!\n"
        "Your CA Buddy Team 💙"
    )
    await safe_edit(target, text, back_keyboard())


async def show_flashcards(target, user):
    level = user.get("level", "Inter")
    subjects = list(SYLLABUS_2026[level].keys())[:6]
    rows = [[button(f"🃏 {subject} (50 Cards)", f"flash_subject:{subject}")]
            for subject in subjects]
    rows.append([button("🎓 Change Level", "flash_level")])
    rows.append([button("⬅️ Back", "menu")])
    await safe_edit(
        target,
        f"🃏 <b>Flashcards</b>\n\nSelected level: {level}\nChoose a subject:",
        InlineKeyboardMarkup(rows),
    )


async def show_flashcard(target, user, subject: str, reveal: bool = False):
    idx = int(user.get("flash_idx", 0)) % 50 + 1
    user["flash_subject"] = subject
    user["flash_idx"] = idx - 1
    if reveal:
        text = (
            f"🃏 <b>Answer {idx}/50 — {subject}</b>\n\n"
            f"Concept {idx}: {subject} important provision {idx} — "
            "verify the exact provision in the current ICAI module.\n\n"
            "📝 Exam approach: Definition, applicable section/standard, "
            "application, example and conclusion.\n"
            "⭐ Exam importance: illustrative revision prompt."
        )
        keyboard = InlineKeyboardMarkup([
            [button("➡️ Next Card", "flash_next"),
             button("⭐ Mark Important", "flash_important")],
            [button("🔀 Shuffle", "flash_shuffle"), button("⬅️ Back", "flash")],
        ])
    else:
        text = (
            f"🃏 <b>Flashcard {idx}/50 — {subject}</b>\n\n"
            f"❓ What is {subject} concept {idx}? Explain it with an example.\n\n"
            "🤔 Think first, then reveal the answer!"
        )
        keyboard = InlineKeyboardMarkup([
            [button("💡 Show Answer", "flash_answer")],
            [button("➡️ Next Card", "flash_next"),
             button("🔀 Shuffle", "flash_shuffle")],
            [button("⬅️ Back", "flash")],
        ])
    await safe_edit(target, text, keyboard)


async def show_report(target, user):
    attempted = int(user.get("attempted", 0))
    correct = int(user.get("correct", 0))
    lines = [
        "📊 <b>Progress Report</b>",
        f"📝 Attempted: {attempted}",
        f"✅ Correct: {correct}",
        f"🎯 Accuracy: {accuracy(user)}%",
        f"🏆 Points: {user.get('points', 0)}",
        f"🔥 Streak: {user.get('streak', 0)}",
        "",
        "📚 <b>Subject-wise</b>",
    ]
    stats = subject_stats(user)
    if stats:
        for subject, (total, right) in stats.items():
            pct = round(right / total * 100)
            lines.append(f"• {subject}: {pct}% ({right}/{total})")
    else:
        lines.append("No quiz history yet. Start Quiz Master to build your report.")
    lines.append("\n📅 <b>Last 7 days</b>")
    lines.extend(f"{day}: {count} Qs" for day, count in last_seven_days(user))
    weak = weak_subject(user)
    lines.append(f"\n💡 Recommendation: Focus on {weak or 'your selected subject'} daily.")
    keyboard = InlineKeyboardMarkup([
        [button("📤 Share to Friends", "share_report")],
        [button("📸 Share Screenshot", "share_report")],
        [button("⬅️ Back", "menu")],
    ])
    await safe_edit(target, "\n".join(lines), keyboard)


async def show_leaderboard(target, user):
    entries = []
    for uid, entry in DATA["leaderboard"].items():
        entries.append((int(entry.get("points", 0)), uid, entry))
    entries.sort(reverse=True, key=lambda item: item[0])
    top = entries[:10]
    uid = str(user["_id"])
    rank = next((i + 1 for i, item in enumerate(entries) if item[1] == uid), len(entries) + 1)
    lines = ["🏆 <b>CA Buddy Leaderboard — Top 10</b>\n"]
    if not top:
        lines.append("No leaderboard entries yet.")
    for index, (points, entry_uid, entry) in enumerate(top, start=1):
        total = int(entry.get("attempted", 0))
        right = int(entry.get("correct", 0))
        acc = round(right / total * 100) if total else 0
        label = "You" if entry_uid == uid else entry.get("name", "Student")
        lines.append(f"#{index} {label} — {points} Points — {acc}% Acc")
    lines.append(
        f"\n📍 Your Rank: #{rank}\n"
        f"🏅 Your Points: {user.get('points', 0)}\n"
        "🎯 Keep practising to move up the leaderboard!"
    )
    keyboard = InlineKeyboardMarkup([
        [button("🎯 Daily Target", "target"), button("📝 Quiz", "quiz")],
        [button("⬅️ Back", "menu")],
    ])
    await safe_edit(target, "\n".join(lines), keyboard)


async def show_notes(target, user, level: Optional[str] = None):
    uid = str(user["_id"])
    notes = DATA["notes"].setdefault(uid, {})
    if level is None:
        await safe_edit(
            target,
            "📂 <b>Notes Vault</b>\n\nChoose a level to view your last 5 notes.",
            level_keyboard("notes"),
        )
        return
    selected = notes.get(level, [])[-5:]
    lines = [f"📂 <b>Notes Vault — {level}</b>", f"Your Notes ({len(selected)}):"]
    if not selected:
        lines.append("— No notes yet —")
        lines.append(f"Add using: /addnote {level} Your note content")
    else:
        for index, note in enumerate(selected, 1):
            lines.append(f"\n{index}. {note.get('content', '')[:700]}")
    lines.append(f"\nLevel filter active: only {level} notes shown.")
    await safe_edit(target, "\n".join(lines), back_keyboard())


async def show_icai(target):
    text = (
        "📢 <b>ICAI Updates & Official Resources</b>\n\n"
        "📅 Exam information is subject to official ICAI announcements. "
        "Please verify dates and admit-card notices on the official portals.\n\n"
        "Latest resource links:\n"
        "• Notifications: https://www.icai.org/category/notifications\n"
        "• Main site: https://www.icai.org\n"
        "• Exam portal: https://icai.nic.in\n"
        "• BOS Knowledge Portal: https://boslive.icai.org"
    )
    keyboard = InlineKeyboardMarkup([
        [InlineKeyboardButton("🔔 Notifications Page", url="https://www.icai.org/category/notifications")],
        [InlineKeyboardButton("🌐 ICAI Official", url="https://www.icai.org")],
        [InlineKeyboardButton("📝 ICAI Exam", url="https://icai.nic.in")],
        [InlineKeyboardButton("📚 BOS Live", url="https://boslive.icai.org")],
        [button("⬅️ Back", "menu")],
    ])
    await safe_edit(target, text, keyboard)


async def show_doubt(target, user):
    text = (
        "🤖 <b>Doubt Section — Auto Answer Demo</b>\n\n"
        f"{user.get('name', 'CA Student')} | Instant bot response — no admin reply required.\n\n"
        "How it works:\n"
        "• Type your doubt in this chat, e.g. “What is AS 1?”\n"
        "• The bot checks the supplied doubt dataset, if configured.\n"
        "• If no verified entry exists, it returns a clearly labelled study outline.\n\n"
        "Database target: 50,000+ doubts\n"
        "• Foundation: 10,000\n• Inter: 25,000\n• Final: 15,000\n\n"
        "Try: Explain GST ITC | What is Audit Risk? | AS 22 | Time Value of Money\n\n"
        "⚠️ No 50,000 verified answers are bundled with this source code."
    )
    await safe_edit(target, text, back_keyboard())


async def show_contact(target):
    keyboard = InlineKeyboardMarkup([
        [InlineKeyboardButton("📸 Open Instagram Direct", url=INSTAGRAM_URL)],
        [button("⬅️ Back", "menu")],
    ])
    await safe_edit(
        target,
        "📞 <b>Contact CA Buddy</b>\n\n"
        "Connect on Instagram using the button below. 💙",
        keyboard,
    )


# ---------------------------------------------------------------------------
# Formula pages
# ---------------------------------------------------------------------------

async def show_formula_subjects(target, level: str):
    await safe_edit(
        target,
        f"📐 <b>Formula Sheets — {level}</b>\n\nChoose a subject:",
        subject_keyboard(level, "formula"),
    )


async def show_formula_chapters(target, level: str, subject: str):
    chapters = SYLLABUS_2026.get(level, {}).get(subject, [])
    rows = [
        [button(f"📘 {chapter} (50 Formulas)", f"formula_chapter:{level}:{subject}:{chapter}")]
        for chapter in chapters
    ]
    rows.append([button("⬅️ Subjects", f"formula_level:{level}")])
    await safe_edit(
        target,
        f"📚 <b>{subject}</b>\n\nChoose a chapter:",
        InlineKeyboardMarkup(rows),
    )


async def show_formula_page(target, level: str, subject: str, chapter: str, page: int):
    page = max(0, min(4, page))
    start = page * 10 + 1
    end = min(50, start + 9)
    lines = [
        f"📐 <b>{subject} — {chapter}</b>",
        f"Formula prompts {start}–{end}/50 (Page {page + 1}/5)",
        "",
    ]
    for number in range(start, end + 1):
        value = 100 + number
        result = 100 + number * 2
        lines.append(
            f"{number}. {chapter} Formula {number}: "
            f"{subject} = (Concept {number} × Marks) / Time\n"
            f"   Example values: {value} → illustrative result {result}%"
        )
    lines.append("\n⚠️ Generated learning prompts — verify actual formulas from ICAI material.")
    rows = []
    if page < 4:
        rows.append([button("➡️ Next 10 Formulas", f"formula_page:{level}:{subject}:{chapter}:{page + 1}")])
    rows.append([button("📚 Chapters", f"formula_subject:{level}:{subject}")])
    rows.append([button("🏠 Menu", "menu")])
    await safe_edit(target, "\n".join(lines), InlineKeyboardMarkup(rows))


# ---------------------------------------------------------------------------
# Doubt answer engine
# ---------------------------------------------------------------------------

DOUBT_BASE = {
    "as 1": (
        "AS 1 concerns Disclosure of Accounting Policies. "
        "Key concepts include consistency, prudence and materiality. "
        "Check the applicable accounting framework and current study material."
    ),
    "gst itc": (
        "Input Tax Credit under GST is subject to statutory eligibility, "
        "documentary, receipt, return-filing and other conditions. "
        "Refer to Section 16 of the CGST Act and current amendments."
    ),
    "audit risk": (
        "Audit risk is the risk that an auditor expresses an inappropriate "
        "opinion when financial statements are materially misstated. "
        "It is commonly analysed through inherent, control and detection risk."
    ),
}


def load_doubt_dataset():
    if not DOUBT_FILE.exists():
        return []
    try:
        with DOUBT_FILE.open("r", encoding="utf-8") as handle:
            data = json.load(handle)
        return data if isinstance(data, list) else []
    except Exception:
        logger.exception("Could not load doubt dataset")
        return []


DOUBTS = load_doubt_dataset()


def detect_level(query: str) -> str:
    lowered = query.lower()
    if any(word in lowered for word in ("foundation", "qa", "economics")):
        return "Foundation"
    if any(word in lowered for word in ("final", "afm", "ibs", "ind as")):
        return "Final"
    return "Inter"


def detect_subject(query: str) -> str:
    lowered = query.lower()
    mapping = {
        "Taxation": ("gst", "tax", "itc", "income tax", "tds"),
        "Auditing": ("audit", "auditor", "assurance", "risk"),
        "Advanced Accounting": ("accounting", "as 1", "as 2", "as 3"),
        "Corporate Laws": ("company", "director", "section", "law"),
        "Costing": ("cost", "marginal", "variance"),
        "FM-SM": ("finance", "npv", "time value", "capital"),
    }
    for subject, keywords in mapping.items():
        if any(word in lowered for word in keywords):
            return subject
    return "General CA Studies"


def search_doubt(query: str) -> str:
    normalized = query.lower().strip()
    for item in DOUBTS:
        if item.get("question", "").lower().strip() == normalized:
            return item.get("answer", "No answer field in dataset.")
    for key, answer in DOUBT_BASE.items():
        if key in normalized or normalized in key:
            return answer
    digest = hashlib.sha256(normalized.encode("utf-8")).hexdigest()
    q_hash = int(digest[:8], 16) % 50000 + 1
    level = detect_level(query)
    subject = detect_subject(query)
    return (
        f"🧾 <b>Definition / Topic</b>\n"
        f"Your question relates to <b>{subject}</b> ({level}). "
        "Identify the governing concept and applicable provision.\n\n"
        f"📚 <b>Provisions</b>\n"
        "Check the latest Act, Rules, Accounting Standards, Standards on Auditing "
        "or ICAI study module applicable to the question.\n\n"
        "🧮 <b>Formula / Working</b>\n"
        "Write the relevant formula, state assumptions, show workings and label units.\n\n"
        "💡 <b>Example</b>\n"
        "Apply the rule to the facts given, explain the treatment and state the conclusion.\n\n"
        "🎯 <b>Exam Importance</b>\n"
        "Practise a short definition, provision, application and conclusion answer.\n\n"
        "🔄 <b>Revision Plan</b>\n"
        "Revise the concept today, solve a question tomorrow, and revisit after 7 days.\n\n"
        "📌 <b>Study Tip</b>\n"
        "Verify the exact wording and amendments in the current ICAI material. "
        "This generated outline is not a verified model answer.\n\n"
        f"🔎 Reference ID: CA-Doubt-{q_hash} (synthetic index; not a database record)\n"
        "Keep studying! 💪"
    )


# ---------------------------------------------------------------------------
# Telegram commands
# ---------------------------------------------------------------------------

async def start(update: Update, context: ContextTypes.DEFAULT_TYPE):
    tg_user = update.effective_user
    user = ensure_user(tg_user.id, tg_user.first_name or "CA Student")
    user["_id"] = tg_user.id
    reset_daily_if_needed(user)
    save_data()
    await show_menu(update.message, user)


async def addnote(update: Update, context: ContextTypes.DEFAULT_TYPE):
    tg_user = update.effective_user
    user = ensure_user(tg_user.id, tg_user.first_name or "CA Student")
    if len(context.args) < 2:
        await update.message.reply_text(
            "Usage: /addnote Foundation Accounting — AS 1 Notes — Disclosure policies..."
        )
        return
    level = context.args[0].title()
    if level not in LEVELS:
        await update.message.reply_text("Level must be Foundation, Inter, or Final.")
        return
    content = " ".join(context.args[1:]).strip()
    if not content:
        await update.message.reply_text("Please include note content.")
        return
    uid = str(tg_user.id)
    DATA["notes"].setdefault(uid, {}).setdefault(level, []).append({
        "content": content,
        "created": datetime.now().isoformat(timespec="seconds"),
    })
    save_data()
    await update.message.reply_text(f"✅ Note saved in Notes Vault — {level}.")


async def help_command(update: Update, context: ContextTypes.DEFAULT_TYPE):
    await update.message.reply_text(
        "CA Buddy Bot Help\n\n"
        "/start — Open main menu\n"
        "/addnote <level> <content> — Save a note\n"
        "/help — Show this help\n\n"
        "Send a plain-text doubt to receive an automatic study outline."
    )


# ---------------------------------------------------------------------------
# Quiz scoring and wrong-answer spaced repetition
# ---------------------------------------------------------------------------

def record_answer(user: Dict[str, Any], question: Dict[str, Any], correct: bool):
    uid = str(user["_id"])
    reset_daily_if_needed(user)
    user["attempted"] = int(user.get("attempted", 0)) + 1
    user["daily_attempted"] = int(user.get("daily_attempted", 0)) + 1
    if correct:
        user["correct"] = int(user.get("correct", 0)) + 1
        user["daily_correct"] = int(user.get("daily_correct", 0)) + 1
        user["points"] = int(user.get("points", 0)) + 10
        user["streak"] = int(user.get("streak", 0)) + 1
    else:
        user["streak"] = 0
        wrong = DATA["wrong_qs"].setdefault(uid, [])
        now = date.today()
        wrong.append({
            "question_id": question.get("id", "unknown"),
            "question": question.get("question", ""),
            "subject": question.get("subject", "General"),
            "answer": question.get("answer", ""),
            "created": now.isoformat(),
            "due": (now + timedelta(days=1)).isoformat(),
            "review_dates": [
                (now + timedelta(days=1)).isoformat(),
                (now + timedelta(days=7)).isoformat(),
                (now + timedelta(days=30)).isoformat(),
            ],
        })
    user.setdefault("history", []).append({
        "date": date.today().isoformat(),
        "subject": question.get("subject", "General"),
        "correct": bool(correct),
    })
    # Bound analytics history while retaining a long useful history.
    user["history"] = user["history"][-5000:]
    sync_leaderboard(uid)
    save_data()


# ---------------------------------------------------------------------------
# Callback router
# ---------------------------------------------------------------------------

async def button_handler(update: Update, context: ContextTypes.DEFAULT_TYPE):
    query = update.callback_query
    await query.answer()
    tg_user = query.from_user
    user = ensure_user(tg_user.id, tg_user.first_name or "CA Student")
    user["_id"] = tg_user.id
    reset_daily_if_needed(user)
    data = query.data or ""

    if data == "menu":
        await show_menu(query, user)
    elif data == "quiz":
        await send_question(query, user, context, 1)
    elif data.startswith("answer:"):
        question = context.user_data.get("current_question")
        if not question or context.user_data.get("question_answered"):
            await safe_edit(query, "This question has already been answered or expired.", back_keyboard())
            return
        selected = data.split(":", 1)[1]
        correct = selected == str(question.get("answer", "")).upper()
        context.user_data["question_answered"] = True
        record_answer(user, question, correct)
        if correct:
            feedback = "✅ <b>Correct!</b> +10 points. Keep the streak going! 🔥"
        else:
            feedback = (
                "❌ <b>Incorrect.</b>\n"
                f"Correct answer: <b>{question.get('answer')}</b>\n"
                f"Explanation: {question.get('explanation', 'Review this concept.')}\n"
                "Added to your Revision Planner. 🔄"
            )
        next_number = int(context.user_data.get("question_number", 1)) + 1
        context.user_data["question_number"] = next_number
        keyboard = InlineKeyboardMarkup([
            [button(f"➡️ Next (Q{next_number}) Streak {user.get('streak', 0)}", "quiz_next")],
            [button("📊 View Report", "report"), button("🏠 Menu", "menu")],
        ])
        await safe_edit(query, feedback, keyboard)
    elif data == "quiz_next":
        number = int(context.user_data.get("question_number", 2))
        await send_question(query, user, context, number)
    elif data == "timetable":
        await show_timetable(query, user)
    elif data.startswith("schedule:"):
        choice = data.split(":", 1)[1]
        schedules = {
            "6H": "6 AM–8 AM Advanced Accounting\n8 AM–10 AM Law\n10 AM–10:30 AM Break\n10:30 AM–12:30 PM Taxation\n12:30 PM–2 PM Lunch\n2 PM–4 PM Costing\nEvening Revision: 1 Hour",
            "8H": "5:30 AM–7:30 AM Advanced Accounting\n7:30 AM–9:30 AM Law\n10 AM–12 PM Tax\n12 PM–1:30 PM Lunch\n1:30 PM–3:30 PM Costing + Audit\n3:30 PM–5:30 PM FM-SM + Revision",
            "10H": "5 AM–7 AM Advanced Accounting Marathon\n7 AM–9 AM Law + Tax\n9:30 AM–12 PM Costing + Audit\n12 PM–1 PM Lunch\n1 PM–3 PM FM-SM + Case Studies\n3:30 PM–5:30 PM Revision + PYQ + Flashcards\n8 PM–9 PM Doubt + Formula",
            "12H": "4:30 AM–7 AM Advanced Accounting + FR\n7 AM–9:30 AM Law + Tax\n9:30 AM–12:30 PM Costing + FM-SM + Audit\n1:30 PM–4 PM Revision + Mock Test\n4:30 PM–6:30 PM Doubt + Formula + Flashcards\n8 PM–10 PM Notes Vault + Syllabus Tracker",
        }
        if choice == "custom":
            context.user_data["awaiting_custom_hours"] = True
            await safe_edit(query, "✏️ Send your custom daily study hours as a number from 1 to 16.", back_keyboard())
        else:
            user["study_hours"] = int(choice.replace("H", ""))
            save_data()
            await safe_edit(
                query,
                f"⏰ <b>{choice}/Day Study Schedule</b>\n\n{schedules[choice]}",
                InlineKeyboardMarkup([
                    [button("🎯 Start Challenge", "target"), button("📈 Study Growth", "growth")],
                    [button("⬅️ Time Table", "timetable")],
                ]),
            )
    elif data == "growth":
        await show_growth(query, user)
    elif data == "syllabus":
        await show_syllabus(query, user)
    elif data == "syllabus_mark":
        await mark_random_chapter(query, user)
    elif data == "revision":
        await show_revision(query, user)
    elif data == "revision_quiz":
        wrong = DATA["wrong_qs"].get(str(tg_user.id), [])
        if wrong:
            item = wrong[0]
            await safe_edit(
                query,
                "🔄 <b>Revision Question</b>\n\n"
                f"{item.get('question', 'Review the concept in your notes.')}\n\n"
                f"Subject: {item.get('subject', 'General')}\n"
                "Open Quiz Master to practise a multiple-choice question.",
                InlineKeyboardMarkup([[button("📝 Quiz Master", "quiz")],
                                      [button("⬅️ Back", "revision")]]),
            )
        else:
            await safe_edit(query, "🎉 No wrong questions yet. Keep practising!", back_keyboard())
    elif data == "target":
        await show_target(query, user)
    elif data == "pomodoro":
        await show_pomodoro(query, user)
    elif data.startswith("pomo_start:"):
        minutes = int(data.split(":", 1)[1])
        context.user_data["pomo_active"] = True
        context.user_data["pomo_paused"] = False
        context.user_data["pomo_minutes"] = minutes
        context.user_data["pomo_started_at"] = time.time()
        await safe_edit(
            query,
            f"🍅 Pomodoro {minutes} Min Started!\nFocus for {minutes} minutes. No phone! 📵",
            InlineKeyboardMarkup([
                [button("⏸️ Pause", "pomo_pause"), button("🔄 Reset", "pomo_reset")],
                [button("✅ Finish Session", "pomo_finish")],
                [button("⬅️ Back", "pomodoro")],
            ]),
        )
    elif data == "pomo_pause":
        context.user_data["pomo_paused"] = True
        context.user_data["pomo_active"] = False
        await safe_edit(query, "⏸️ Session paused. Resume by starting a new focus block.", back_keyboard())
    elif data == "pomo_reset":
        for key in ("pomo_active", "pomo_paused", "pomo_minutes", "pomo_started_at"):
            context.user_data.pop(key, None)
        await safe_edit(query, "🔄 Pomodoro reset.", back_keyboard())
    elif data == "pomo_finish":
        minutes = int(context.user_data.get("pomo_minutes", 0))
        if minutes:
            user["pomodoro_sessions"] = int(user.get("pomodoro_sessions", 0)) + 1
            user["pomodoro_minutes"] = int(user.get("pomodoro_minutes", 0)) + minutes
            save_data()
        context.user_data["pomo_active"] = False
        await safe_edit(query, f"🎉 Focus session recorded: {minutes} minutes.", back_keyboard())
    elif data == "formula":
        await show_formula(query, user)
    elif data.startswith("formula_level:"):
        level = data.split(":", 1)[1]
        await show_formula_subjects(query, level)
    elif data.startswith("formula_subject:"):
        _, level, subject = data.split(":", 2)
        await show_formula_chapters(query, level, subject)
    elif data.startswith("formula_chapter:"):
        _, level, subject, chapter = data.split(":", 3)
        await show_formula_page(query, level, subject, chapter, 0)
    elif data.startswith("formula_page:"):
        _, level, subject, chapter, page = data.split(":", 4)
        await show_formula_page(query, level, subject, chapter, int(page))
    elif data == "mock" or data == "pyq" or data == "important":
        await show_under_development(query)
    elif data == "flash":
        await show_flashcards(query, user)
    elif data == "flash_level":
        await safe_edit(query, "🎓 Select your flashcard level:", level_keyboard("flash"))
    elif data.startswith("flash_level:"):
        level = data.split(":", 1)[1]
        user["level"] = level
        save_data()
        await show_flashcards(query, user)
    elif data.startswith("flash_subject:"):
        subject = data.split(":", 1)[1]
        user["flash_idx"] = 0
        await show_flashcard(query, user, subject, False)
    elif data == "flash_answer":
        await show_flashcard(query, user, user.get("flash_subject", "Accounting"), True)
    elif data == "flash_next":
        user["flash_idx"] = (int(user.get("flash_idx", 0)) + 1) % 50
        save_data()
        await show_flashcard(query, user, user.get("flash_subject", "Accounting"), False)
    elif data == "flash_shuffle":
        user["flash_idx"] = random.randint(0, 49)
        await show_flashcard(query, user, user.get("flash_subject", "Accounting"), False)
    elif data == "flash_important":
        card = {
            "subject": user.get("flash_subject", "Accounting"),
            "index": int(user.get("flash_idx", 0)) + 1,
            "saved": datetime.now().isoformat(timespec="seconds"),
        }
        user.setdefault("important_flashcards", []).append(card)
        DATA["wrong_qs"].setdefault(str(tg_user.id), []).append({
            "question": f"Important flashcard: {card['subject']} concept {card['index']}",
            "subject": card["subject"],
            "created": date.today().isoformat(),
            "due": (date.today() + timedelta(days=1)).isoformat(),
        })
        save_data()
        await safe_edit(query, "⭐ Flashcard marked important and added to your revision list.", back_keyboard())
    elif data == "report":
        await show_report(query, user)
    elif data == "share_report":
        share = (
            f"CA Buddy Progress — {user.get('name')}\n"
            f"Attempted: {user.get('attempted', 0)}\n"
            f"Correct: {user.get('correct', 0)}\n"
            f"Accuracy: {accuracy(user)}%\n"
            f"Points: {user.get('points', 0)}"
        )
        await safe_edit(query, share + "\n\nCopy this text to share with friends.", back_keyboard())
    elif data == "leaderboard":
        await show_leaderboard(query, user)
    elif data == "notes":
        await show_notes(query, user)
    elif data.startswith("notes_level:"):
        level = data.split(":", 1)[1]
        await show_notes(query, user, level)
    elif data == "icai":
        await show_icai(query)
    elif data == "doubt":
        await show_doubt(query, user)
    elif data == "contact":
        await show_contact(query)
    else:
        await safe_edit(query, "⚠️ Unknown action. Please return to the main menu.", back_keyboard())


# ---------------------------------------------------------------------------
# Free-text handler: doubt search and custom schedule input
# ---------------------------------------------------------------------------

async def message_handler(update: Update, context: ContextTypes.DEFAULT_TYPE):
    tg_user = update.effective_user
    user = ensure_user(tg_user.id, tg_user.first_name or "CA Student")
    user["_id"] = tg_user.id
    message_text = (update.message.text or "").strip()
    if not message_text:
        return

    if context.user_data.pop("awaiting_custom_hours", False):
        try:
            hours = int(message_text)
            if not 1 <= hours <= 16:
                raise ValueError
            user["study_hours"] = hours
            save_data()
            await update.message.reply_text(
                f"✅ Custom target saved: {hours} study hours/day.",
                reply_markup=InlineKeyboardMarkup([
                    [button("🎯 Start Challenge", "target"),
                     button("⏰ Time Table", "timetable")]
                ]),
            )
        except ValueError:
            context.user_data["awaiting_custom_hours"] = True
            await update.message.reply_text("Enter a whole number from 1 to 16.")
        return

    answer = search_doubt(message_text)
    await update.message.reply_text(
        "🤖 <b>Doubt Section — Auto Answer</b>\n\n"
        f"{user.get('name', 'CA Student')}\n\n"
        f"{answer}\n\n"
        "More doubts? Keep asking! 💪\n"
        "Back to Menu: /start",
        parse_mode=ParseMode.HTML,
        disable_web_page_preview=True,
    )


# ---------------------------------------------------------------------------
# Error handling and application startup
# ---------------------------------------------------------------------------

async def error_handler(update: object, context: ContextTypes.DEFAULT_TYPE):
    logger.exception("Unhandled Telegram update error", exc_info=context.error)
    if isinstance(update, Update) and update.effective_message:
        try:
            await update.effective_message.reply_text(
                "⚠️ Something went wrong. Please try again or use /start."
            )
        except Exception:
            logger.exception("Could not send error notice")


def validate_configuration():
    if not TOKEN or TOKEN == "YOUR_BOT_TOKEN_HERE":
        raise RuntimeError(
            "Set BOT_TOKEN or TOKEN in the environment before starting the bot."
        )
    if TOTAL_CHAPTERS != 213:
        logger.warning("Unexpected syllabus total: %s", TOTAL_CHAPTERS)
    logger.info(
        "Configured syllabus: %s chapters, %s formula prompts",
        TOTAL_CHAPTERS,
        TOTAL_FORMULAS,
    )


def build_application() -> Application:
    application = Application.builder().token(TOKEN).build()
    application.add_handler(CommandHandler("start", start))
    application.add_handler(CommandHandler("addnote", addnote))
    application.add_handler(CommandHandler("help", help_command))
    application.add_handler(CallbackQueryHandler(button_handler))
    application.add_handler(
        MessageHandler(filters.TEXT & ~filters.COMMAND, message_handler)
    )
    application.add_error_handler(error_handler)
    return application


def main():
    validate_configuration()
    app = build_application()
    logger.info("CA Buddy Bot starting with python-telegram-bot 20.7")
    app.run_polling(allowed_updates=Update.ALL_TYPES)


if __name__ == "__main__":
    main()
