from pyrogram import Client, filters
from pyrogram.types import Message

from info import OWNER, VERSION, BOT_NAME

EVERYONE = (
    f"📖 **{BOT_NAME} {VERSION} - how to use**\n\n"
    "• In a group, just type a **story name**. I reply with its cover, episodes, language and more.\n"
    "• If several stories match, tap the one you want from the list (the language is shown in brackets).\n"
    "• A story link copied from the app works too.\n\n"
    "/trending - top 10 trending stories\n"
    "/new - newest stories\n"
    "/allstories - browse every story\n"
    "/miniapp - open the Mini App\n"
    "/help - this message"
)

GROUP_MANAGERS = (
    "\n\n⚙️ **Group owner / person who added me**\n"
    "/settings - search on/off, auto-delete timer, buttons, colour, reactions, language first, list size\n"
    "/setbutton @username - the person shown on the story button"
)

OWNER_ONLY = (
    "\n\n👑 **Bot owner**\n"
    "/addstory Name | episodes | language - add a story by hand\n"
    "/link <link> - see what a copied link leads to\n"
    "/probe <name> - look for Pocket FM's own search\n"
    "/apify <name> - paid last-resort search (needs APIFY_TOKEN)\n"
    "/stats - searches, speed and queue\n"
    "/index - how many shows I know by name\n"
    "/richcards on|off - table card / classic card"
)


@Client.on_message(filters.command("help"))
async def help_cmd(client: Client, message: Message):
    uid = message.from_user.id if message.from_user else None
    text = EVERYONE
    if message.chat.id < 0 or uid == OWNER:
        text += GROUP_MANAGERS
    if uid == OWNER:
        text += OWNER_ONLY
    await message.reply_text(text)
