import src.config as config
from src.command import (
    acc_page,
    an1cb,
    back_home,
    bola_date,
    bola_matches,
    btlvip_cmd,
    calculator_callback,
    callback_alert,
    callback_cancel,
    callback_msplayer,
    callback_noop,
    callback_streamings,
    callback_tv_play,
    cancel_payment,
    cb_help,
    cb_markdown,
    cb_notes,
    cbubstlang,
    cek_expired_cb,
    chat_gpt,
    chose_plan,
    closed_bot,
    closed_user,
    confirm_pay,
    contact_admins,
    del_userbot,
    eval_callback,
    general_plugins,
    get_bio,
    get_font,
    gpt_voice,
    hyt_download,
    kurang_tambah,
    mari_buat_userbot,
    moddycb,
    news_,
    next_font,
    nxtbmkg,
    page_acc,
    pm_warn,
    prev_font,
    prevnext_userbot,
    radio_callback_handler,
    refresh_cat,
    reset_costum_text,
    reset_emoji,
    reset_prefix,
    rest_anime,
    rest_comic,
    rest_donghua,
    restart_userbot,
    selected_topic,
    settings_language,
    token_cmd,
    tools_acc,
    tools_token,
    tools_userbot,
    trial_userbot,
    user_aggre,
    user_set_langs,
    viewchord,
    viewgempa,
)
from src.helpers import ButtonUtils, mycmd
from src.logs import logger


@mycmd(regex=ButtonUtils.get_pattern(), scope="bot")
async def _(client, message, langs):
    try:
        text = message.text
        print(text)
        button_key = ButtonUtils.get_key(text)
        if not button_key:
            return
        print(button_key)

        if button_key in ["buat_userbot", "buat_ulang_userbot", "lanjut_buat_userbot"]:
            return await mari_buat_userbot(client, message, langs)

        elif button_key in ["plan_pro", "plan_basic", "plan_lite"]:
            return await general_plugins(client, message, langs)

        elif button_key in ["btn_reset_emoji", "btn_reset_prefix", "btn_reset_text"]:
            if button_key == "btn_reset_emoji":
                return await reset_emoji(client, message, langs)
            elif button_key == "btn_reset_prefix":
                return await reset_prefix(client, message, langs)
            elif button_key == "btn_reset_text":
                return await reset_costum_text(client, message, langs)

        elif button_key == "btn_restart_ubot":
            return await restart_userbot(client, message, langs)

        elif button_key == "call_admins":
            return await contact_admins(client, message, langs)

        elif button_key == "btn_token":
            return await token_cmd(client, message, langs)
        elif button_key == "btn_bahasa":
            return await settings_language(client, message, langs)
        elif button_key == "name":
            return await user_set_langs(client, message, langs)
        elif button_key == "btn_trial":
            return await trial_userbot(client, message, langs)

    except Exception:
        raise


@mycmd(callback=True, scope="bot")
async def _(client, callback, langs):
    try:
        query = callback.data
        logger.info(f"Name callback query: {query}")
        if query == "buttonclose":
            return await closed_bot(client, callback, langs)
        elif query == "owner_add_account":
            if callback.from_user.id not in config.SUDO_OWNERS:
                return await callback.answer("Akses ditolak.", show_alert=True)
            return await callback.answer(
                "Tambahkan hanya akun Telegram milik sendiri melalui proses resmi dan aman. Jangan kirim OTP, password 2FA, atau String Session ke chat."
            )
        elif query == "starthome":
            return await back_home(client, callback, langs)

        elif query.startswith("close"):
            return await closed_user(client, callback, langs)
        elif query.startswith("pm_tools"):
            return await pm_warn(client, callback, langs)
        elif query.startswith("getbio_"):
            return await get_bio(client, callback, langs)
        elif query.startswith("cb_"):
            return await cb_notes(client, callback, langs)
        elif query.startswith("get_font"):
            return await get_font(client, callback, langs)
        elif query.startswith("prev_font"):
            return await prev_font(client, callback, langs)
        elif query.startswith("next_font"):
            return await next_font(client, callback, langs)
        elif query.startswith("refresh_cat"):
            return await refresh_cat(client, callback, langs)
        elif query.startswith("bola_date"):
            return await bola_date(client, callback, langs)
        elif query.startswith("bola_matches"):
            return await bola_matches(client, callback, langs)
        elif query.startswith("restanime_"):
            return await rest_anime(client, callback, langs)
        elif query.startswith("restdonghua_"):
            return await rest_donghua(client, callback, langs)
        elif query.startswith("restcomic_"):
            return await rest_comic(client, callback, langs)
        elif query.startswith("news_"):
            return await news_(client, callback, langs)
        elif query.startswith("chatgpt_"):
            return await chat_gpt(client, callback, langs)
        elif query.startswith("gptvoice_"):
            return await gpt_voice(client, callback, langs)

        elif query == ("go_payment"):
            return await user_aggre(client, callback, langs)
        elif query.startswith("kurang") or query.startswith("tambah"):
            return await kurang_tambah(client, callback, langs)
        elif query.startswith("confirm"):
            if config.BOT_ID not in [8041331097, 8022645484, 8106473604]:
                return await confirm_pay(client, callback, langs)
            else:
                return await confirm_pay(client, callback, langs)
                # return await confirm_pay_cashify(client, callback, langs)
        elif query == ("batal_payment"):
            return await cancel_payment(client, callback, langs)

        elif query.startswith("del_ubot"):
            return await del_userbot(client, callback, langs)
        elif query.startswith("prev_ub") or query.startswith("next_ub"):
            return await prevnext_userbot(client, callback, langs)
        elif (
            query.startswith("get_otp")
            or query.startswith("get_phone")
            or query.startswith("get_faktor")
            or query.startswith("ub_deak")
            or query.startswith("deak_akun")
        ):
            return await tools_userbot(client, callback, langs)
        elif query.startswith("use_token") or query.startswith("revoke_token"):
            return await tools_token(client, callback, langs)

        elif query.startswith("markdown"):
            return await cb_markdown(client, callback, langs)
        elif query.startswith("help_"):
            return await cb_help(client, callback, langs)
        elif query.startswith("cek_masa_aktif"):
            return await cek_expired_cb(client, callback, langs)
        elif query.startswith("viewchord_"):
            return await viewchord(client, callback, langs)
        elif query.startswith("viewgempa_"):
            return await viewgempa(client, callback, langs)
        elif query.startswith("nxtbmkg_"):
            return await nxtbmkg(client, callback, langs)
        elif query.startswith("planusers"):
            return await chose_plan(client, callback, langs)
        elif query.startswith("alertcb_"):
            return await callback_alert(client, callback, langs)
        elif query.startswith("an1cb_"):
            return await an1cb(client, callback, langs)
        elif query.startswith("moddycb_"):
            return await moddycb(client, callback, langs)
        elif query.startswith("clccb "):
            return await calculator_callback(client, callback, langs)
        elif query.startswith("seltopic_"):
            return await selected_topic(client, callback, langs)

        elif query.startswith("tools_acc"):
            return await tools_acc(client, callback, langs)
        elif query.startswith("acc_page"):
            return await acc_page(client, callback, langs)
        elif query.startswith("bcpg_acc"):
            return await page_acc(client, callback, langs)
        elif query.startswith("cancel_task") or query.startswith("vctools"):
            return await callback_cancel(client, callback, langs)
        elif query.startswith("streaming_ctrl"):
            return await callback_streamings(client, callback, langs)
        elif query.startswith("dlyt_") or query.startswith("dlspot_"):
            return await hyt_download(client, callback, langs)
        elif query.startswith("msplay"):
            return await callback_msplayer(client, callback, langs)
        elif query == "noop":
            return await callback_noop(client, callback, langs)
        elif query.startswith("ubstlg"):
            return await cbubstlang(client, callback, langs)
        elif query.startswith("btlvip"):
            return await btlvip_cmd(client, callback, langs)
        elif query.startswith("execeval") or query.startswith("deleval"):
            return await eval_callback(client, callback, langs)
        elif (
            query.startswith("tv_src_")
            or query.startswith("tv_sub_")
            or query.startswith("tv_page_")
            or query.startswith("tv_play_")
            or query.startswith("tv_back_")
            or query.startswith("tv_ctrl_")
            or query.startswith("tv_close_")
        ):
            return await callback_tv_play(client, callback, langs)
        elif query.startswith("radioback_") or query.startswith("radioplay_"):
            return await radio_callback_handler(client, callback, langs)
    except Exception:
        pass
