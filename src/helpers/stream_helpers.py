import asyncio
import os
import re
import time
import traceback

import spotipy
import yt_dlp
from pyrogram.types import CallbackQuery, Message
from spotipy.cache_handler import MemoryCacheHandler
from spotipy.oauth2 import SpotifyClientCredentials

from src.config import SPOTIFY_CLIENT_ID, SPOTIFY_CLIENT_SECRET, ctx
from src.logs import logger

from .asyncfi_helpers import asyncify
from .cache_helpers import BoundedDict


def format_views(views: int) -> str:
    if not views or views == 0:
        return "0"

    if views < 1000:
        return str(views)

    if views >= 1_000_000_000:
        num = views / 1_000_000_000
        suffix = "B"
    elif views >= 1_000_000:
        num = views / 1_000_000
        suffix = "M"
    elif views >= 1_000:
        num = views / 1_000
        suffix = "K"
    else:
        return str(views)

    if num >= 100:
        return f"{int(num)}{suffix}"
    elif num >= 10:
        return f"{num:.1f}{suffix}"
    else:
        return f"{num:.2f}{suffix}"


class StreamingTools:
    play_text = """
<blockquote expandable><u><b><emoji id=5260268501515377807>🎼</emoji> {} Now Playing {} <emoji id={}>🎶</emoji></b></u>
<b><emoji id=5260348422266822411>🎵</emoji> Title: {}</b>
<b><emoji id=5258258882022612173>⏲️️</emoji> Duration: <code>{}</code></b>
<b><emoji id=5316727448644103237>📩</emoji> Request: {}</b></blockquote>"""

    def __init__(self):
        self.active_calls = BoundedDict(max_size=500, ttl_seconds=3600)
        self.queue = BoundedDict(max_size=500, ttl_seconds=1800)

    async def cleanup_call(self, chat_id, user_id):
        key = (chat_id, user_id)

        if key in self.active_calls:
            try:
                group_call, message = self.active_calls[key]
                if message:
                    try:
                        await message.delete()
                    except Exception:
                        pass
                del self.active_calls[key]
                logger.info(f"✅ Cleaned up call {key}")
            except Exception as e:
                logger.warning(f"Error cleanup call: {e}")

        if key in self.queue:
            del self.queue[key]

    async def _clean_local_file(self, path: str):
        try:
            await asyncio.sleep(10)
            os.remove(path)
            logger.info(f"[Cleaner] ✅ File lokal dihapus: {path}")
        except Exception as e:
            logger.error(f"[Cleaner] ⚠️ Gagal hapus file {path}: {e}")

    def extract_youtube_url(self, link: str, video: bool = False) -> str:
        if not link.startswith("http") or not ("youtube.com" in link or "youtu.be" in link):
            return link

        ydl_opts = {
            "format": "bestaudio/best" if not video else "best",
            "extractor_args": {
                "youtube": {
                    "player_client": ["android", "web"],
                }
            },
            "quiet": True,
            "no_warnings": True,
        }

        try:
            with yt_dlp.YoutubeDL(ydl_opts) as ydl:
                info = ydl.extract_info(link, download=False)
                return info["url"]
        except Exception as e:
            logger.error(f"yt-dlp extract error: {e}, using original link")
            return link

    """
    async def run_stream(self, link, media_type):
        from pytgcalls.types import AudioQuality, MediaStream, VideoQuality

        ydl_params = "--js-runtimes node --remote-components ejs:github --cookies src/assets/youtube.txt --extractor-args 'youtube:player_client=default,web_safari;player_js_version=actual'"
        if media_type == "Video":
            streams = MediaStream(
                link,
                audio_parameters=AudioQuality.STUDIO,
                video_parameters=VideoQuality.HD_720p,
                ytdlp_parameters=ydl_params,
            )
        else:
            streams = MediaStream(
                link,
                audio_parameters=AudioQuality.STUDIO,
                video_flags=MediaStream.Flags.IGNORE,
                ytdlp_parameters=ydl_params,
            )

        return streams
    """

    async def run_stream(self, link, media_type):
        from pytgcalls.types import AudioQuality, MediaStream, VideoQuality

        media = self.extract_youtube_url(link)
        if media_type == "Video":
            streams = MediaStream(
                media,
                audio_parameters=AudioQuality.STUDIO,
                video_parameters=VideoQuality.HD_720p,
            )
        else:
            streams = MediaStream(
                media,
                audio_parameters=AudioQuality.STUDIO,
                video_flags=MediaStream.Flags.IGNORE,
            )

        return streams

    def get_active_call(self, chat_id, user_id):
        return self.active_calls.get((chat_id, user_id))

    def add_active_call(self, chat_id, user_id, group_call, message):
        self.active_calls[(chat_id, user_id)] = (group_call, message)

    def is_active_call(self, chat_id, user_id):
        call_data = self.active_calls.get((chat_id, user_id))
        if call_data:
            return True
        return False

    def remove_active_call(self, chat_id, user_id):
        if (chat_id, user_id) in self.active_calls:
            del self.active_calls[(chat_id, user_id)]

    def get_queue(self, chat_id, user_id):
        return self.queue.get((chat_id, user_id), [])

    def add_to_queue(self, chat_id, user_id, media_info):
        if (chat_id, user_id) not in self.queue:
            self.queue[(chat_id, user_id)] = []
        self.queue[(chat_id, user_id)].append(media_info)

    def clear_queue(self, chat_id, user_id):
        if (chat_id, user_id) in self.queue:
            del self.queue[(chat_id, user_id)]

    def skip(self, chat_id, user_id):
        queue = self.get_queue(chat_id, user_id)
        if not queue:
            return None
        queue.pop(0)
        return queue[0] if queue else None

    def get_current_and_next_media(self, chat_id, user_id):
        queue = self.get_queue(chat_id, user_id)
        if not queue:
            return None, []
        current_media = queue[0]
        next_media_list = queue[1:]
        return current_media, next_media_list

    @asyncify
    def _track(self, q):
        options = {
            "format": "best",
            "noplaylist": True,
            "quiet": True,
            "extract_flat": "in_playlist",
            "cookiefile": "src/assets/youtube.txt",
        }
        with yt_dlp.YoutubeDL(options) as ydl:
            info_dict = ydl.extract_info(f"ytsearch: {q}", download=False)
            details = info_dict.get("entries")[0]
            view_count = details.get("view_count", 0)
            formatted_views = format_views(view_count)
            info = {
                "title": details["title"],
                "link": details["url"],
                "view_count": formatted_views,
                "channel": details["channel"],
                "channel_url": details["channel_url"],
                "vidid": details["id"],
                "duration_min": details["duration"],
                "thumb": f"https://i.ytimg.com/vi/{details['id']}/hqdefault.jpg",
            }
            return info


class SpotifyAPI:
    def __init__(self):
        self.regex = r"^(https:\/\/open.spotify.com\/)(.*)$"
        self.client_id = SPOTIFY_CLIENT_ID
        self.client_secret = SPOTIFY_CLIENT_SECRET
        self.spotify = None

        try:
            if SPOTIFY_CLIENT_ID and SPOTIFY_CLIENT_SECRET:
                self.client_credentials_manager = SpotifyClientCredentials(
                    client_id=self.client_id, client_secret=self.client_secret, cache_handler=MemoryCacheHandler()
                )
                self.spotify = spotipy.Spotify(client_credentials_manager=self.client_credentials_manager)
                logger.info("✅ Spotify client initialized successfully")
            else:
                logger.warning("❌ Spotify credentials not found")
        except Exception as e:
            logger.error(f"Failed to initialize Spotify client: {str(e)}")

    async def valid(self, link: str):
        if not self.spotify:
            logger.warning("Spotify client not initialized")
            return False

        if re.search(self.regex, link):
            return True
        else:
            return False

    async def track(self, link: str):
        if not self.spotify:
            return None

        try:
            track = self.spotify.track(link)
            artist_names = [artist["name"] for artist in track["artists"]]
            album_name = track["album"]["name"]
            release_date = track["album"]["release_date"]
            track_duration = track["duration_ms"] / 1000

            search_query = f"{track['name']} - {', '.join(artist_names)}"

            _results = await ctx.downloader_manager.search_youtube(search_query, limit=2)

            if not _results:
                _results = await ctx.downloader_manager.search_youtube(track["name"], limit=2)

            if not _results:
                return None

            yt_results = _results[0]

            thumbnail = f"https://i.ytimg.com/vi/{yt_results.id}/hqdefault.jpg"

            audio_original = yt_results.url

            return {
                "title": yt_results.title,
                "file_path": audio_original,
                "vidid": yt_results.id,
                "duration": yt_results.duration,
                "thumbs": thumbnail,
                "uploader": artist_names,
                "album_name": album_name,
                "release_date": release_date,
                "track_duration": track_duration,
            }
        except Exception:
            logger.error(f"Error in track: {traceback.format_exc()}")
            return None

    async def playlist(self, link: str):
        if not self.spotify:
            return None

        try:
            playlist_tracks = self.spotify.playlist_tracks(link)
            tracks = []

            logger.info(f"DEBUG: Processing playlist with {len(playlist_tracks['items'])} tracks")

            for item in playlist_tracks["items"]:
                track = item["track"]
                if track:
                    artist_names = [artist["name"] for artist in track["artists"]]
                    album_name = track["album"]["name"]
                    release_date = track["album"]["release_date"]
                    track_duration = track["duration_ms"] / 1000

                    full_title = f"{track['name']} - {', '.join(artist_names)}"

                    track_info = {
                        "title": full_title,
                        "track_name": track["name"],
                        "artists": artist_names,
                        "album_name": album_name,
                        "release_date": release_date,
                        "track_duration": track_duration,
                        "track_id": track["id"],
                    }
                    tracks.append(track_info)

            return tracks
        except Exception as e:
            logger.error(f"Error in playlist: {str(e)}")
            logger.error(traceback.format_exc())
            return None

    async def album(self, link: str):
        if not self.spotify:
            return None

        try:
            album = self.spotify.album(link)
            tracks = []

            logger.info(f"DEBUG: Processing album '{album['name']}' with {len(album['tracks']['items'])} tracks")

            for item in album["tracks"]["items"]:
                artist_names = [artist["name"] for artist in item["artists"]]
                track_duration = item["duration_ms"] / 1000

                full_title = f"{item['name']} - {', '.join(artist_names)}"

                track_info = {
                    "title": full_title,
                    "track_name": item["name"],
                    "artists": artist_names,
                    "album_name": album["name"],
                    "track_duration": track_duration,
                    "track_id": item["id"],
                }
                tracks.append(track_info)

                logger.info(f"DEBUG: Album track - {full_title}")

            return tracks
        except Exception as e:
            logger.error(f"Error in album: {str(e)}")
            logger.error(traceback.format_exc())
            return None

    async def artist(self, link: str):
        if not self.spotify:
            return None

        try:
            artist_top_tracks = self.spotify.artist_top_tracks(link)
            tracks = []

            logger.info(f"DEBUG: Processing artist top tracks, found {len(artist_top_tracks['tracks'])} tracks")

            for track in artist_top_tracks["tracks"]:
                artist_names = [artist["name"] for artist in track["artists"]]
                album_name = track["album"]["name"]
                release_date = track["album"]["release_date"]
                track_duration = track["duration_ms"] / 1000

                full_title = f"{track['name']} - {', '.join(artist_names)}"

                track_info = {
                    "title": full_title,
                    "track_name": track["name"],
                    "artists": artist_names,
                    "album_name": album_name,
                    "release_date": release_date,
                    "track_duration": track_duration,
                    "track_id": track["id"],
                }
                tracks.append(track_info)

                logger.info(f"DEBUG: Artist track - {full_title}")

            return tracks
        except Exception as e:
            logger.error(f"Error in artist: {str(e)}")
            logger.error(traceback.format_exc())
            return None


class TelegramProgressBar:
    def __init__(self, client, message_or_callback, task_name="Proses"):
        self.client = client
        self.message_or_callback = message_or_callback
        self.task_name = task_name
        self.start_time = time.time()
        self.last_update_time = 0
        self._edit_func = None

        if isinstance(message_or_callback, Message) and hasattr(message_or_callback, "edit_text"):
            self._edit_func = message_or_callback.edit_text
        elif isinstance(message_or_callback, CallbackQuery) and hasattr(message_or_callback, "edit_message_text"):
            self._edit_func = message_or_callback.edit_message_text
        else:
            raise TypeError("Objek yang diberikan bukan Message atau CallbackQuery yang bisa diedit.")

    def reset(self, new_task_name: str):
        self.task_name = new_task_name
        self.start_time = time.time()
        self.last_update_time = 0

    def _format_bytes(self, size):
        if not size:
            return "0B"
        power = 1024
        n = 0
        power_labels = {0: "", 1: "K", 2: "M", 3: "G", 4: "T"}
        while size > power and n < len(power_labels) - 1:
            size /= power
            n += 1
        return f"{size:.2f} {power_labels[n]}B"

    async def update(self, current, total):
        current_time = time.time()
        if current_time - self.last_update_time < 2 and current < total:
            return
        self.last_update_time = current_time
        percentage = (current / total) * 100
        elapsed_time = current_time - self.start_time
        speed = current / elapsed_time if elapsed_time > 0 else 0
        progress_bar_length = 10
        filled_length = int(progress_bar_length * current // total)
        bar = "█" * filled_length + "░" * (progress_bar_length - filled_length)
        status_text = (
            f"**{self.task_name} running...**\n\n"
            f"`[{bar}] {percentage:.1f}%`\n\n"
            f"**Processed:** `{self._format_bytes(current)}` of `{self._format_bytes(total)}`\n"
            f"**Speed:** `{self._format_bytes(speed)}/s`\n"
        )
        try:
            await self._edit_func(status_text)
        except Exception:
            pass
