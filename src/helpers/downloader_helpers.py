"""
Create By Norsidikin NsDev
"""

"""
import asyncio
import os
from functools import partial
from types import SimpleNamespace
from typing import List
from urllib.parse import urlparse

import wget
import yaml
from yt_dlp import YoutubeDL

from src.logs import logger


def _recursive_ns_to_dict(obj):
    if isinstance(obj, SimpleNamespace):
        return {k: _recursive_ns_to_dict(v) for k, v in vars(obj).items()}
    elif isinstance(obj, list):
        return [_recursive_ns_to_dict(i) for i in obj]
    return obj


class YamlHandler:
    def __init__(self):
        super().__init__()

    def loadAndConvert(self, filePath):
        try:
            with open(filePath, "r", encoding="utf-8") as file:
                rawData = yaml.safe_load(file)
                return self._convertToNamespace(rawData)
        except FileNotFoundError:
            logger.error(f"File '{filePath}' tidak ditemukan.", exc_info=True)
        except yaml.YAMLError as e:
            logger.error(f"Kesalahan saat memproses file YAML: {e}", exc_info=True)
        return None

    def _convertToNamespace(self, data):
        if isinstance(data, dict):
            string_keyed_dict = {str(k): self._convertToNamespace(v) for k, v in data.items()}
            return SimpleNamespace(**string_keyed_dict)
        elif isinstance(data, list):
            return [self._convertToNamespace(item) for item in data]
        else:
            return data


class MediaDownloader:
    def __init__(self, cookies_file_path: str = "cookies.txt", download_path: str = "downloads"):
        self.download_path = download_path
        self.cookies_file_path = cookies_file_path

        if not os.path.exists(self.download_path):
            os.makedirs(self.download_path)

        self.convert = YamlHandler()
        # self.fake = Faker("id_ID")

    def _is_youtube_url(self, url):
        parsed_url = urlparse(url)
        return parsed_url.netloc in ("www.youtube.com", "youtube.com", "youtu.be")

    def _is_instagram_url(self, url):
        parsed_url = urlparse(url)
        return parsed_url.netloc in ("www.instagram.com", "instagram.com", "instagr.am")

    def _is_twitter_url(self, url):
        parsed_url = urlparse(url)
        return parsed_url.netloc in (
            "twitter.com",
            "www.twitter.com",
            "x.com",
            "www.x.com",
        )

    def _is_tiktok_url(self, url):
        parsed_url = urlparse(url)
        return parsed_url.netloc in ("www.tiktok.com", "tiktok.com", "vt.tiktok.com")

    def _get_youtube_compat_opts(self):
        return {
            "extractor_args": {
                "youtube": {
                    "player_client": ["default", "web_safari"],
                    "player_js_version": ["actual"],
                }
            },
            "cookiefile": self.cookies_file_path if os.path.exists(self.cookies_file_path) else None,
        }

    def _sync_extract_info(self, query: str, limit: int = 10):
        ydl_opts = {
            "format": "best",
            "quiet": True,
            "no_warnings": True,
            "noplaylist": True,
            "extract_flat": "in_playlist",
        }

        ydl_opts.update(self._get_youtube_compat_opts())

        is_url = query.startswith("http")
        if is_url:
            ydl_opts["noplaylist"] = False
        else:
            ydl_opts["default_search"] = f"ytsearch{limit}"

        with YoutubeDL(ydl_opts) as ydl:
            try:
                result = ydl.extract_info(query, download=False)
                if not result:
                    return []

                entries = result.get("entries", [])
                if not entries and "id" in result:
                    entries = [result]

                return [self.convert._convertToNamespace(entry) for entry in entries]
            except Exception as e:
                logger.error(f"Search Error: {e}")
                raise Exception(f"Gagal mencari video: {e}")

    async def search_youtube(self, query: str, limit: int = 10) -> List:
        loop = asyncio.get_running_loop()
        return await loop.run_in_executor(None, partial(self._sync_extract_info, query, limit))

    def _build_ydl_opts(self, url: str, audio_only: bool, progress_callback, loop):
        def _hook(d):
            if d["status"] == "downloading" and progress_callback:
                total_bytes = d.get("total_bytes") or d.get("total_bytes_estimate")
                if total_bytes:
                    asyncio.run_coroutine_threadsafe(progress_callback(d["downloaded_bytes"], total_bytes), loop)

        opts = {
            "outtmpl": os.path.join(self.download_path, "%(id)s.%(ext)s"),
            "no_warnings": True,
            "noplaylist": True,
            "quiet": True,
            "geo_bypass": True,
            "nocheckcertificate": True,
        }

        opts.update(self._get_youtube_compat_opts())

        if progress_callback:
            opts["progress_hooks"] = [_hook]

        if audio_only:
            opts.update(
                {
                    "format": "bestaudio[ext=m4a]/bestaudio/best",
                    "postprocessors": [
                        {
                            "key": "FFmpegExtractAudio",
                            "preferredcodec": "mp3",
                            "preferredquality": "192",
                        }
                    ],
                }
            )
        else:
            opts["format"] = (
                "bestvideo[ext=mp4][height<=720][vcodec^=avc]+bestaudio/bestvideo[ext=mp4][height<=720]+bestaudio/best[ext=mp4][height<=720]/best"
            )

        return opts

    def _sync_download(self, url, audio_only, progress_callback, loop):
        ydl_opts = self._build_ydl_opts(url, audio_only, progress_callback, loop)
        try:
            with YoutubeDL(ydl_opts) as ydl:
                info = ydl.extract_info(url, download=True)
                result_obj = self.convert._convertToNamespace(info)

                filename = ydl.prepare_filename(info)

                if audio_only and filename:
                    base, _ = os.path.splitext(filename)
                    filename = base + ".mp3"

                video_id = getattr(result_obj, "id", None)
                thumb_path = None

                if video_id:
                    try:
                        thumb_url = f"https://i.ytimg.com/vi/{video_id}/maxresdefault.jpg"
                        expected_thumb_path = os.path.join(self.download_path, f"{video_id}.jpg")
                        if os.path.exists(expected_thumb_path):
                            os.remove(expected_thumb_path)

                        thumb_path = wget.download(thumb_url, out=expected_thumb_path)
                    except Exception:
                        if hasattr(result_obj, "thumbnail"):
                            try:
                                thumb_path = wget.download(result_obj.thumbnail, out=self.download_path)
                            except:
                                pass

                result_obj.downloaded_path = filename
                result_obj.thumbnail_path = thumb_path

                return result_obj
        except Exception as e:
            err_msg = str(e)
            if "HTTP Error 403" in err_msg or "Sign in to confirm" in err_msg:
                raise Exception("Akses ditolak (403/Sign-in). VPS terdeteksi. Coba update cookies.txt atau 'po_token'.")
            else:
                raise Exception(f"Gagal mengunduh: {e}")

    async def download(self, url: str, audio_only: bool = False, progress_callback: callable = None) -> object:
        loop = asyncio.get_running_loop()
        func_call = partial(self._sync_download, url, audio_only, progress_callback, loop)
        return await loop.run_in_executor(None, func_call)

    def _sync_download_social(self, url, audio_only, progress_callback, loop, media_name):
        ydl_opts = self._build_ydl_opts(url, audio_only, progress_callback, loop)
        ydl_opts["format"] = "best[ext=mp4]/best"

        try:
            with YoutubeDL(ydl_opts) as ydl:
                info = ydl.extract_info(url, download=True)
                result_obj = self.convert._convertToNamespace(info)

                filename = ydl.prepare_filename(info)
                if audio_only and filename:
                    base, _ = os.path.splitext(filename)
                    filename = base + ".mp3"

                thumb_path = None
                if hasattr(result_obj, "thumbnail") and result_obj.thumbnail:
                    try:
                        thumb_path = wget.download(result_obj.thumbnail, out=self.download_path)
                    except Exception:
                        thumb_path = None

                result_obj.downloaded_path = filename
                result_obj.thumbnail_path = thumb_path

                if not hasattr(result_obj, "title"):
                    result_obj.title = media_name

                return result_obj
        except Exception as e:
            if "HTTP Error 403" in str(e):
                raise Exception(f"❌ {media_name}: Akses ditolak (403). Gunakan cookies atau pastikan media publik.")
            else:
                raise Exception(f"❌ {media_name}: {e}")

    async def download_instagram(self, url, audio_only=False, progress_callback=None):
        loop = asyncio.get_running_loop()
        func_call = partial(
            self._sync_download_social,
            url,
            audio_only,
            progress_callback,
            loop,
            "Instagram Media",
        )
        return await loop.run_in_executor(None, func_call)

    async def download_twitter(self, url, audio_only=False, progress_callback=None):
        loop = asyncio.get_running_loop()
        func_call = partial(
            self._sync_download_social,
            url,
            audio_only,
            progress_callback,
            loop,
            "Twitter Media",
        )
        return await loop.run_in_executor(None, func_call)

    async def download_tiktok(self, url, audio_only=False, progress_callback=None):
        loop = asyncio.get_running_loop()
        func_call = partial(
            self._sync_download_social,
            url,
            audio_only,
            progress_callback,
            loop,
            "TikTok Media",
        )
        return await loop.run_in_executor(None, func_call)

    async def download_social_media(self, url, audio_only=False, progress_callback=None):
        if self._is_instagram_url(url):
            return await self.download_instagram(url, audio_only, progress_callback)
        elif self._is_twitter_url(url):
            return await self.download_twitter(url, audio_only, progress_callback)
        elif self._is_tiktok_url(url):
            return await self.download_tiktok(url, audio_only, progress_callback)
        else:
            raise Exception("URL tidak didukung. Gunakan URL Instagram, Twitter/X, atau TikTok.")
"""

"""
Create By Norsidikin NsDev
"""

import asyncio
import os
from functools import partial
from types import SimpleNamespace
from typing import List
from urllib.parse import urlparse

import wget
import yaml
from yt_dlp import YoutubeDL

from src.logs import logger


def _recursive_ns_to_dict(obj):
    if isinstance(obj, SimpleNamespace):
        return {k: _recursive_ns_to_dict(v) for k, v in vars(obj).items()}
    elif isinstance(obj, list):
        return [_recursive_ns_to_dict(i) for i in obj]
    return obj


class YamlHandler:
    def __init__(self):
        super().__init__()

    def loadAndConvert(self, filePath):
        try:
            with open(filePath, "r", encoding="utf-8") as file:
                rawData = yaml.safe_load(file)
                return self._convertToNamespace(rawData)
        except FileNotFoundError:
            logger.error(f"File '{filePath}' tidak ditemukan.", exc_info=True)
        except yaml.YAMLError as e:
            logger.error(f"Kesalahan saat memproses file YAML: {e}", exc_info=True)
        return None

    def _convertToNamespace(self, data):
        if isinstance(data, dict):
            string_keyed_dict = {str(k): self._convertToNamespace(v) for k, v in data.items()}
            return SimpleNamespace(**string_keyed_dict)
        elif isinstance(data, list):
            return [self._convertToNamespace(item) for item in data]
        else:
            return data


class MediaDownloader:
    def __init__(self, cookies_file_path: str = "cookies.txt", download_path: str = "downloads"):
        self.download_path = download_path
        self.cookies_file_path = cookies_file_path

        if not os.path.exists(self.download_path):
            os.makedirs(self.download_path)

        self.convert = YamlHandler()

    def _is_youtube_url(self, url):
        parsed_url = urlparse(url)
        return parsed_url.netloc in ("www.youtube.com", "youtube.com", "youtu.be")

    def _is_instagram_url(self, url):
        parsed_url = urlparse(url)
        return parsed_url.netloc in ("www.instagram.com", "instagram.com", "instagr.am")

    def _is_twitter_url(self, url):
        parsed_url = urlparse(url)
        return parsed_url.netloc in (
            "twitter.com",
            "www.twitter.com",
            "x.com",
            "www.x.com",
        )

    def _is_tiktok_url(self, url):
        parsed_url = urlparse(url)
        return parsed_url.netloc in ("www.tiktok.com", "tiktok.com", "vt.tiktok.com")

    def _sync_extract_info(self, query: str, limit: int = 10):
        ydl_opts = {
            "format": "best",
            "quiet": True,
            "no_warnings": True,
            "noplaylist": True,
            "extract_flat": "in_playlist",
            "nocheckcertificate": True,
            "geo_bypass": True,
        }

        if self.cookies_file_path and os.path.exists(self.cookies_file_path):
            ydl_opts["cookiefile"] = self.cookies_file_path

        is_url = query.startswith("http")
        if is_url:
            ydl_opts["noplaylist"] = False
        else:
            ydl_opts["default_search"] = f"ytsearch{limit}"

        with YoutubeDL(ydl_opts) as ydl:
            try:
                result = ydl.extract_info(query, download=False)
                if not result:
                    return []
                entries = result.get("entries", [])
                if not entries and "id" in result:
                    entries = [result]
                return [self.convert._convertToNamespace(entry) for entry in entries]
            except Exception as e:
                logger.error(f"Search Error: {e}")
                raise Exception(f"Gagal mencari video: {e}")

    async def search_youtube(self, query: str, limit: int = 10) -> List:
        loop = asyncio.get_running_loop()
        return await loop.run_in_executor(None, partial(self._sync_extract_info, query, limit))

    def _build_ydl_opts(self, url: str, audio_only: bool, progress_callback, loop):
        def _hook(d):
            if d["status"] == "downloading" and progress_callback:
                total_bytes = d.get("total_bytes") or d.get("total_bytes_estimate")
                if total_bytes:
                    asyncio.run_coroutine_threadsafe(progress_callback(d["downloaded_bytes"], total_bytes), loop)

        opts = {
            "outtmpl": os.path.join(self.download_path, "%(id)s.%(ext)s"),
            "no_warnings": True,
            "quiet": True,
            "geo_bypass": True,
            "nocheckcertificate": True,
            "source_address": "0.0.0.0",
            "extractor_args": {
                "youtube": {
                    "player_client": ["android"],
                    "skip": ["webpage", "auth_check"],
                }
            },
        }

        if "cookiefile" in opts:
            del opts["cookiefile"]

        if progress_callback:
            opts["progress_hooks"] = [_hook]

        if audio_only:
            opts.update(
                {
                    "format": "bestaudio/best",
                    "postprocessors": [
                        {
                            "key": "FFmpegExtractAudio",
                            "preferredcodec": "mp3",
                            "preferredquality": "192",
                        }
                    ],
                }
            )
        else:
            opts.update(
                {
                    "format": "best[ext=mp4]/best",
                }
            )

        return opts

    def _sync_download(self, url, audio_only, progress_callback, loop):
        ydl_opts = self._build_ydl_opts(url, audio_only, progress_callback, loop)
        try:
            with YoutubeDL(ydl_opts) as ydl:
                info = ydl.extract_info(url, download=True)
                result_obj = self.convert._convertToNamespace(info)

                filename = ydl.prepare_filename(info)

                if audio_only:
                    base, _ = os.path.splitext(filename)
                    filename = base + ".mp3"

                if not os.path.exists(filename) or os.path.getsize(filename) == 0:
                    temp_filename = ydl.prepare_filename(info)
                    if os.path.exists(temp_filename) and os.path.getsize(temp_filename) > 0:
                        filename = temp_filename
                    else:
                        raise Exception("Gagal: File hasil download 0 bytes.")

                video_id = getattr(result_obj, "id", None)
                thumb_path = None
                if video_id:
                    try:
                        thumb_url = f"https://i.ytimg.com/vi/{video_id}/maxresdefault.jpg"
                        expected_thumb_path = os.path.join(self.download_path, f"{video_id}.jpg")
                        if os.path.exists(expected_thumb_path):
                            os.remove(expected_thumb_path)
                        thumb_path = wget.download(thumb_url, out=expected_thumb_path)
                    except Exception:
                        if hasattr(result_obj, "thumbnail"):
                            try:
                                thumb_path = wget.download(result_obj.thumbnail, out=self.download_path)
                            except:
                                pass

                result_obj.downloaded_path = filename
                result_obj.thumbnail_path = thumb_path
                return result_obj

        except Exception as e:
            err_msg = str(e)
            if "HTTP Error 403" in err_msg:
                raise Exception("Gagal: Blocked (403).")
            elif "Requested format is not available" in err_msg:
                raise Exception("Gagal: Format Video tidak tersedia di Client Android (Coba Video lain).")
            else:
                raise Exception(f"Gagal: {e}")

    async def download(self, url: str, audio_only: bool = False, progress_callback: callable = None) -> object:
        loop = asyncio.get_running_loop()
        func_call = partial(self._sync_download, url, audio_only, progress_callback, loop)
        return await loop.run_in_executor(None, func_call)

    def _sync_download_social(self, url, audio_only, progress_callback, loop, media_name):
        opts = {
            "outtmpl": os.path.join(self.download_path, "%(id)s.%(ext)s"),
            "quiet": True,
            "no_warnings": True,
            "format": "best[ext=mp4]/best",
            "user_agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/91.0.4472.124 Safari/537.36",
        }

        if progress_callback:

            def _hook(d):
                if d["status"] == "downloading":
                    total = d.get("total_bytes") or d.get("total_bytes_estimate")
                    if total:
                        asyncio.run_coroutine_threadsafe(progress_callback(d["downloaded_bytes"], total), loop)

            opts["progress_hooks"] = [_hook]

        if audio_only:
            opts.update(
                {
                    "format": "bestaudio/best",
                    "postprocessors": [
                        {
                            "key": "FFmpegExtractAudio",
                            "preferredcodec": "mp3",
                            "preferredquality": "192",
                        }
                    ],
                }
            )

        try:
            with YoutubeDL(opts) as ydl:
                info = ydl.extract_info(url, download=True)
                result_obj = self.convert._convertToNamespace(info)

                filename = ydl.prepare_filename(info)
                if audio_only:
                    base, _ = os.path.splitext(filename)
                    filename = base + ".mp3"

                thumb_path = None
                if hasattr(result_obj, "thumbnail") and result_obj.thumbnail:
                    try:
                        thumb_path = wget.download(result_obj.thumbnail, out=self.download_path)
                    except:
                        pass

                result_obj.downloaded_path = filename
                result_obj.thumbnail_path = thumb_path
                if not hasattr(result_obj, "title"):
                    result_obj.title = media_name
                return result_obj
        except Exception as e:
            raise Exception(f"❌ {media_name}: {e}")

    async def download_instagram(self, url, audio_only=False, progress_callback=None):
        loop = asyncio.get_running_loop()
        func_call = partial(self._sync_download_social, url, audio_only, progress_callback, loop, "Instagram Media")
        return await loop.run_in_executor(None, func_call)

    async def download_twitter(self, url, audio_only=False, progress_callback=None):
        loop = asyncio.get_running_loop()
        func_call = partial(self._sync_download_social, url, audio_only, progress_callback, loop, "Twitter Media")
        return await loop.run_in_executor(None, func_call)

    async def download_tiktok(self, url, audio_only=False, progress_callback=None):
        loop = asyncio.get_running_loop()
        func_call = partial(self._sync_download_social, url, audio_only, progress_callback, loop, "TikTok Media")
        return await loop.run_in_executor(None, func_call)

    async def download_social_media(self, url, audio_only=False, progress_callback=None):
        if self._is_instagram_url(url):
            return await self.download_instagram(url, audio_only, progress_callback)
        elif self._is_twitter_url(url):
            return await self.download_twitter(url, audio_only, progress_callback)
        elif self._is_tiktok_url(url):
            return await self.download_tiktok(url, audio_only, progress_callback)
        else:
            raise Exception("URL tidak didukung.")
