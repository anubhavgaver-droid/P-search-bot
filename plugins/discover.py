import logging

from pyrogram import Client, filters
from pyrogram.types import InlineKeyboardMarkup, Message

from info import OWNER, VERSION, BOT_NAME
from database.mongo import list_stories, count_stories, count_groups, index_count
from utils.buttons import btn
from utils import jobs, metrics

log = logging.getLogger("discover")


def _label(s: dict) -> str:
    lang = s.get("language")
    return f"{s['title'][:46]} ({lang})" if lang else s["title"][:52]


async def _show(message: Message, section: str, title: str):
    items = await list_stories(0, 10, section=section)
    if not items:
        await message.reply_text("⏳ This list is still being prepared. Please try again in a few minutes.")
        return
    rows = [[btn(f"{i}. {_label(s)}", callback_data=f"story:{s['key']}")] for i, s in enumerate(items, 1)]
    await message.reply_text(f"{title}\n\nTap a story to see its details 👇", reply_markup=InlineKeyboardMarkup(rows))


@Client.on_message(filters.command(["trending", "top"]))
async def trending_cmd(client: Client, message: Message):
    await _show(message, "trending", "🔥 **Top 10 Trending**")


@Client.on_message(filters.command("new"))
async def new_cmd(client: Client, message: Message):
    await _show(message, "new", "✨ **New Stories**")


@Client.on_message(filters.command("stats"))
async def stats_cmd(client: Client, message: Message):
    """Owner only: how the bot is doing."""
    if not message.from_user or message.from_user.id != OWNER:
        return
    snap = metrics.snapshot()
    c = snap["counts"]
    searches = c.get("searches", 0)
    instant = c.get("instant", 0)
    stories, groups, indexed = await count_stories(), await count_groups(), await index_count()
    await message.reply_text(
        f"📊 **{BOT_NAME} {VERSION}**\n\n"
        f"⏱ Running for {snap['uptime_h']:.1f} h\n"
        f"📚 Stories saved: {stories}   🗂 Shows known by name: {indexed}\n"
        f"👥 Groups: {groups}\n\n"
        f"🔍 Searches: {searches}\n"
        f"   ⚡ answered at once from saved stories: {instant}"
        + (f" ({instant * 100 // searches}%)" if searches else "") + "\n"
        f"   🌐 needed the web: {c.get('web_searches', 0)}   🧠 from memory: {c.get('cache_hits', 0)}\n"
        f"   🃏 cards sent: {c.get('cards', 0)}   📋 lists sent: {c.get('lists', 0)}\n"
        f"   ❌ nothing found: {c.get('not_found', 0)}\n\n"
        f"⚡ Answer time: average {snap['avg']:.1f}s, slowest 10% over {snap['p90']:.1f}s ({snap['samples']} searches)\n"
        f"🧵 Searches running: {jobs.ACTIVE}, waiting in line: {jobs.waiting()}\n\n"
        "Counters start again from zero when the bot restarts."
    )
