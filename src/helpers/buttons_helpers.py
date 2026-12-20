import asyncio
import re
from math import ceil
from typing import List, Optional, Tuple
from uuid import uuid4

from pyrogram.errors import QueryIdInvalid, RPCError
from pyrogram.helpers import ikb, kb
from pyrogram.types import WebAppInfo

from src.config import ctx
from src.logs import logger

from .language_helpers import LanguageLoader

COLUMN_SIZE = 4  # Controls the button number of height
NUM_COLUMNS = 2  # Controls the button number of width


def paginate_categories(page_n, module_dict, prefix, lang):
    categories_set = set()

    for data in module_dict.values():
        if "strings" in data:
            if lang in data["strings"]:
                cat = data["strings"][lang].get("category", "Uncategorized")
            else:
                cat = "Uncategorized"
            categories_set.add(cat)

    categories = sorted(categories_set)

    buttons = [
        (
            cat,
            f"{prefix}_category({cat},{page_n})",
        )
        for cat in categories
    ]

    pairs = [buttons[i : i + NUM_COLUMNS] for i in range(0, len(buttons), NUM_COLUMNS)]
    max_num_pages = ceil(len(pairs) / COLUMN_SIZE) if len(pairs) > 0 else 1
    modulo_page = page_n % max_num_pages

    if len(pairs) > COLUMN_SIZE:
        pairs = pairs[modulo_page * COLUMN_SIZE : COLUMN_SIZE * (modulo_page + 1)] + [
            (
                ("⬅️", f"{prefix}_catprev({modulo_page})"),
                ("➡️", f"{prefix}_catnext({modulo_page})"),
            )
        ]
    return pairs


def paginate_modules(page_n, module_dict, prefix, category, lang, langs):
    modules = []

    for module_id, data in module_dict.items():
        if "strings" in data:
            if lang in data["strings"]:
                module_name = data["strings"][lang].get("name", module_id)
            else:
                module_name = module_id

            modules.append(
                (
                    module_name,
                    f"{prefix}_module({module_name},{page_n},{category if category else 'all'})",
                )
            )

    modules.sort(key=lambda x: x[0])  # Sort by name

    pairs = [modules[i : i + NUM_COLUMNS] for i in range(0, len(modules), NUM_COLUMNS)]
    max_num_pages = ceil(len(pairs) / COLUMN_SIZE) if len(pairs) > 0 else 1
    modulo_page = page_n % max_num_pages

    nav_buttons = []
    if len(pairs) > COLUMN_SIZE:
        nav_buttons = [
            (
                (
                    "⬅️",
                    f"{prefix}_prev({modulo_page - 1 if modulo_page > 0 else max_num_pages - 1},{category if category else 'all'})",
                ),
                (
                    "➡️",
                    f"{prefix}_next({modulo_page + 1},{category if category else 'all'})",
                ),
            )
        ]

    back_button = []
    if category:
        back_button = [[(langs("btn_bckcat"), f"{prefix}_backcat({page_n})")]]
    else:
        back_button = [[(langs("btn_back"), f"{prefix}_help_back({page_n})")]]

    if len(pairs) > COLUMN_SIZE:
        pairs = pairs[modulo_page * COLUMN_SIZE : COLUMN_SIZE * (modulo_page + 1)] + nav_buttons + back_button
    else:
        pairs = pairs + back_button

    return pairs


async def auto_delete_message(client, chat_id, message_id, delay=300):
    try:
        await asyncio.sleep(delay)
        await ctx.db.remove_var(chat_id, "is_bot_pro")
        await ctx.db.remove_var(chat_id, "is_bot")
        await ctx.db.remove_var(chat_id, "is_bot_basic")
        await client.delete_messages(chat_id, message_id)
    except Exception:
        pass


class ButtonUtils:
    REGEX_PATTERN = None
    text_to_key_cache = {}
    button_keys = [
        "buat_userbot",
        "plan_lite",
        "plan_basic",
        "plan_pro",
        "call_admins",
        "btn_token",
        "btn_reset_emoji",
        "btn_reset_prefix",
        "btn_restart_ubot",
        "btn_reset_text",
        "btn_bahasa",
        "name",
        "lanjut_buat_userbot",
        "btn_trial",
        "btn_aggre",
        "btn_back",
    ]
    URL_PATTERN = re.compile(r"(?:https?://)?(?:www\.)?[a-zA-Z0-9.-]+(?:\.[a-zA-Z]{2,})+(?:[/?]\S+)?|tg://\S+")
    BUTTON_PATTERN = re.compile(r"\[(.*?)\|(.*?)\]")

    @staticmethod
    def is_url(text: str) -> bool:
        """Check if text is a URL."""
        # return bool(ButtonUtils.URL_PATTERN.match(text))
        return bool(re.search(ButtonUtils.URL_PATTERN, text))

    @staticmethod
    def is_number(text: str) -> bool:
        """Check if text is a number."""
        return text.isdigit()

    @staticmethod
    def is_copy(text: str) -> bool:
        pattern = r"copy:"

        return bool(re.search(pattern, text))

    @staticmethod
    def is_alert(text: str) -> bool:
        pattern = r"alert:"

        return bool(re.search(pattern, text))

    @staticmethod
    def is_web(text: str) -> bool:
        pattern = r"web:"

        return bool(re.search(pattern, text))

    @staticmethod
    def cek_tg(text):
        tg_pattern = r"https?:\/\/files\.catbox\.moe\/\S+"
        match = re.search(tg_pattern, text)

        if match:
            tg_link = match.group(0)
            non_tg_text = text.replace(tg_link, "").strip()
            return tg_link, non_tg_text
        else:
            return (None, text)

    @staticmethod
    def parse_msg_buttons(texts: str) -> Tuple[str, List[List]]:
        btn = []
        for z in ButtonUtils.BUTTON_PATTERN.findall(texts):
            text, url = z
            urls = url.split("|")
            url = urls[0]
            if len(urls) > 1:
                btn[-1].append([text, url])
            else:
                btn.append([[text, url]])

        txt = texts
        for z in re.findall(r"\[.+?\|.+?\]", texts):
            txt = txt.replace(z, "")

        return txt.strip(), btn

    @staticmethod
    async def create_button(text: str, data: str, with_suffix: str = ""):
        data = data.strip()
        if ButtonUtils.is_web(data):
            data_url = data.replace("web:", "")
            return (text, WebAppInfo(url=data_url), "web_app")
        if ButtonUtils.is_url(data):
            return (text, data, "url")
        if ButtonUtils.is_number(data):
            return (text, int(data), "user_id")
        if ButtonUtils.is_copy(data):
            return (text, data.replace("copy:", ""), "copy_text")
        if ButtonUtils.is_alert(data):
            alert_text = data.replace("alert:", "")
            uniq = str(uuid4().int)[:8]
            await ctx.db.set_var(int(uniq), int(uniq), alert_text)
            cb_data = f"alertcb_{int(uniq)}"
            return (text, cb_data, "callback_data")
        return (
            text,
            f"{data}_{with_suffix}" if with_suffix else data,
        )

    @staticmethod
    async def create_inline_keyboard(buttons: List[List], suffix: str = ""):
        keyboard = []
        for row in buttons:
            if len(row) > 1:
                keyboard.append([await ButtonUtils.create_button(text, data, suffix) for text, data in row])
            else:
                text, data = row[0]
                keyboard.append([await ButtonUtils.create_button(text, data, suffix)])
        return ikb(keyboard)

    @staticmethod
    def start_menu(user_id: int, langs) -> kb:
        if not ctx.session.get_session(user_id):
            common_buttons = [
                [langs("buat_userbot"), langs("btn_trial")],
                [(langs("plan_lite")), (langs("plan_basic")), (langs("plan_pro"))],
                [langs("call_admins"), (langs("btn_bahasa"))],
                [langs("btn_token")],
            ]
        else:
            common_buttons = [
                [langs("btn_token")],
                [
                    (langs("btn_reset_emoji")),
                    (langs("btn_reset_prefix")),
                ],
                [
                    (langs("btn_restart_ubot")),
                    (langs("btn_reset_text")),
                ],
                [langs("call_admins"), (langs("btn_bahasa"))],
            ]
        return kb(common_buttons, resize_keyboard=True, one_time_keyboard=True)

    @staticmethod
    def userbot_list(user_id, count, total_count):
        buttons = []

        nav_buttons = []
        if count > 0:
            nav_buttons.append(("❮", f"prev_ub {count}"))

        page_number = (count // 10) * 10
        nav_buttons.append(("Kembali", f"bcpg_acc {page_number}"))

        if count < total_count - 1:
            nav_buttons.append(("❯", f"next_ub {count}"))

        buttons.append(nav_buttons)

        action_buttons = [
            [
                ("Get OTP", f"get_otp {count}"),
            ],
            [
                ("Hapus User", f"del_ubot {user_id}"),
                ("Hapus Akun", f"ub_deak {count}"),
            ],
        ]
        buttons.extend(action_buttons)

        return ikb(buttons)

    @staticmethod
    def account_list(start_index=0, add_button=False):
        user_list = ctx.session.get_list()
        total_users = len(user_list)

        buttons = []
        row = []
        end_index = min(start_index + 10, total_users)

        for i in range(start_index, end_index):
            user_id = user_list[i]
            button = (f"{i+1}", f"tools_acc {user_id}-{i}")
            row.append(button)

            if len(row) == 5:
                buttons.append(row)
                row = []

        if row:
            buttons.append(row)

        nav_buttons = []

        if start_index > 0:
            nav_buttons.append(("◀️ Prev page", f"acc_page {start_index - 10}"))

        if end_index < total_users:
            nav_buttons.append(("Next page ▶️", f"acc_page {end_index}"))

        if nav_buttons:
            buttons.append(nav_buttons)

        if add_button:
            buttons.append([("➕ Tambah Akun", "owner_add_account")])
        buttons.append([("Tutup", "buttonclose")])

        return ikb(buttons)

    @staticmethod
    def deak(user_id, count):
        button = ikb([[("⬅️", f"prev_ub {int(count)}"), ("Approve", f"deak_akun {int(count)}")]])
        return button

    @staticmethod
    async def generate_inline_query(message, bot_username, query):
        try:
            client = message._client
            results = await client.get_inline_bot_results(bot_username, query)
            if results and results.results:
                return {
                    "query_id": results.query_id,
                    "result_id": results.results[0].id,
                    "results": results.results,
                    "query": query,
                }
        except Exception:
            raise

    @staticmethod
    async def send_inline_bot_result(
        message,
        chat_id,
        bot_username,
        query,
        message_thread_id: Optional[int] = None,
        reply_to_message_id: Optional[int] = None,
    ) -> bool:
        client = message._client
        if message_thread_id:
            thread_id = message_thread_id
        else:
            thread_id = message.message_thread_id or None
        reply_to = reply_to_message_id or message.id
        try:
            query_results = await ButtonUtils.generate_inline_query(message, bot_username, query)
            if not query_results:
                return None

            data = await client.send_inline_bot_result(
                chat_id,
                query_results["query_id"],
                query_results["result_id"],
                reply_to_message_id=reply_to,
                message_thread_id=thread_id,
            )
            inline_id = {
                "chat": chat_id,
                "_id": data.updates[0].id,
                "me": client.me.id,
                "idm": id(message),
            }
            ctx.state.set(query, query, inline_id)
            if query.startswith("inline_player") or query.startswith("inline_streaming"):
                data_dict = {"chat_id": chat_id, "message_id": data.updates[0].id}
                key_user = f"{client.me.id}{chat_id}"
                ctx.state.set(key_user, "streaming_inline_delete", data_dict)
            if not re.search(
                r"\b(inline_cancel|pmpermit_inline|inline_send|alive|inline_notes|inline_broadcast|inline_player|inline_streaming|eval|tv_menu|make_button)\b",
                query,
            ):
                await ctx.task_manager.create_task(
                    auto_delete_message(client, chat_id, data.updates[0].id, delay=120),
                    name=f"deleted_{data.updates[0].id}",
                )
            logger.info(f"Inline query '{query}'")
            return True
        except RPCError:
            raise
        except QueryIdInvalid:
            raise
        except Exception:
            raise

    @staticmethod
    def build_buttons(data, uniq, callback, closed, langs):
        buttons = []
        row = []
        for idx, _ in enumerate(data):
            row.append((str(idx + 1), f"{callback}{idx}_{uniq}"))
            if len(row) == 5:
                buttons.append(row)
                row = []
        if row:
            buttons.append(row)
        buttons.append([(langs("btn_close"), f"close {closed} {uniq}")])
        return ikb(buttons)

    @staticmethod
    def plus_minus(bulan, harga, plan, langs):
        button = ikb(
            [
                [
                    ("➖", f"kurang {bulan} {harga} {plan}"),
                    (langs("btn_bulan").format(bulan), "noop"),
                    ("➕", f"tambah {bulan} {harga} {plan}"),
                ],
                [(langs("btn_confirm_pay"), f"confirm {bulan} {harga} {plan}")],
                [(langs("btn_close"), "buttonclose")],
            ]
        )
        return button

    @staticmethod
    def chose_plan(langs):
        button = ikb(
            [
                [
                    (langs("plan_basic"), "planusers basic"),
                    (langs("plan_pro"), "planusers is_pro"),
                ],
                [(langs("plan_lite"), "planusers lite")],
                [(langs("btn_close"), "buttonclose")],
            ]
        )
        return button

    @staticmethod
    def create_font_keyboard(font_list, get_id, current_batch):
        keyboard = []
        for font_dict in font_list:
            for key, value in font_dict.items():
                keyboard.append((key, f"get_font {get_id} {value}"))

        rows = [keyboard[i : i + 2] for i in range(0, len(keyboard), 2)]

        while len(rows) < 3:
            rows.append([])

        rows.append(
            [
                ("⬅️", f"prev_font {get_id} {current_batch}"),
                ("➡️", f"next_font {get_id} {current_batch}"),
            ]
        )
        return rows

    @staticmethod
    def initialize():
        logger.info("🔄 Initializing ButtonHandler...")

        if not LanguageLoader._loaded:
            raise RuntimeError("Languages not loaded! Call LanguageLoader.load_languages() first")

        ButtonUtils.text_to_key_cache.clear()

        for lang_code in LanguageLoader.get_all_languages():
            for key in ButtonUtils.button_keys:
                try:
                    text = LanguageLoader.get_string(key, lang_code)
                    if text and text not in ButtonUtils.text_to_key_cache:
                        ButtonUtils.text_to_key_cache[text] = key
                except KeyError:
                    continue

        if ButtonUtils.text_to_key_cache:
            escaped_texts = [re.escape(text) for text in ButtonUtils.text_to_key_cache.keys()]
            ButtonUtils.REGEX_PATTERN = r"^(" + "|".join(escaped_texts) + r")"
            logger.info(f"✅ ButtonHandler ready: {len(ButtonUtils.text_to_key_cache)} buttons cached")
            logger.debug(f"Pattern: {ButtonUtils.REGEX_PATTERN}")
        else:
            ButtonUtils.REGEX_PATTERN = r"^$"
            logger.warning("⚠️ ButtonHandler: No buttons found!")

    @staticmethod
    def get_pattern():
        if not ButtonUtils.REGEX_PATTERN:
            logger.warning("⚠️ ButtonUtils not initialized! Call initialize() first")
            return r"^$"
        return ButtonUtils.REGEX_PATTERN

    @staticmethod
    def get_key(text: str):
        return ButtonUtils.text_to_key_cache.get(text)

    @staticmethod
    def refresh():
        logger.info("🔄 Refreshing ButtonHandler cache...")
        ButtonUtils.initialize()
