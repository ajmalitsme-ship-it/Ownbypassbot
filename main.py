import pyrogram
from pyrogram import Client, filters
from pyrogram.types import InlineKeyboardMarkup, InlineKeyboardButton
from os import environ, remove
from threading import Thread
from json import load
from re import search
from time import time

from texts import HELP_TEXT
import bypasser
import freewall


# ---------- CONFIG ----------
with open("config.json", "r") as f:
    DATA = load(f)

def getenv(var):
    return environ.get(var) or DATA.get(var)

bot_token = getenv("TOKEN")
api_hash = getenv("HASH")
api_id = int(getenv("ID"))

app = Client(
    "my_bot",
    api_id=api_id,
    api_hash=api_hash,
    bot_token=bot_token
)


# ---------- INDEX HANDLER ----------
def handleIndex(ele, message, msg):
    result = bypasser.scrapeIndex(ele)
    try:
        app.delete_messages(message.chat.id, msg.id)
    except:
        pass

    for page in result:
        app.send_message(
            message.chat.id,
            page,
            reply_to_message_id=message.id,
            disable_web_page_preview=True
        )


# ---------- MAIN BYPASS ----------
def loopthread(message, otherss=False):
    texts = message.caption if otherss else message.text
    if not texts:
        return

    urls = [x for x in texts.split() if x.startswith("http")]
    if not urls:
        return

    msg = app.send_message(
        message.chat.id,
        "🔎 __bypassing...__",
        reply_to_message_id=message.id
    )

    links = ""
    for ele in urls:
        try:
            if search(r"https?:\/\/(?:[\w.-]+)?\.\w+\/\d+:", ele):
                handleIndex(ele, message, msg)
                return

            elif bypasser.ispresent(bypasser.ddl.ddllist, ele):
                temp = bypasser.ddl.direct_link_generator(ele)

            elif freewall.pass_paywall(ele, check=True):
                freefile = freewall.pass_paywall(ele)
                if freefile:
                    app.send_document(
                        message.chat.id,
                        freefile,
                        reply_to_message_id=message.id
                    )
                    remove(freefile)
                    app.delete_messages(message.chat.id, msg.id)
                    return
                else:
                    temp = "__Failed to Jump Paywall__"

            else:
                temp = bypasser.shortners(ele)

            links += temp + "\n"

        except Exception as e:
            links += f"**Error**: {e}\n"

    app.delete_messages(message.chat.id, msg.id)

    for chunk in [links[i:i+4000] for i in range(0, len(links), 4000)]:
        app.send_message(
            message.chat.id,
            f"__{chunk}__",
            reply_to_message_id=message.id,
            disable_web_page_preview=True
        )


# ---------- COMMANDS ----------
@app.on_message(filters.command("start"))
def start(_, message):
    app.send_message(
        message.chat.id,
        f"👋 Hi **{message.from_user.mention}**\n\nSend me any supported link.",
        reply_markup=InlineKeyboardMarkup([
            [InlineKeyboardButton("🌐 Source", url="https://github.com/bipinkrish/Link-Bypasser-Bot")]
        ]),
        reply_to_message_id=message.id
    )


@app.on_message(filters.command("help"))
def help_cmd(_, message):
    app.send_message(
        message.chat.id,
        HELP_TEXT,
        reply_to_message_id=message.id,
        disable_web_page_preview=True
    )


# ---------- TEXT ----------
@app.on_message(filters.text & ~filters.location)
def text_handler(_, message):
    Thread(target=loopthread, args=(message,), daemon=True).start()


# ---------- LOCATION (FIX) ----------
@app.on_message(filters.location)
def ignore_location(_, message):
    app.send_message(
        message.chat.id,
        "📍 Location messages are not supported.\nPlease send a link.",
        reply_to_message_id=message.id
    )


# ---------- FILES ----------
@app.on_message(filters.document | filters.photo | filters.video)
def file_handler(_, message):
    Thread(target=loopthread, args=(message, True), daemon=True).start()


# ---------- RUN ----------
print("✅ Bot Started")
app.run()
