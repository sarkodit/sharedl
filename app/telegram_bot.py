"""Telegram Bot interface for ShareDL."""

from __future__ import annotations

import logging
import os
import shutil
from pathlib import Path

from dotenv import load_dotenv
from telegram import InlineKeyboardButton, InlineKeyboardMarkup, Update
from telegram.ext import (
    Application,
    CallbackQueryHandler,
    CommandHandler,
    ContextTypes,
    MessageHandler,
    filters,
)

from app.downloader import DownloadError, download_media, extract_url

load_dotenv()

logging.basicConfig(
    format="%(asctime)s [%(levelname)s] %(name)s: %(message)s",
    level=logging.INFO,
)
logger = logging.getLogger("sharedl.bot")

STANDARD_MAX_BYTES = 49 * 1024 * 1024  # Safe margin under Telegram's 50 MB Bot API limit


def parse_allowed_users(raw: str | None) -> set[int]:
    """Parse comma-separated Telegram user IDs into a set of ints."""
    if not raw:
        return set()
    ids: set[int] = set()
    for part in raw.split(","):
        cleaned = part.strip()
        if cleaned.isdigit():
            ids.add(int(cleaned))
    return ids


def is_authorized(user_id: int | None, allowed_users: set[int]) -> bool:
    """Allow all users if allowlist is empty, otherwise require membership."""
    if not allowed_users:
        return True
    return user_id is not None and user_id in allowed_users


async def cmd_start(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    if not update.message:
        return
    user = update.effective_user
    uid = user.id if user else "-"
    await update.message.reply_text(
        "Halo! Kirim atau *Share* langsung link video YouTube, TikTok, Instagram, atau X ke chat ini.\n\n"
        f"ID Telegram kamu: `{uid}`\n"
        "Gunakan `/mp3 <link>` kalau mau langsung download audionya saja.",
        parse_mode="Markdown",
    )


async def cmd_myid(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    if not update.message or not update.effective_user:
        return
    await update.message.reply_text(f"User ID Telegram kamu: `{update.effective_user.id}`", parse_mode="Markdown")


async def _process_download(
    update: Update,
    url: str,
    preset: str = "best",
    is_local_api: bool = False,
) -> None:
    message = update.effective_message
    if not message:
        return

    status_msg = await message.reply_text("⏳ Sedang mengunduh video, tunggu sebentar...")
    temp_dir: Path | None = None

    try:
        file_path, temp_dir, filename = await _run_blocking(download_media, url, preset)
        file_size = file_path.stat().st_size

        if not is_local_api and preset != "audio" and file_size > STANDARD_MAX_BYTES:
            shutil.rmtree(temp_dir, ignore_errors=True)
            temp_dir = None
            await status_msg.edit_text("📦 File > 50 MB, mencoba kualitas lebih ringan (720p)...")
            file_path, temp_dir, filename = await _run_blocking(download_media, url, "720p")
            file_size = file_path.stat().st_size

            if file_size > STANDARD_MAX_BYTES:
                keyboard = InlineKeyboardMarkup(
                    [[InlineKeyboardButton("🎵 Download Audio (MP3)", callback_data=f"mp3|{url}")]]
                )
                await status_msg.edit_text(
                    f"⚠️ Ukuran video ({file_size / (1024 * 1024):.1f} MB) melebihi batas 50 MB bot Telegram standar.\n"
                    "Mau ambil audionya saja (MP3)?",
                    reply_markup=keyboard,
                )
                return

        await status_msg.edit_text("📤 Mengirim file ke Telegram...")
        with file_path.open("rb") as f:
            if preset == "audio":
                await message.reply_audio(
                    audio=f, filename=filename, read_timeout=180, write_timeout=180, connect_timeout=30
                )
            else:
                await message.reply_video(
                    video=f,
                    filename=filename,
                    supports_streaming=True,
                    read_timeout=180,
                    write_timeout=180,
                    connect_timeout=30,
                )

        await status_msg.delete()
    except DownloadError as exc:
        await status_msg.edit_text(f"❌ {exc}")
    except Exception as exc:
        logger.exception("Unexpected error during Telegram download")
        await status_msg.edit_text(f"❌ Terjadi error: {exc}")
    finally:
        if temp_dir:
            shutil.rmtree(temp_dir, ignore_errors=True)


async def _run_blocking(func, *args):
    import asyncio

    loop = asyncio.get_running_loop()
    return await loop.run_in_executor(None, func, *args)


async def cmd_mp3(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    if not update.message:
        return
    allowed: set[int] = context.bot_data["allowed_users"]
    if not is_authorized(update.effective_user.id if update.effective_user else None, allowed):
        await update.message.reply_text("⛔ Bot ini bersifat pribadi.")
        return

    raw_text = " ".join(context.args) if context.args else update.message.text
    url = extract_url(raw_text)
    if not url:
        await update.message.reply_text("Kirim format: `/mp3 <link video>`", parse_mode="Markdown")
        return

    await _process_download(update, url, preset="audio", is_local_api=context.bot_data["is_local_api"])


async def handle_message(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    if not update.message or not update.message.text:
        return

    allowed: set[int] = context.bot_data["allowed_users"]
    if not is_authorized(update.effective_user.id if update.effective_user else None, allowed):
        await update.message.reply_text("⛔ Bot ini bersifat pribadi.")
        return

    url = extract_url(update.message.text)
    if not url:
        await update.message.reply_text("Kirim atau Share link video (YouTube, TikTok, Instagram, X) ke sini.")
        return

    await _process_download(update, url, preset="best", is_local_api=context.bot_data["is_local_api"])


async def handle_callback(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    query = update.callback_query
    if not query or not query.data:
        return
    await query.answer()

    if query.data.startswith("mp3|"):
        url = query.data.split("|", 1)[1]
        await _process_download(update, url, preset="audio", is_local_api=context.bot_data["is_local_api"])


def main() -> None:
    token = os.getenv("TELEGRAM_BOT_TOKEN", "").strip()
    if not token:
        raise SystemExit(
            "TELEGRAM_BOT_TOKEN belum diset. Salin .env.example menjadi .env lalu isi token dari @BotFather."
        )

    allowed_users = parse_allowed_users(os.getenv("TELEGRAM_ALLOWED_USER_IDS"))
    local_api_url = os.getenv("TELEGRAM_LOCAL_API_URL", "").strip()

    builder = (
        Application.builder()
        .token(token)
        .connect_timeout(30.0)
        .read_timeout(180.0)
        .write_timeout(180.0)
        .pool_timeout(30.0)
    )
    if local_api_url:
        builder = builder.base_url(f"{local_api_url.rstrip('/')}/bot").local_mode(True)

    app = builder.build()
    app.bot_data["allowed_users"] = allowed_users
    app.bot_data["is_local_api"] = bool(local_api_url)

    app.add_handler(CommandHandler("start", cmd_start))
    app.add_handler(CommandHandler("myid", cmd_myid))
    app.add_handler(CommandHandler("mp3", cmd_mp3))
    app.add_handler(CallbackQueryHandler(handle_callback))
    app.add_handler(MessageHandler(filters.TEXT & ~filters.COMMAND, handle_message))

    logger.info("ShareDL Telegram Bot started (allowed_users=%s)", allowed_users or "ALL")
    app.run_polling(allowed_updates=Update.ALL_TYPES)


if __name__ == "__main__":
    main()
