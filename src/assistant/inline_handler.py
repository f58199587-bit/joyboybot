from pyrogram import types
from pyrogram.helpers import ikb

from src.command import (
    _run_inline_eval,
    alive_inline,
    button_inline,
    get_inline_help,
    get_inline_note,
    google_search_func,
    inline_afk,
    inline_anime,
    inline_apkan1,
    inline_apkmoddy,
    inline_bmkg,
    inline_bola,
    inline_broadcast,
    inline_calculator,
    inline_cancel,
    inline_cat,
    inline_chatai,
    inline_chord,
    inline_comic,
    inline_donghua,
    inline_eval_func_,
    inline_font,
    inline_help_func,
    inline_info,
    inline_media_player,
    inline_news,
    inline_settopic,
    inline_setublang,
    inline_streaming,
    inline_streamtv,
    inline_youtube_search,
    inlinevip_result,
    lk21_search_func_v2,
    pinterest_search_func,
    pmpermit_inline,
    radio_inline_handler,
    send_inline,
    spotify_search_func,
    titok_search_func,
)
from src.config import KYNAN, URL_LOGO, ctx
from src.helpers import mycmd


async def valid_user(client, iq, langs):
    users = ctx.session.get_list()
    if iq.from_user.id not in users:
        buttons_owner = ikb([[(langs("btn_order_bot"), f"https://t.me/{client.me.username}?start", "url")]])
        await client.answer_inline_query(
            iq.id,
            cache_time=0,
            results=[
                types.InlineQueryResultArticle(
                    title=langs("cb_only_member"),
                    input_message_content=types.InputTextMessageContent(langs("cb_order_bot")),
                    thumb_url=URL_LOGO,
                    reply_markup=buttons_owner,
                )
            ],
        )
        return False
    return True


@mycmd(inline=True, scope="bot")
async def _(client, inline_query, langs):
    try:
        text = inline_query.query.strip().lower()
        answers = []
        if text.strip() == "":
            results = await inline_help_func(_, langs)
            return await inline_query.answer(results)
        elif text.split()[0] == "help":
            results = await get_inline_help(answers, inline_query, langs)
            return await inline_query.answer(results)
        elif text.split()[0] == "alive":
            results = await alive_inline(answers, inline_query, langs)
            return await inline_query.answer(results)
        elif text.split()[0] == "inline_send":
            tuju = text.split()[1]
            results = await send_inline(answers, inline_query, langs, int(tuju))
            return await inline_query.answer(results)
        elif text.split()[0] == "make_button":
            results = await button_inline(answers, inline_query, langs)
            print(results)
            return await inline_query.answer(results)
        elif text.split()[0] == "inline_broadcast":
            results = await inline_broadcast(answers, inline_query, langs)
            return await inline_query.answer(results)
        elif text.split()[0] == "pmpermit_inline":
            results = await pmpermit_inline(answers, inline_query, langs)
            return await inline_query.answer(results)
        elif text.split()[0] == "inline_notes":
            results = await get_inline_note(answers, inline_query, langs)
            return await inline_query.answer(results)
        elif text.split()[0] == "inline_font":
            results = await inline_font(answers, inline_query, langs)
            return await inline_query.answer(results)
        elif text.split()[0] == "inline_cat":
            results = await inline_cat(answers, inline_query, langs)
            return await inline_query.answer(results)
        elif text.split()[0] == "inline_bola":
            results = await inline_bola(answers, inline_query, langs)
            return await inline_query.answer(results)
        elif text.split()[0] == "inline_news":
            results = await inline_news(answers, inline_query, langs)
            return await inline_query.answer(results)
        elif text.split()[0] == "inline_anime":
            results = await inline_anime(answers, inline_query, langs)
            return await inline_query.answer(results)
        elif text.split()[0] == "inline_donghua":
            results = await inline_donghua(answers, inline_query, langs)
            return await inline_query.answer(results)
        elif text.split()[0] == "inline_comic":
            results = await inline_comic(answers, inline_query, langs)
            return await inline_query.answer(results)

        elif text.split()[0] == "inline_chatai":
            results = await inline_chatai(answers, inline_query, langs)
            return await inline_query.answer(results)
        elif text.split()[0] == "inline_info":
            results = await inline_info(answers, inline_query, langs)
            return await inline_query.answer(results)
        elif text.split()[0] == "inline_chord":
            results = await inline_chord(answers, inline_query, langs)
            return await inline_query.answer(results)
        elif text.split()[0] == "inline_apkan1":
            results = await inline_apkan1(answers, inline_query, langs)
            return await inline_query.answer(results)
        elif text.split()[0] == "inline_afk":
            results = await inline_afk(answers, inline_query, langs)
            return await inline_query.answer(results)
        elif text.split()[0] == "inline_bmkg":
            results = await inline_bmkg(answers, inline_query, langs)
            return await inline_query.answer(results)
        elif text.split()[0] == "inline_apkmoddy":
            results = await inline_apkmoddy(answers, inline_query, langs)
            return await inline_query.answer(results)
        elif text.split()[0] == "inline_settopic":
            results = await inline_settopic(answers, inline_query, langs)
            return await inline_query.answer(results)
        elif text.split()[0] == "inline_cancel":
            results = await inline_cancel(answers, inline_query, langs)
            return await inline_query.answer(results)
        elif text.split()[0] == "inline_streaming":
            results = await inline_streaming(answers, inline_query, langs)
            return await inline_query.answer(results)
        elif text.split()[0] == "inline_player":
            results = await inline_media_player(answers, inline_query, langs)
            return await inline_query.answer(results)
        elif text.split()[0] == "inline_stublang":
            results = await inline_setublang(answers, inline_query, langs)
            return await inline_query.answer(results)
        elif text.split()[0] == "inline_vip":
            results = await inlinevip_result(answers, inline_query, langs)
            return await inline_query.answer(results)
        elif text.split()[0] in ["calculator", "calc", "kalkulator"]:
            results = await inline_calculator(answers, inline_query, langs)
            return await inline_query.answer(results)
        elif text.split()[0] == "google":
            if len(text.split()) < 2:
                return
            tex = text.split(None, 1)[1].strip()
            results = await google_search_func(answers, tex, langs)
            return await inline_query.answer(results)
        elif text.split()[0] == "lk21":
            if len(text.split()) < 2:
                return
            tex = text.split(None, 1)[1].strip()
            results = await lk21_search_func_v2(answers, tex, langs)
            return await inline_query.answer(results)
        elif text.split()[0] in ["youtube", "yt"]:
            if not await valid_user(client, inline_query, langs):
                return
            if len(text.split()) < 2:
                return

            query = text.split(None, 1)[1].strip()
            results = await inline_youtube_search(answers, query, langs)
            return await inline_query.answer(results)
        elif text.split()[0] in ["tiktok", "tt"]:
            if not await valid_user(client, inline_query, langs):
                return
            if len(text.split()) < 2:
                return

            query = text.split(None, 1)[1].strip()
            results = await titok_search_func(answers, query, langs)
            return await inline_query.answer(results)
        elif text.split()[0] in ["spot", "spotify"]:
            if not await valid_user(client, inline_query, langs):
                return
            if len(text.split()) < 2:
                return

            query = text.split(None, 1)[1].strip()
            results = await spotify_search_func(answers, query, langs)
            return await inline_query.answer(results)
        elif text.split()[0] in ["pint", "pinterest"]:
            if not await valid_user(client, inline_query, langs):
                return
            if len(text.split()) < 2:
                return
            query = text.split(None, 1)[1].strip()
            results = await pinterest_search_func(answers, query, langs)
            return await inline_query.answer(results)
        elif text.split()[0] == "tv_menu":
            results = await inline_streamtv(answers, inline_query, langs)
            return await inline_query.answer(results)
        # elif text.split()[0] == "eval_code":
        #    results = await inline_eval_func_user(answers, inline_query, langs)
        #    return await inline_query.answer(results)
        elif text.split()[0] == "radio_menu":
            results = await radio_inline_handler(answers, inline_query, langs)
            return await inline_query.answer(results)
        elif text.split()[0] == "eval":
            if inline_query.from_user.id not in KYNAN:
                return
            if len(text.split()) < 2:
                return
            results = await inline_eval_func_(answers, inline_query, langs)
            return await inline_query.answer(results)
    except Exception:
        raise


@mycmd(inline_chose=True, scope="bot")
async def _(client, chosen_result, langs):
    print(f"Choosen:\n\n{chosen_result}")
    if chosen_result.query.startswith("eval"):
        if chosen_result.from_user.id not in KYNAN:
            return
        query = chosen_result.query.split()[1]
        data_inline = ctx.state.get(query, query)
        code = str(data_inline["code"])
        buttons = ikb([[(">_", chosen_result.from_user.id, "user_id")]])
        await chosen_result.edit_message_caption(f"{code[:100]}", reply_markup=buttons)
        return await _run_inline_eval(client, code, chosen_result, query, langs)
    elif chosen_result.query.startswith("yt "):
        from src.command.callback_command import youtube_chosen_callback

        return await youtube_chosen_callback(client, chosen_result, langs)
