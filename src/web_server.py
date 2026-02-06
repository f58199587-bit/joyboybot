import asyncio
import base64
import logging
import os
import re
import socket
from datetime import datetime, timedelta

import uvicorn
from bs4 import BeautifulSoup
from dateutil.relativedelta import relativedelta
from fastapi import Body, FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import HTMLResponse, PlainTextResponse
from fastapi.staticfiles import StaticFiles
from fastapi.templating import Jinja2Templates
from pyrogram.helpers import kb

from src.command.autobc_command import text_autogcast
from src.command.clone_command import update_profile
from src.command.pmpermit_command import LIMIT as DEFAULT_PM_LIMIT
from src.config import (
    AKSES_DEPLOY,
    API_MAELYN,
    DEVS,
    HELPABLE,
    LOG_SELLER,
    SAWERIA_EMAIL,
    SAWERIA_USERID,
    WaktuJakarta,
    ctx,
)
from src.helpers import (
    ImageGenerator,
    LanguageLoader,
    MessageHelpers,
    SaweriaScraper,
    Tools,
)
from src.logs import logger

logging.getLogger("uvicorn.access").setLevel(logging.WARNING)

app = FastAPI()

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

if not os.path.exists("src/assets"):
    os.makedirs("src/assets")
app.mount("/assets", StaticFiles(directory="src/assets"), name="src/assets")

templates = Jinja2Templates(directory="src/templates")

web_transactions = {}


def get_ui_string(key, lang, default):
    try:
        val = LanguageLoader.get_string(key, lang)
        if val == key:
            return default
        return val
    except:
        return default


def simple_markdown_to_html(text):
    if not text:
        return ""
    text = text.replace("<blockquote expandable>", "<div class='quote'>").replace("</blockquote>", "</div>")
    text = text.replace("<blockquote>", "<div class='quote'>")
    text = re.sub(r"\*\*(.*?)\*\*", r"<b>\1</b>", text)
    text = re.sub(r"`(.*?)`", r"<code>\1</code>", text)
    text = text.replace("\n", "<br>")
    return text


def is_port_in_use(port: int) -> bool:
    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as s:
        return s.connect_ex(("localhost", port)) == 0


@app.get("/api/get_help")
async def get_help_data(user_id: int):
    lang_code = await ctx.db.get_var(user_id, "self_langs") or "gaul"
    user_theme = await ctx.db.get_var(user_id, "web_themes") or "dark"
    text_help = await ctx.db.get_var(user_id, "text_help") or "NavyUbot"

    ui_strings = {
        "title_docs": get_ui_string("web_title_docs", lang_code, "Dokumentasi"),
        "title_features": get_ui_string("web_title_features", lang_code, "Pengaturan Fitur"),
        "title_langs": get_ui_string("web_title_langs", lang_code, "Bahasa"),
        "title_buy": get_ui_string("buat_userbot", lang_code, "Beli Plan"),
        "btn_back": get_ui_string("web_btn_back", lang_code, "⬅ Kembali"),
        "loading": get_ui_string("web_loading", lang_code, "Memuat data..."),
        "nav_docs": get_ui_string("web_nav_docs", lang_code, "Docs"),
        "nav_feat": get_ui_string("web_nav_feat", lang_code, "Fitur"),
        "nav_lang": get_ui_string("web_nav_lang", lang_code, "Bahasa"),
        "nav_buy": get_ui_string("web_nav_buy", lang_code, "Beli"),
        "pay_select_plan": get_ui_string("web_pay_select_plan", lang_code, "Pilih Paket"),
        "pay_duration": get_ui_string("web_pay_duration", lang_code, "Durasi (Bulan)"),
        "pay_price": get_ui_string("web_pay_price", lang_code, "Harga"),
        "pay_discount": get_ui_string("web_pay_discount", lang_code, "Diskon"),
        "pay_total": get_ui_string("web_pay_total", lang_code, "Total Bayar"),
        "pay_btn": get_ui_string("web_pay_btn", lang_code, "Buat QRIS Pembayaran"),
        "pay_waiting": get_ui_string("web_pay_waiting", lang_code, "Menunggu Pembayaran..."),
        "pay_success": get_ui_string("web_pay_success", lang_code, "Pembayaran Berhasil!"),
        "pay_failed": get_ui_string("web_pay_failed", lang_code, "Pembayaran Gagal/Expired"),
        "pay_scan_instruction": get_ui_string("web_pay_scan", lang_code, "Scan QRIS di bawah ini untuk membayar"),
        "pay_check_btn": get_ui_string("web_pay_check", lang_code, "Cek Status Pembayaran"),
        "plan_lite": get_ui_string("plan_lite", lang_code, "⚡ Paket Lite"),
        "plan_basic": get_ui_string("plan_basic", lang_code, "🧩 Paket Basic"),
        "plan_pro": get_ui_string("plan_pro", lang_code, "💎 Paket Pro"),
    }

    raw_plan_desc = get_ui_string("chose_plan", lang_code, "")
    plan_description = simple_markdown_to_html(raw_plan_desc)

    all_modules = []
    for module_id, data in HELPABLE.items():
        strings = data.get("strings", {}).get(lang_code) or data.get("strings", {}).get("gaul", {})
        cat_name = strings.get("category", "Uncategorized")
        mod_name = strings.get("name", module_id)
        mod_help_raw = strings.get("help", "No help available.")
        try:
            mod_help = mod_help_raw.format(".", text_help)
        except:
            mod_help = mod_help_raw
        mod_help = mod_help.replace("\n", "<br>").replace("`", "").replace("**", "")
        if data.get("is_pro", False):
            plan_level = "pro"
        elif data.get("is_basic", False):
            plan_level = "basic"
        else:
            plan_level = "lite"
        all_modules.append(
            {"id": module_id, "name": mod_name, "category": cat_name, "help": mod_help, "plan": plan_level}
        )

    return {
        "status": "success",
        "user_lang": lang_code,
        "user_theme": user_theme,
        "ui_strings": ui_strings,
        "plan_description": plan_description,
        "modules": all_modules,
    }


@app.get("/api/get_features_status")
async def get_features_status(user_id: int):
    if user_id not in ctx.session.get_list():
        lang_code = await ctx.db.get_var(user_id, "self_langs") or "gaul"
        msg = get_ui_string("cb_only_member", lang_code, "Maaf, fitur ini hanya untuk pengguna Userbot yang aktif.")
        return {"status": "forbidden", "message": msg}

    autoread_all = bool(await ctx.db.get_var(user_id, "READ_ALL"))
    autoread_pm = bool(await ctx.db.get_var(user_id, "READ_US"))
    autoread_gc = bool(await ctx.db.get_var(user_id, "READ_GC"))
    autoread_ch = bool(await ctx.db.get_var(user_id, "READ_CH"))
    autoread_bot = bool(await ctx.db.get_var(user_id, "READ_BOT"))
    autoread_mention = bool(await ctx.db.get_var(user_id, "READ_MENTION"))

    clone_status = bool(await ctx.db.get_var(user_id, "CLONED"))

    autorep = bool(await ctx.db.get_var(user_id, "CHATBOT_REPLY"))
    gruplog = bool(await ctx.db.get_var(user_id, "GRUPLOG"))

    pmpermit_status = bool(await ctx.db.get_var(user_id, "PMPERMIT"))
    pm_text = await ctx.db.get_var(user_id, "PMTEXT") or ""
    pm_warn = await ctx.db.get_var(user_id, "PMLIMIT") or DEFAULT_PM_LIMIT
    pm_fsub = await ctx.db.get_var(user_id, "PMSUB") or ""
    pm_inline = not bool(await ctx.db.get_var(user_id, "DISABLE_PMINLINE"))
    pm_autook = bool(await ctx.db.get_var(user_id, "AUTO_APPROVE"))

    afk_data = await ctx.db.get_var(user_id, "AFK")
    afk_status = bool(afk_data)
    afk_reason = afk_data.get("result", "") if afk_data else ""

    autobc_status = bool(await ctx.db.get_var(user_id, "AUTOBC"))
    userbot = ctx.session.get_session(user_id)
    if userbot:
        autobc_list_raw = await text_autogcast(userbot)
    else:
        autobc_list_raw = []
    autobc_list = [{"num": idx, "text": x} for idx, x in enumerate(autobc_list_raw)]

    autofw_status = bool(await ctx.db.get_var(user_id, "AUTOFW"))
    autofw_link = await ctx.db.get_var(user_id, "AUTOFW_GCAST_TEXT") or ""

    return {
        "status": "success",
        "autoread": {
            "all": autoread_all,
            "pm": autoread_pm,
            "gc": autoread_gc,
            "ch": autoread_ch,
            "bot": autoread_bot,
            "mention": autoread_mention,
        },
        "autorep": autorep,
        "gruplog": gruplog,
        "pmpermit": {
            "status": pmpermit_status,
            "text": pm_text,
            "warn": pm_warn,
            "fsub": pm_fsub,
            "inline": pm_inline,
            "autook": pm_autook,
        },
        "afk": {"status": afk_status, "reason": afk_reason},
        "autobc": {"status": autobc_status, "list": autobc_list},
        "autofw": {"status": autofw_status, "link": autofw_link},
        "clone": {"status": clone_status},
    }


@app.post("/api/feature/clone")
async def feature_clone(payload: dict = Body(...)):
    user_id = payload.get("user_id")
    action = payload.get("action")
    target_username = payload.get("target_username", "")

    if user_id not in ctx.session.get_list():
        return {"status": "error", "message": "Not a userbot member"}

    userbot = ctx.session.get_session(user_id)
    if not userbot:
        return {"status": "error", "message": "Userbot session not found"}

    try:
        if action == "clone":
            if not target_username:
                return {
                    "status": "error",
                    "message": "Username target harus diisi, pastikan anda memasukkan username pengguna bukan chat group atau channel",
                }

            target_user = await userbot.get_users(target_username)
            if target_user.id in DEVS:
                return {"status": "error", "message": "Tidak bisa clone akun developer"}

            if not await ctx.db.get_var(user_id, "CLONED"):
                me = userbot.me
                try:
                    photos_me = [p async for p in userbot.get_chat_photos("me")]
                    media = await userbot.download_media(photos_me[0].file_id)
                    foto = await Tools.upload_media(media, path=True)
                except Exception:
                    foto = ""

                data = {
                    "premium": me.is_premium,
                    "emoji_status": me.emoji_status.custom_emoji_id if me.is_premium else "",
                    "first_name": me.first_name,
                    "last_name": me.last_name or "",
                    "username": me.username or "",
                    "bio": (await userbot.get_chat("me")).bio or "",
                    "reply_color": (getattr(me.reply_color, "background_emoji_id", "") if me.is_premium else ""),
                    "color_reply": (
                        getattr(getattr(me.reply_color, "color", None), "name", "") if me.is_premium else ""
                    ),
                    "profile_color": (getattr(me.profile_color, "background_emoji_id", "") if me.is_premium else ""),
                    "color_profile": (
                        getattr(getattr(me.profile_color, "color", None), "name", "") if me.is_premium else ""
                    ),
                    "photo": foto,
                }
                await ctx.db.set_var(user_id, "CLONED", data)

            await update_profile(userbot, target_user)
            return {"status": "success", "message": "Clone berhasil!"}

        elif action == "restore":
            if not await ctx.db.get_var(user_id, "CLONED"):
                return {"status": "error", "message": "Tidak ada data asli yang tersimpan"}

            await update_profile(userbot, userbot, restore=True)
            return {"status": "success", "message": "Restore ke akun asli berhasil!"}

    except Exception as e:
        return {"status": "error", "message": f"Error: {str(e)}"}

    return {"status": "error", "message": "Action tidak valid"}


@app.post("/api/feature/pmpermit_config")
async def feature_pmpermit_config(payload: dict = Body(...)):
    user_id = payload.get("user_id")
    action = payload.get("action")
    value = payload.get("value")

    if user_id not in ctx.session.get_list():
        return {"status": "error", "message": "Not a userbot member"}

    if action == "toggle":
        if value:
            await ctx.db.set_var(user_id, "PMPERMIT", True)
        else:
            await ctx.db.remove_var(user_id, "PMPERMIT")

    elif action == "set_text":
        if not value:
            return {"status": "error", "message": "Text cannot be empty"}
        await ctx.db.set_var(user_id, "PMTEXT", value)

    elif action == "reset_text":
        await ctx.db.remove_var(user_id, "PMTEXT")

    elif action == "set_warn":
        if not str(value).isnumeric():
            return {"status": "error", "message": "Warn must be number"}
        await ctx.db.set_var(user_id, "PMLIMIT", int(value))

    elif action == "reset_warn":
        await ctx.db.remove_var(user_id, "PMLIMIT")

    elif action == "set_fsub":
        await ctx.db.set_var(user_id, "PMSUB", value)

    elif action == "reset_fsub":
        await ctx.db.remove_var(user_id, "PMSUB")

    elif action == "toggle_inline":
        if value:
            await ctx.db.remove_var(user_id, "DISABLE_PMINLINE")
        else:
            await ctx.db.set_var(user_id, "DISABLE_PMINLINE", True)

    elif action == "toggle_autook":
        if value:
            await ctx.db.set_var(user_id, "AUTO_APPROVE", True)
        else:
            await ctx.db.remove_var(user_id, "AUTO_APPROVE")

    return {"status": "success"}


@app.post("/api/feature/gruplog")
async def feature_gruplog(payload: dict = Body(...)):
    user_id = payload.get("user_id")
    action = payload.get("action")
    status = await ctx.db.get_var(user_id, "GRUPLOG")
    lang_code = await ctx.db.get_var(user_id, "self_langs") or "gaul"
    if action == "off":
        if not status:
            text = simple_markdown_to_html(
                get_ui_string("logs_already_off".format(ctx.bot.gagal), lang_code, "Logs already off!!")
            )
            return {"result": text}
        text = simple_markdown_to_html(
            get_ui_string("logs_disable".format(ctx.bot.gagal), lang_code, "Logs turn to off")
        )
        await ctx.db.remove_var(user_id, "GRUPLOG")
        return {"result": text}

    elif action == "on":
        if status:
            text = simple_markdown_to_html(
                get_ui_string("logs_already_on".format(ctx.bot.sukses), lang_code, "Logs already enable!!")
            )
            return {"result": text}
        userbot = ctx.session.get_session(user_id)
        if userbot is None:
            return {"result": "Please buy userbot first"}
        try:
            link = await Tools.create_logs(userbot)
            if "ERROR" in link:
                return {"result": link}
            text = simple_markdown_to_html(get_ui_string("logs_enable".format(userbot.sukses, link), lang_code, link))
        except Exception as er:
            return {"result": str(er)}


@app.post("/api/feature/afk")
async def feature_afk(payload: dict = Body(...)):
    user_id = payload.get("user_id")
    action = payload.get("action")
    reason = payload.get("reason", "I am AFK")

    if action == "on":
        if not reason:
            return {"status": "error", "message": "Alasan tidak boleh kosong"}
        value = {"type": "text", "file_id": "", "result": reason}
        await ctx.db.set_var(user_id, "AFK", value)
        return {"status": "success", "state": True}
    else:
        await ctx.db.remove_var(user_id, "AFK")
        return {"status": "success", "state": False}


@app.post("/api/feature/autobc/toggle")
async def feature_autobc_toggle(payload: dict = Body(...)):
    user_id = payload.get("user_id")
    state = payload.get("state")

    if state:
        msgs = await ctx.db.get_var(user_id, "AUTO_GCAST")
        if not msgs:
            return {"status": "error", "message": "Daftar Broadcast kosong!"}
        await ctx.db.set_var(user_id, "AUTOBC", True)
        return {"status": "success", "state": True}
    else:
        await ctx.db.remove_var(user_id, "AUTOBC")
        return {"status": "success", "state": False}


@app.post("/api/feature/autobc/add_text")
async def feature_autobc_add(payload: dict = Body(...)):
    user_id = payload.get("user_id")
    text = payload.get("text")
    if not text:
        return {"status": "error"}

    try:
        ubot = ctx.session.get_session(user_id)
        if ubot:
            sent = await ubot.send_message("me", text)
            auto_text = await ctx.db.get_var(user_id, "AUTO_GCAST") or []
            auto_text.append({"type": "text", "message_id": sent.id})
            await ctx.db.set_var(user_id, "AUTO_GCAST", auto_text)
            return {"status": "success"}
    except Exception as e:
        return {"status": "error", "message": str(e)}
    return {"status": "error", "message": "Please buy Userbot first!!"}


@app.post("/api/feature/autobc/delete")
async def feature_autobc_delete(payload: dict = Body(...)):
    user_id = payload.get("user_id")
    index = payload.get("index")
    try:
        auto_text = await ctx.db.get_var(user_id, "AUTO_GCAST") or []
        if 0 <= index < len(auto_text):
            auto_text.pop(index)
            await ctx.db.set_var(user_id, "AUTO_GCAST", auto_text)
            return {"status": "success"}
        return {"status": "error", "message": "Index invalid"}
    except:
        return {"status": "error"}


@app.post("/api/feature/autofw")
async def feature_autofw_func(payload: dict = Body(...)):
    user_id = payload.get("user_id")
    action = payload.get("action")
    value = payload.get("value")

    if action == "set":
        await ctx.db.set_var(user_id, "AUTOFW_GCAST_TEXT", value)
        return {"status": "success"}

    elif action == "toggle":
        if value:
            link = await ctx.db.get_var(user_id, "AUTOFW_GCAST_TEXT")
            if not link:
                return {"status": "error", "message": "Link belum diset!"}
            await ctx.db.set_var(user_id, "AUTOFW", True)
            return {"status": "success", "state": True}
        else:
            await ctx.db.remove_var(user_id, "AUTOFW")
            return {"status": "success", "state": False}


@app.post("/api/ai/chat")
async def feature_ai_chat(payload: dict = Body(...)):
    model = payload.get("model")
    prompt = payload.get("prompt")
    print(prompt)

    headers = {"mg-apikey": API_MAELYN}
    result_text = "Error fetching AI response."

    try:
        if model == "chatgpt":
            params = {
                "q": prompt,
                "roleplay": "Kamu adalah asisten paling canggih yang berbahasa Indonesia gaul, dan jangan gunakan bahasa inggris sebelum saya memulai duluan . Kamu juga pandai dalam berbagai hal berhungan dengan ngoding",
            }
            r = await Tools.fetch.get("https://api.maelyn.sbs/api/gptrp", headers=headers, params=params)
            if r.status_code == 200:
                result_text = r.json().get("result", "No result")
                print(result_text)

        elif model == "gemini":
            params = {"q": prompt}
            r = await Tools.fetch.get("https://api.maelyn.sbs/api/gemini/chat", headers=headers, params=params)
            if r.status_code == 200:
                result_text = r.json().get("result", "No result")

        elif model == "blackbox":
            params = {"q": prompt}
            r = await Tools.fetch.get("https://api.maelyn.sbs/api/blackbox/chat", headers=headers, params=params)
            if r.status_code == 200:
                result_text = r.json().get("result", "No result")

        elif model == "deepseek":
            params = {
                "q": prompt,
                "roleplay": "Kamu adalah asisten paling canggih yang berbahasa Indonesia gaul, dan jangan gunakan bahasa inggris sebelum saya memulai duluan",
                "uuid": "",
            }
            r = await Tools.fetch.get("https://api.maelyn.sbs/api/deepseek/chat", headers=headers, params=params)
            if r.status_code == 200:
                result_text = r.json()["result"].get("content")

        elif model == "metaai":
            params = {
                "q": prompt,
            }
            r = await Tools.fetch.get("https://api.maelyn.sbs/api/metaai/chat", headers=headers, params=params)
            if r.status_code == 200:
                result_text = r.json().get("result", "No result")

        elif model == "bing":
            params = {"q": prompt}
            r = await Tools.fetch.get("https://api.maelyn.sbs/api/bing/chat", headers=headers, params=params)
            if r.status_code == 200:
                data = r.json()
                if data.get("status") == "Success":
                    result_text = data.get("result", "No result")
                else:
                    result_text = "Error: " + data.get("message", "Unknown error")

    except Exception as e:
        result_text = f"Error: {str(e)}"

    return {"result": simple_markdown_to_html(result_text)}


@app.post("/api/tools/search")
async def feature_tools_search(payload: dict = Body(...)):
    tool = payload.get("tool")
    query = payload.get("query")

    try:
        if tool == "alkitab":
            url = f"https://alkitab.me/search?q={query}"
            r = await Tools.fetch.get(url)
            if r.status_code == 200:
                soup = BeautifulSoup(r.text, "html.parser")
                result_list = []
                for div in soup.find_all("div", class_="vw"):
                    a_tag = div.find("a")
                    p_tag = div.find("p")
                    if a_tag and p_tag:
                        result_list.append(f"<b>{a_tag.get_text(strip=True)}</b>\n{p_tag.get_text(strip=True)}")

                if not result_list:
                    return {"result": "Tidak ditemukan."}
                return {"result": "<br><br>".join(result_list)}

        elif tool == "zodiak":
            url = f"https://api.siputzx.my.id/api/primbon/zodiak?zodiak={query}"
            r = await Tools.fetch.get(url)
            if r.status_code == 200:
                d = r.json()
                if d.get("status"):
                    z = d["data"]
                    res = f"""
                    <b>Zodiak:</b> {z['zodiak']}<br>
                    <b>Nomor:</b> {z['nomor_keberuntungan']}<br>
                    <b>Aroma:</b> {z['aroma_keberuntungan']}<br>
                    <b>Planet:</b> {z['planet_yang_mengitari']}<br>
                    <b>Warna:</b> {z['warna_keberuntungan']}<br>
                    <b>Batu:</b> {z['batu_keberuntungan']}<br>
                    <b>Elemen:</b> {z['elemen_keberuntungan']}<br>
                    <b>Pasangan:</b> {z['pasangan_zodiak']}
                    """
                    return {"result": res}
            return {"result": "Zodiak tidak valid."}

        elif tool == "tafsir":
            url = f"https://api.siputzx.my.id/api/primbon/tafsirmimpi?mimpi={query}"
            r = await Tools.fetch.get(url)
            if r.status_code == 200:
                d = r.json().get("data")
                if d:
                    res = f"<b>Mimpi:</b> {d.get('keyword')}<br><b>Solusi:</b> {d.get('solusi')}<br><hr>"
                    if d.get("hasil"):
                        res += "<br>".join([f"• {x}" for x in d.get("hasil")])
                    return {"result": res}
            return {"result": "Mimpi tidak ditemukan."}

    except Exception as e:
        return {"result": f"Error: {str(e)}"}

    return {"result": "Unknown Tool"}


@app.post("/api/toggle_feature")
async def toggle_feature(payload: dict = Body(...)):
    user_id = payload.get("user_id")
    feature = payload.get("feature")
    state = payload.get("state")

    if not user_id or not feature:
        return {"status": "error"}

    key = None
    if feature == "autorep":
        key = "CHATBOT_REPLY"

    elif feature == "autoread_all":
        key = "READ_ALL"
    elif feature == "autoread_pm":
        key = "READ_US"
    elif feature == "autoread_gc":
        key = "READ_GC"
    elif feature == "autoread_ch":
        key = "READ_CH"
    elif feature == "autoread_bot":
        key = "READ_BOT"
    elif feature == "autoread_mention":
        key = "READ_MENTION"

    else:
        return {"status": "error"}

    if state:
        await ctx.db.set_var(user_id, key, True)
    else:
        await ctx.db.remove_var(user_id, key)
    return {"status": "success", "new_state": state}


@app.get("/api/get_languages")
async def get_languages_list():
    langs = LanguageLoader.get_all_languages()
    lang_list = []
    for code in langs:
        name = LanguageLoader.get_string("name", code)
        lang_list.append({"code": code, "name": name})
    return {"languages": lang_list}


@app.post("/api/set_language")
async def set_user_language(payload: dict = Body(...)):
    user_id = payload.get("user_id")
    lang_code = payload.get("lang_code")
    if user_id and lang_code:
        await ctx.db.set_var(user_id, "self_langs", lang_code)
        return {"status": "success"}
    return {"status": "error"}


@app.post("/api/ai/generate_image")
async def feature_ai_generate_image(payload: dict = Body(...)):
    model = payload.get("model", "bing")
    prompt = payload.get("prompt")

    if not prompt:
        return {"status": "error", "message": "Prompt tidak boleh kosong"}

    headers = {"mg-apikey": API_MAELYN}
    images = []

    try:
        if model == "bing":
            bing_creator = ImageGenerator(cookies_file_path="src/assets/bingai.txt")
            imgs = await bing_creator.generate(prompt)
            if imgs:
                for idx, img_url in enumerate(imgs[:4]):
                    images.append(
                        {
                            "url": img_url,
                            "filename": f"bing_ai_{int(datetime.now().timestamp())}_{idx}.jpg",
                            "source": "bing_ai",
                        }
                    )

        elif model == "cai":

            params = {"prompt": prompt}
            url = "https://api.maelyn.sbs/api/cai/createimage"

            response = await Tools.fetch.get(url, headers=headers, params=params)

            if response.status_code == 200:
                data = response.json()
                imgs = data.get("result", [])

                for idx, img_url in enumerate(imgs):
                    images.append(
                        {
                            "url": img_url,
                            "filename": f"character_ai_{int(datetime.now().timestamp())}_{idx}.jpg",
                            "source": "character_ai",
                        }
                    )

        elif model == "blackbox":

            params = {
                "prompt": prompt,
            }
            url = "https://api.maelyn.sbs/api/blackbox/imagine"

            response = await Tools.fetch.get(url, headers=headers, params=params)

            if response.status_code == 200:
                data = response.json()
                imgs = data["result"]["url"]
                images.append(
                    {"url": imgs, "filename": f"blackbox_{int(datetime.now().timestamp())}.jpg", "source": "blackbox"}
                )

        elif model == "realistic":

            url = (
                f"https://api.maelyn.sbs/api/txt2img/realistic?prompt={prompt}&resolution=Portrait&apikey={API_MAELYN}"
            )

            response = await Tools.fetch.get(url)

            if response.status_code == 200:
                data = response.json()
                imgs = data.get("result", [])

                images.append(
                    {"url": imgs, "filename": f"realistic_{int(datetime.now().timestamp())}.jpg", "source": "realistic"}
                )

        elif model == "startnest":

            params = {"prompt": prompt, "apikey": API_MAELYN}
            url = "https://api.maelyn.sbs/api/txt2img/startnest"

            response = await Tools.fetch.get(url, params=params)

            if response.status_code == 200:
                data = response.json()
                imgs = data.get("result", [])

                for idx, img_url in enumerate(imgs):
                    images.append(
                        {
                            "url": img_url,
                            "filename": f"startnest_{int(datetime.now().timestamp())}_{idx}.jpg",
                            "source": "startnest",
                        }
                    )

        if not images:
            return {"status": "error", "message": "Tidak ada gambar yang dihasilkan. Coba prompt yang berbeda."}

        images_with_base64 = []
        for img_data in images:
            try:

                img_response = await Tools.fetch.get(img_data["url"])
                if img_response.status_code == 200:
                    img_base64 = base64.b64encode(img_response.content).decode("utf-8")
                    img_data["base64"] = f"data:image/jpeg;base64,{img_base64}"
                    images_with_base64.append(img_data)
            except Exception as e:
                print(f"Error processing image {img_data['url']}: {e}")

                img_data["base64"] = None
                images_with_base64.append(img_data)

        return {
            "status": "success",
            "model": model,
            "images": images_with_base64,
            "count": len(images_with_base64),
            "prompt": prompt,
        }

    except Exception as e:
        return {"status": "error", "message": f"Error: {str(e)}"}


@app.post("/api/ai/audio_chat")
async def feature_ai_generate_audio(payload: dict = Body(...)):
    text = payload.get("prompt")
    voice = payload.get("voice", "alloy")

    if not text:
        return {"status": "error", "message": "Teks tidak boleh kosong"}

    if len(text) > 1000:
        return {"status": "error", "message": "Teks terlalu panjang. Maksimal 1000 karakter."}

    headers = {"mg-apikey": API_MAELYN}

    try:
        url = "https://api.maelyn.sbs/api/chatgpt/audio"
        params = {"q": text, "model": voice}

        response = await Tools.fetch.get(url, headers=headers, params=params)

        if response.status_code == 200:
            data = response.json()
            logger.info(data)

            result_data = data["result"]
            audio_url = result_data["url"]

            if not audio_url:
                return {"status": "error", "message": "Audio URL tidak ditemukan dalam response"}

            if not (audio_url.startswith("http://") or audio_url.startswith("https://")):
                return {"status": "error", "message": "URL audio tidak valid"}

            return {
                "status": "success",
                "voice": voice,
                "audio_url": audio_url,
                "text_length": len(text),
                "message": "Audio berhasil dibuat",
            }
        else:
            return {"status": "error", "message": f"Error API: Status {response.status_code}"}

    except Exception as e:
        return {"status": "error", "message": f"Error: {str(e)}"}


@app.post("/api/religi/quran")
async def feature_religi_quran(payload: dict = Body(...)):
    action = payload.get("action")
    query = payload.get("query", "")
    surah_number = payload.get("surah_number")

    try:
        if action == "search":

            response = await Tools.fetch.get("https://equran.id/api/v2/surat")
            if response.status_code == 200:
                surah_list = response.json()["data"]
                for surah_info in surah_list:
                    if surah_info["namaLatin"].lower() == query.lower():
                        return {
                            "status": "success",
                            "type": "surah_info",
                            "data": {
                                "number": surah_info["nomor"],
                                "name_arabic": surah_info["nama"],
                                "name_latin": surah_info["namaLatin"],
                                "total_ayat": surah_info["jumlahAyat"],
                                "place": surah_info["tempatTurun"],
                                "meaning": surah_info["arti"],
                                "description": surah_info["deskripsi"],
                                "audio": surah_info["audioFull"],
                            },
                        }
                return {"status": "error", "message": "Surah tidak ditemukan"}

        elif action == "get_surah":
            if surah_number:
                response = await Tools.fetch.get(f"https://equran.id/api/v2/surat/{surah_number}")
                if response.status_code == 200:
                    surah_data = response.json()["data"]

                    ayat_response = await Tools.fetch.get(f"https://equran.id/api/v2/surat/{surah_number}")
                    ayat_data = ayat_response.json()["data"]["ayat"] if ayat_response.status_code == 200 else []

                    return {
                        "status": "success",
                        "type": "surah_detail",
                        "data": {
                            "info": {
                                "number": surah_data["nomor"],
                                "name_arabic": surah_data["nama"],
                                "name_latin": surah_data["namaLatin"],
                                "total_ayat": surah_data["jumlahAyat"],
                                "place": surah_data["tempatTurun"],
                                "meaning": surah_data["arti"],
                                "description": surah_data["deskripsi"],
                                "audio": surah_data["audioFull"],
                            },
                            "ayat": ayat_data,
                        },
                    }
                return {"status": "error", "message": "Surah tidak ditemukan"}

        elif action == "list_surah":

            response = await Tools.fetch.get("https://equran.id/api/v2/surat")
            if response.status_code == 200:
                surah_list = []
                data = response.json()["data"]
                for surah_info in data:
                    surah_list.append(
                        {
                            "number": surah_info["nomor"],
                            "name_arabic": surah_info["nama"],
                            "name_latin": surah_info["namaLatin"],
                            "total_ayat": surah_info["jumlahAyat"],
                            "place": surah_info["tempatTurun"],
                            "meaning": surah_info["arti"],
                        }
                    )
                return {"status": "success", "type": "surah_list", "data": surah_list}

        elif action == "get_audio":

            if surah_number:
                response = await Tools.fetch.get(f"https://equran.id/api/v2/surat/{surah_number}")
                if response.status_code == 200:
                    surah_data = response.json()["data"]
                    audio_urls = surah_data["audioFull"]

                    audio_url = None
                    qori_name = None
                    for key, url in audio_urls.items():
                        if url:
                            audio_url = url
                            qori_name = url.split("audio-full/")[1].split("/")[0] if "audio-full/" in url else "Unknown"
                            break

                    if audio_url:
                        return {
                            "status": "success",
                            "type": "audio",
                            "data": {"url": audio_url, "qori": qori_name, "surah_name": surah_data["namaLatin"]},
                        }
                    return {"status": "error", "message": "Audio tidak tersedia"}

        return {"status": "error", "message": "Action tidak valid"}

    except Exception as e:
        return {"status": "error", "message": f"Error: {str(e)}"}


@app.post("/api/create_payment")
async def create_payment_api(payload: dict = Body(...)):
    user_id = payload.get("user_id")
    plan = payload.get("plan")
    month = int(payload.get("month", 1))

    if not user_id or user_id == 0:
        return {"status": "error", "message": "ID Pengguna tidak valid. Harap login ulang."}

    if plan == "lite":
        HARGA = 10000
    elif plan == "basic":
        HARGA = 20000
    elif plan == "is_pro":
        HARGA = 30000
    else:
        return {"status": "error", "message": "Invalid plan"}

    HARGA_DASAR = HARGA * month
    DISKON = 0
    if month >= 12:
        DISKON = 50000
    elif month >= 5:
        DISKON = 15000
    TOTAL_HARGA = HARGA_DASAR - DISKON

    PLAN_NAME = {"lite": "Lite", "basic": "Basic", "is_pro": "Pro"}.get(plan, "Unknown")
    item_name = f"Sewa Userbot {PLAN_NAME} {month} Months (Web)"

    try:
        saweria_manager = SaweriaScraper()
        user_name = "Web User"
        try:
            if ctx.bot:
                user = await ctx.bot.get_users(user_id)
                user_name = user.first_name
        except:
            pass

        qr_string, trx_id, _ = await saweria_manager.create_payment(
            user_id=SAWERIA_USERID,
            amount=TOTAL_HARGA,
            name=user_name,
            email=SAWERIA_EMAIL,
            message=item_name,
            creator_name="NavyUbot Web",
        )

        if not qr_string:
            return {"status": "error", "message": "Gagal membuat QRIS"}

        amount_raw = saweria_manager.get_amount(qr_string)
        hasil_expired = datetime.now(WaktuJakarta) + timedelta(minutes=5)

        web_transactions[trx_id] = {
            "user_id": user_id,
            "plan": plan,
            "month": month,
            "amount": amount_raw,
            "item_name": item_name,
            "expire_time": hasil_expired,
            "done": False,
        }

        return {
            "status": "success",
            "trx_id": trx_id,
            "qr_string": qr_string,
            "amount": amount_raw,
            "expired_at": hasil_expired.timestamp(),
        }
    except Exception as e:
        return {"status": "error", "message": str(e)}


@app.post("/api/check_payment")
async def check_payment_api(payload: dict = Body(...)):
    trx_id = payload.get("trx_id")
    if not trx_id or trx_id not in web_transactions:
        return {"status": "expired"}
    trans = web_transactions[trx_id]
    if trans["done"]:
        return {"status": "paid"}
    if datetime.now(WaktuJakarta) > trans["expire_time"]:
        del web_transactions[trx_id]
        return {"status": "expired"}
    datetime.now(WaktuJakarta)
    try:
        saweria_manager = SaweriaScraper()
        is_paid = await saweria_manager.check_paid_status(trx_id)
        if is_paid:
            trans["done"] = True
            user_id = trans["user_id"]
            plan = trans["plan"]
            month = trans["month"]
            item_name = trans["item_name"]
            amount_raw = trans["amount"]
            lang_code = await ctx.db.get_var(user_id, "self_langs") or "gaul"
            await ctx.db.set_var(user_id, "plan", plan)
            new_expire = datetime.now(WaktuJakarta) + relativedelta(months=month)
            await ctx.db.set_expired_date(user_id, new_expire)

            if user_id not in AKSES_DEPLOY:
                AKSES_DEPLOY.append(user_id)
            teks_sukses_user = f"**__✅ Pembayaran Web Berhasil Diterima.__**\n\n📝 **Detail:**\n• Item: {item_name}\n• Jumlah: {MessageHelpers.format_rupiah(amount_raw)}\n• ID: {trx_id}"
            teks_sukses_seller = f"**「 Pembayaran Web diterima 」**\n\n📝 **Detail:**\n• Item: {item_name}\n• Jumlah: {MessageHelpers.format_rupiah(amount_raw)}\n• ID: {trx_id}"
            try:
                if ctx.bot:
                    await ctx.bot.send_message(
                        user_id,
                        teks_sukses_user,
                        reply_markup=kb(
                            [[get_ui_string("lanjut_buat_userbot", lang_code, "✅ Continue Create Userbot")]],
                            resize_keyboard=True,
                            one_time_keyboard=True,
                        ),
                    )
                    await ctx.bot.send_message(LOG_SELLER, teks_sukses_seller)
            except Exception:
                pass
            del web_transactions[trx_id]
            return {"status": "paid"}
        return {"status": "pending"}
    except Exception as e:
        return {"status": "error", "message": str(e)}


@app.post("/api/set_theme")
async def set_theme(payload: dict = Body(...)):
    user_id = payload.get("user_id")
    theme = payload.get("theme")
    if user_id and theme:
        await ctx.db.set_var(user_id, "web_themes", theme)
        return {"status": "success", "theme": theme}
    return {"status": "error"}


@app.get("/", response_class=HTMLResponse)
async def read_root(request: Request):
    return templates.TemplateResponse("help.html", {"request": request})


@app.get("/robots.txt", response_class=PlainTextResponse)
def robots():
    return "User-agent: *\nAllow: /"


async def start_web_async():
    port = 8080
    if is_port_in_use(port):
        logger.warning(f"Port {port} is already in use.")
        return
    config = uvicorn.Config(app=app, host="127.0.0.1", port=port, log_level="info", loop="none")
    server = uvicorn.Server(config)
    try:
        await server.serve()
    except asyncio.CancelledError:
        logger.info("Web server stopped.")
