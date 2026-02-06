from src.config import ctx

from .schedule_helpers import Scheduler

if getattr(ctx, "schedule", None) is None:
    ctx.schedule = Scheduler()


from .afk_helpers import AFK_
from .asyncfi_helpers import asyncify
from .autobc_helpers import AutoBroadcastHandler
from .autofw_helpers import AutoForwardHandler
from .bingai_helpers import ImageGenerator
from .buttons_helpers import (
    ButtonUtils,
    auto_delete_message,
    paginate_categories,
    paginate_modules,
)
from .cache_helpers import BoundedDict, ChatCacheManager
from .card_helpers import ImageManipulator
from .command_filters import (
    REGISTERED_HANDLERS,
    is_blocked,
    is_chatbot_trigger,
    is_me,
    is_sudo,
    mycmd,
    ubot_cmd,
)
from .downloader_helpers import MediaDownloader
from .emoji_helpers import Basic_Effect, Premium_Effect, animate_proses
from .encrypt_helpers import CipherHandler, KeyManager
from .fake_helpers import TelegramActions
from .fonts_helpers import FontManager, Fonts, gens_font, query_fonts
from .gemini_helpers import Gemini
from .language_helpers import LanguageLoader
from .media_helpers import VideoFX
from .message_helpers import MessageHelpers, reply_same_type
from .ocr_helpers import OCR
from .qrcode_helpers import QrCodeGenerator
from .quote_helpers import Quotly, QuotlyException
from .reads_helpers import ReadUser
from .registry_helpers import HandlerRegistry, pytgcalls_registry
from .saweria_helpers import SaweriaScraper
from .schedule_helpers import Scheduler
from .stream_helpers import (
    SpotifyAPI,
    StreamingTools,
    TelegramProgressBar,
    format_views,
)
from .system_manager import (
    CheckUsers,
    ExpiredSewa,
    ExpiredUser,
    installPeer,
    restart_process,
    sending_user,
    shutdown_callback,
    stoped_ubot,
)
from .tasks_helpers import FileCleanupManager, TaskManager
from .thumbnail import gen_qthumb, process_queue_thumbnail
from .times_helpers import get_time, start_time
from .tools_helpers import HTML, ApiImage, Tools, unpackInlineMessage
from .translate_helpers import TextToSpeech
from .web_search import WebSearch

__all__ = [
    "AFK_",
    "ApiImage",
    "AutoBroadcastHandler",
    "AutoForwardHandler",
    "Basic_Effect",
    "BoundedDict",
    "ButtonUtils",
    "ChatCacheManager",
    "CheckUsers",
    "CipherHandler",
    "ExpiredSewa",
    "ExpiredUser",
    "FileCleanupManager",
    "FontManager",
    "Fonts",
    "Gemini",
    "HTML",
    "HandlerRegistry",
    "ImageGenerator",
    "ImageManipulator",
    "KeyManager",
    "LanguageLoader",
    "MessageHelpers",
    "OCR",
    "Premium_Effect",
    "QrCodeGenerator",
    "Quotly",
    "QuotlyException",
    "REGISTERED_HANDLERS",
    "ReadUser",
    "SaweriaScraper",
    "Scheduler",
    "SpotifyAPI",
    "StreamingTools",
    "TaskManager",
    "TelegramActions",
    "TelegramProgressBar",
    "TextToSpeech",
    "Tools",
    "VideoFX",
    "WebSearch",
    "animate_proses",
    "asyncify",
    "auto_delete_message",
    "MediaDownloader",
    "format_views",
    "gen_qthumb",
    "gens_font",
    "get_time",
    "installPeer",
    "is_blocked",
    "is_chatbot_trigger",
    "is_me",
    "is_sudo",
    "mycmd",
    "paginate_categories",
    "paginate_modules",
    "process_queue_thumbnail",
    "pytgcalls_registry",
    "query_fonts",
    "reply_same_type",
    "restart_process",
    "sending_user",
    "shutdown_callback",
    "start_time",
    "stoped_ubot",
    "ubot_cmd",
    "unpackInlineMessage",
]
