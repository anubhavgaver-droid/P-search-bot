"""'HD Cover' button (full quality file) and /setcover (the owner's own picture for a story)."""
import io
import logging
import time

from pyrogram import Client, filters
from pyrogram.types import CallbackQuery, Message

from info import ADMIN
from database.mongo import get_story_by_key, get_cached_story, stories_col
from utils import cover as covers
from utils.pocketfm import shared_session

log = logging.getLogger("cover-plugin")
_LAST: dict[tuple[int, str], float] = {}


@Client.on_callback_query(filters.regex(r"^hd:"))
async def hd_cover_cb(client: Client, query: CallbackQuery):
    key = query.data.split(":", 1)[1]
    chat_id = query.message.chat.id
    if time.time() - _LAST.get((chat_id, key), 0) < 60:
        await query.answer("Already sent just now.")
        return
    story = await get_story_by_key(key)
    if not story:
        await query.answer("Story not found.", show_alert=True)
        return
    _LAST[(chat_id, key)] = time.time()
    await query.answer("Sending cover...")
    try:
        if story.get("custom_photo"):
            await query.message.reply_photo(story["custom_photo"])
            return
        got = await covers.download_original(shared_session(), story.get("photo"))
        if not got:
            await query.message.reply_text("⚠️ The cover could not be downloaded.")
            return
        data, w, h = got
        ext = "png" if data[:4] == b"\x89PNG" else "jpg" if data[:2] == b"\xff\xd8" else "webp" if data[8:12] == b"WEBP" else "avif"
        bio = io.BytesIO(data)
        bio.name = f"{key}_cover.{ext}"
        # sent as a file, so Telegram does not compress it
        await query.message.reply_document(bio, caption=f"{story['title']} ({w}x{h})", force_document=True)
    except Exception:
        log.exception("hd cover failed")
        _LAST.pop((chat_id, key), None)


@Client.on_message(filters.private & filters.user(ADMIN) & filters.command("setcover"))
async def setcover_cmd(client: Client, message: Message):
    """Send a photo with the caption '/setcover Story name' (or reply to a photo with it)."""
    text = message.text or message.caption or ""
    parts = text.split(None, 1)
    src = message if message.photo else message.reply_to_message
    if len(parts) < 2 or not src or not src.photo:
        await message.reply_text("Send a photo with the caption: /setcover Story name")
        return
    story = await get_cached_story(parts[1].strip())
    if not story:
        await message.reply_text("Story not saved yet. Search it once (or use /addstory), then try again.")
        return
    await stories_col.update_one({"key": story["key"]}, {"$set": {"custom_photo": src.photo.file_id}})
    await message.reply_text(f"✅ Cover set for: {story['title']}")
