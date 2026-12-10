# Created by Erion Nezha — © 2026 All rights reserved
"""RADAR P2 — bot i pavarur Telegram. Autobusi P2 i Tiranës live."""
import asyncio
import io
import logging
import os
import threading
from http.server import BaseHTTPRequestHandler, HTTPServer

from telegram import (InlineKeyboardButton, InlineKeyboardMarkup,
                      InputMediaPhoto, KeyboardButton, ReplyKeyboardMarkup,
                      Update, WebAppInfo)
from telegram.ext import (Application, CommandHandler, ContextTypes,
                          MessageHandler, filters)

import p2_bus

logging.basicConfig(level=logging.INFO,
                    format="%(asctime)s %(levelname)s %(message)s")
log = logging.getLogger("radar-p2")
TOKEN = os.environ.get("RADAR_P2_BOT_TOKEN", "")
ADMIN_ID = int(os.environ.get("ADMIN_ID", "0") or 0)

KB = ReplyKeyboardMarkup(
    [[KeyboardButton("🚌 Banka"), KeyboardButton("🚌 Lake View")],
     [KeyboardButton("🗺 Harta live"), KeyboardButton("🎬 Lëvizja")],
     [KeyboardButton("🧠 Raporti javor"),
      KeyboardButton("📍 Ku jam unë", request_location=True)]],
    resize_keyboard=True)


def is_admin(user):
    return bool(user and ADMIN_ID and user.id == ADMIN_ID)


async def _report(update, target_key):
    if not is_admin(update.effective_user):
        return
    try:
        text = await asyncio.to_thread(p2_bus.report, target_key)
        png = await asyncio.to_thread(p2_bus.render_map_png, target_key)
        await update.message.reply_photo(photo=io.BytesIO(png))
    except Exception:
        log.exception("report failed")
        text = "🚌 RADAR P2: leximi live dështoi tani, provo sërish pas pak."
    await update.message.reply_text(text, parse_mode="HTML")


async def cmd_start(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if not is_admin(update.effective_user):
        await update.message.reply_text(
            "◆ RADAR P2 — bot privat. Krijuar nga Erion Nezha.")
        return
    await update.message.reply_text(
        "◆ <b>RADAR P2</b> — autobusi yt live.\n"
        "Zgjidh me buton, ose dërgo vendndodhjen tënde.",
        parse_mode="HTML", reply_markup=KB)
    await update.message.reply_text(
        "◆ Mini-app premium:",
        reply_markup=InlineKeyboardMarkup([[InlineKeyboardButton(
            "◆ RADAR P2 Premium",
            web_app=WebAppInfo(url="https://radar-p2-live.netlify.app"))]]))


async def cmd_banka(update, context):
    await _report(update, "banka")


async def cmd_lakeview(update, context):
    await _report(update, "lakeview")


async def cmd_p2(update, context):
    if not is_admin(update.effective_user):
        return
    try:
        text = await asyncio.to_thread(p2_bus.report_line)
    except Exception:
        log.exception("p2 failed")
        text = "🚌 RADAR P2: leximi live dështoi tani, provo sërish pas pak."
    await update.message.reply_text(text, parse_mode="HTML")


async def cmd_harta(update, context):
    if not is_admin(update.effective_user):
        return
    try:
        png = await asyncio.to_thread(p2_bus.render_map_png)
        await update.message.reply_photo(photo=io.BytesIO(png))
    except Exception:
        log.exception("harta failed")
        await update.message.reply_text("🚌 RADAR P2: harta dështoi tani.")


async def cmd_leviz(update, context):
    if not is_admin(update.effective_user):
        return
    try:
        gif = await asyncio.to_thread(p2_bus.render_gif)
        await update.message.reply_animation(
            animation=io.BytesIO(gif),
            caption="🚌 RADAR P2 — autobusët në lëvizje (pozicione live).")
    except Exception:
        log.exception("leviz failed")
        await update.message.reply_text("🚌 RADAR P2: animacioni dështoi tani.")


async def cmd_live(update, context):
    if not is_admin(update.effective_user):
        return
    try:
        png = await asyncio.to_thread(p2_bus.render_map_png)
        msg = await update.message.reply_photo(
            photo=io.BytesIO(png),
            caption="🚌 RADAR P2 LIVE — përditësohet vetë çdo 30 sekonda.")
    except Exception:
        log.exception("live failed")
        return

    async def _refresh():
        for _ in range(20):
            await asyncio.sleep(30)
            try:
                new_png = await asyncio.to_thread(p2_bus.render_map_png)
                await msg.edit_media(InputMediaPhoto(
                    media=io.BytesIO(new_png),
                    caption="🚌 RADAR P2 LIVE — përditësohet vetë çdo 30 sekonda."))
            except Exception:
                break

    asyncio.create_task(_refresh())


async def cmd_grafiku(update, context):
    if not is_admin(update.effective_user):
        return
    target = "banka" if (context.args and context.args[0].lower() == "banka") else "lakeview"
    try:
        png = await asyncio.to_thread(p2_bus.render_eta_chart, target)
        await update.message.reply_photo(photo=io.BytesIO(png))
    except Exception:
        log.exception("grafiku failed")
        await update.message.reply_text("🚌 RADAR P2: grafiku dështoi tani.")


async def cmd_linija(update, context):
    if not is_admin(update.effective_user):
        return
    if not context.args or not context.args[0].isdigit():
        await update.message.reply_text(
            "Përdorimi: /linja <viewid> (P2 është 191).")
        return
    try:
        text = await asyncio.to_thread(p2_bus.report_view, int(context.args[0]))
    except Exception:
        log.exception("linja failed")
        text = "🚌 RADAR P2: leximi i linjës dështoi tani."
    await update.message.reply_text(text, parse_mode="HTML")


async def cmd_raport(update, context):
    if not is_admin(update.effective_user):
        return
    await update.message.reply_text(
        await asyncio.to_thread(p2_bus.weekly_report), parse_mode="HTML")


async def on_button(update, context):
    label = (update.message.text or "").strip()
    if label == "🚌 Banka":
        await _report(update, "banka")
    elif label == "🚌 Lake View":
        await _report(update, "lakeview")
    elif label == "🗺 Harta live":
        await cmd_harta(update, context)
    elif label == "🎬 Lëvizja":
        await cmd_leviz(update, context)
    elif label == "🧠 Raporti javor":
        await cmd_raport(update, context)


async def on_location(update, context):
    if not is_admin(update.effective_user):
        return
    msg = update.effective_message
    loc = msg.location if msg else None
    if not loc:
        return
    try:
        text = await asyncio.to_thread(p2_bus.report_at, loc.latitude, loc.longitude)
        png = await asyncio.to_thread(
            lambda: p2_bus.render_map_png(pin=(loc.latitude, loc.longitude)))
        await msg.reply_photo(photo=io.BytesIO(png))
    except Exception:
        log.exception("location failed")
        text = "🚌 RADAR P2: leximi live dështoi tani, provo sërish pas pak."
    await msg.reply_text(text, parse_mode="HTML")


async def alarm_loop(app):
    while True:
        try:
            messages = await asyncio.to_thread(p2_bus.alarm_check)
            for text, voice_text, target_key in messages:
                weather = await asyncio.to_thread(p2_bus.weather_text)
                if weather:
                    text = text + "\n" + weather
                await app.bot.send_message(ADMIN_ID, text, parse_mode="HTML")
                try:
                    audio = await p2_bus.synthesize_voice(voice_text)
                    await app.bot.send_voice(ADMIN_ID, voice=io.BytesIO(audio))
                except Exception:
                    log.exception("voice failed")
                try:
                    png = await asyncio.to_thread(p2_bus.render_map_png, target_key)
                    await app.bot.send_photo(ADMIN_ID, photo=io.BytesIO(png))
                except Exception:
                    log.exception("alarm map failed")
        except Exception:
            log.exception("alarm loop failed")
        await asyncio.sleep(60)


async def post_init(app):
    asyncio.create_task(alarm_loop(app))


class Health(BaseHTTPRequestHandler):
    def do_GET(self):
        body = b'{"status":"ok","bot":"radar-p2"}'
        self.send_response(200)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def log_message(self, *args):
        pass


def main():
    if not TOKEN:
        raise SystemExit("Mungon RADAR_P2_BOT_TOKEN në env.")
    port = int(os.environ.get("PORT", "10000"))
    threading.Thread(
        target=lambda: HTTPServer(("0.0.0.0", port), Health).serve_forever(),
        daemon=True).start()
    app = Application.builder().token(TOKEN).post_init(post_init).build()
    app.add_handler(CommandHandler("start", cmd_start))
    app.add_handler(CommandHandler("banka", cmd_banka))
    app.add_handler(CommandHandler("lakeview", cmd_lakeview))
    app.add_handler(CommandHandler("p2", cmd_p2))
    app.add_handler(CommandHandler("harta", cmd_harta))
    app.add_handler(CommandHandler("leviz", cmd_leviz))
    app.add_handler(CommandHandler("live", cmd_live))
    app.add_handler(CommandHandler("grafiku", cmd_grafiku))
    app.add_handler(CommandHandler("linja", cmd_linija))
    app.add_handler(CommandHandler("p2raport", cmd_raport))
    app.add_handler(MessageHandler(
        filters.Regex(r"^(🚌 Banka|🚌 Lake View|🗺 Harta live|🎬 Lëvizja|🧠 Raporti javor)$"),
        on_button))
    app.add_handler(MessageHandler(filters.LOCATION, on_location))
    log.info("◆ RADAR P2 bot i pavarur u ndez.")
    app.run_polling(bootstrap_retries=100, poll_interval=2.0)


if __name__ == "__main__":
    main()
