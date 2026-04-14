import os
import asyncio
import tempfile
import time
from pyrogram import Client, filters
from pyrogram.types import Message
from okru import OkRuUploader

# ── Config ─────────────────────────────────────────────────────────────────────
API_ID              = int(os.environ["API_ID"])
API_HASH            = os.environ["API_HASH"]
BOT_TOKEN           = os.environ["BOT_TOKEN"]
OWNER_ID            = int(os.environ.get("OWNER_ID", 0))

OK_ACCESS_TOKEN     = os.environ["OK_ACCESS_TOKEN"]
OK_APP_KEY          = os.environ["OK_APP_KEY"]          # public key
OK_SECRET_KEY       = os.environ["OK_SECRET_KEY"]       # secret key

MIN_SIZE = 100  * 1024 * 1024   # 100 MB
MAX_SIZE = 2048 * 1024 * 1024   # 2  GB

# ── Pyrogram client ───────────────────────────────────────────────────────────
app = Client(
    "okru_bot",
    api_id=API_ID,
    api_hash=API_HASH,
    bot_token=BOT_TOKEN,
)

uploader = OkRuUploader(OK_ACCESS_TOKEN, OK_APP_KEY, OK_SECRET_KEY)

# ── Helpers ────────────────────────────────────────────────────────────────────
def fmt_size(b: int) -> str:
    if b >= 1024**3:
        return f"{b/1024**3:.2f} GB"
    return f"{b/1024**2:.1f} MB"

def make_progress_bar(pct: float, width: int = 16) -> str:
    filled = int(width * pct / 100)
    return "█" * filled + "░" * (width - filled)

# ── /start ────────────────────────────────────────────────────────────────────
@app.on_message(filters.command("start") & filters.private)
async def start_cmd(client: Client, msg: Message):
    await msg.reply(
        "👋 **OK.ru Video Uploader Bot**\n\n"
        "📤 Mujhe koi bhi `.mkv` file bhejo (100 MB – 2 GB)\n"
        "🚀 Main use **ok.ru** pe upload karke CDN link dunga!\n\n"
        "⚠️ Sirf `.mkv` format support hai.\n"
        "⏳ Bade files mein thoda waqt lagta hai — sabr karo! 😅"
    )

# ── Video / Document handler ──────────────────────────────────────────────────
@app.on_message(
    filters.private
    & (filters.video | filters.document)
)
async def handle_video(client: Client, msg: Message):
    # ── Identify file ──────────────────────────────────────────────────────────
    if msg.document:
        fname     = msg.document.file_name or "video.mkv"
        fsize     = msg.document.file_size or 0
        file_id   = msg.document.file_id
    elif msg.video:
        fname     = getattr(msg.video, "file_name", None) or "video.mkv"
        fsize     = msg.video.file_size or 0
        file_id   = msg.video.file_id
    else:
        return

    # ── Validate extension ─────────────────────────────────────────────────────
    if not fname.lower().endswith(".mkv"):
        await msg.reply("❌ Sirf **`.mkv`** files support hain!")
        return

    # ── Validate size ──────────────────────────────────────────────────────────
    if fsize < MIN_SIZE:
        await msg.reply(
            f"❌ File too small!\n"
            f"Minimum **100 MB** chahiye.\n"
            f"Tumhari file: **{fmt_size(fsize)}**"
        )
        return

    if fsize > MAX_SIZE:
        await msg.reply(
            f"❌ File too large!\n"
            f"Maximum **2 GB** allowed.\n"
            f"Tumhari file: **{fmt_size(fsize)}**"
        )
        return

    # ── Start download ─────────────────────────────────────────────────────────
    status = await msg.reply("⬇️ **Downloading…** `0%`")
    last_edit = [0.0]

    async def dl_progress(current, total):
        now = time.time()
        if now - last_edit[0] < 3:          # edit max every 3 s
            return
        last_edit[0] = now
        pct  = current * 100 / total
        bar  = make_progress_bar(pct)
        try:
            await status.edit(
                f"⬇️ **Downloading…**\n"
                f"`{bar}` **{pct:.1f}%**\n"
                f"{fmt_size(current)} / {fmt_size(total)}"
            )
        except Exception:
            pass

    with tempfile.TemporaryDirectory() as tmp:
        local_path = os.path.join(tmp, fname)

        try:
            await msg.download(file_name=local_path, progress=dl_progress)
        except Exception as e:
            await status.edit(f"❌ Download failed!\n`{e}`")
            return

        await status.edit("⬆️ **Uploading to ok.ru…** please wait ⏳")

        # ── Upload ─────────────────────────────────────────────────────────────
        try:
            video_id, cdn_url = await asyncio.get_event_loop().run_in_executor(
                None,
                uploader.upload,
                local_path,
                fname.replace(".mkv", ""),
            )
        except Exception as e:
            await status.edit(f"❌ Upload to ok.ru failed!\n`{e}`")
            return

    # ── Done! ──────────────────────────────────────────────────────────────────
    await status.edit(
        f"✅ **Upload Successful!**\n\n"
        f"🎬 **File:** `{fname}`\n"
        f"📦 **Size:** {fmt_size(fsize)}\n\n"
        f"🔗 **Watch on ok.ru:**\n{cdn_url}\n\n"
        f"📺 **Direct Embed:**\n"
        f"`https://ok.ru/videoembed/{video_id}`"
    )


if __name__ == "__main__":
    print("🤖 Bot starting…")
    app.run()
