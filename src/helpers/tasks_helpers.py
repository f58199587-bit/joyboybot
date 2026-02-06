import asyncio
import os
import random
import string
import time
from typing import Dict, List, Optional, Set

from src.logs import logger


class TaskManager:
    active_tasks: Dict[str, Set[str]] = {}

    def __init__(self):
        self.tasks = set()

    async def create_task(self, coro, name=None):
        task = asyncio.create_task(coro)
        task.set_name(name or coro.__qualname__)

        self.tasks.add(task)
        task.add_done_callback(self.tasks.discard)

        return task

    async def cancel_all(self):
        if not self.tasks:
            return

        logger.info(f"Cancelling {len(self.tasks)} managed tasks...")

        tasks_to_cancel = list(self.tasks)

        for task in tasks_to_cancel:
            if not task.done():
                try:
                    task.cancel()
                except Exception:
                    pass

        self.tasks.clear()
        logger.info("All managed tasks cancelled signal sent.")

    async def get_status(self):
        tasks_list = list(self.tasks)
        running = sum(1 for t in tasks_list if not t.done())
        completed = len(tasks_list) - running

        return {
            "total": len(tasks_list),
            "running": running,
            "completed": completed,
            "tasks": [
                {
                    "name": t.get_name(),
                    "done": t.done(),
                }
                for t in tasks_list[:10]
            ],
        }

    @staticmethod
    def generate_task_id(length: int = 8) -> str:
        chars = string.ascii_letters + string.digits
        return "".join(random.choice(chars) for _ in range(length))

    @classmethod
    def _get_client_key(cls, client_id: Optional[str] = None) -> str:
        return str(client_id) if client_id else "global"

    @classmethod
    def start_task(cls, client_id: Optional[str] = None) -> str:
        client_key = cls._get_client_key(client_id)
        task_id = cls.generate_task_id()

        if client_key not in cls.active_tasks:
            cls.active_tasks[client_key] = set()

        cls.active_tasks[client_key].add(task_id)
        return task_id

    @classmethod
    def end_task(cls, task_id: str, client_id: Optional[str] = None) -> bool:
        client_key = cls._get_client_key(client_id)

        if client_key in cls.active_tasks and task_id in cls.active_tasks[client_key]:
            cls.active_tasks[client_key].discard(task_id)
            return True
        return False

    @classmethod
    def is_active(cls, task_id: str, client_id: Optional[str] = None) -> bool:
        client_key = cls._get_client_key(client_id)
        return client_key in cls.active_tasks and task_id in cls.active_tasks[client_key]

    @classmethod
    def get_active_tasks(cls, client_id: Optional[str] = None) -> List[str]:
        client_key = cls._get_client_key(client_id)
        return list(cls.active_tasks.get(client_key, set()))

    @classmethod
    def get_all_tasks(cls) -> Dict[str, List[str]]:
        return {client_id: list(tasks) for client_id, tasks in cls.active_tasks.items()}

    @classmethod
    def cleanup_client(cls, client_id: str) -> int:
        client_key = cls._get_client_key(client_id)
        if client_key in cls.active_tasks:
            task_count = len(cls.active_tasks[client_key])
            del cls.active_tasks[client_key]
            return task_count
        return 0

    @classmethod
    def get_task_count(cls, client_id: Optional[str] = None) -> int:
        client_key = cls._get_client_key(client_id)
        return len(cls.active_tasks.get(client_key, set()))


class FileCleanupManager:
    def __init__(self, download_path="downloads", max_age_hours=24):
        self.download_path = download_path
        self.max_age_hours = max_age_hours
        self.total_cleaned = 0
        self.last_cleanup = 0

    async def cleanup_old_files(self):
        if not os.path.exists(self.download_path):
            return 0

        now = time.time()
        max_age_seconds = self.max_age_hours * 3600
        cleaned_count = 0
        freed_space = 0

        try:
            for filename in os.listdir(self.download_path):
                filepath = os.path.join(self.download_path, filename)

                try:
                    if os.path.isfile(filepath):
                        file_age = now - os.path.getmtime(filepath)

                        if file_age > max_age_seconds:
                            file_size = os.path.getsize(filepath)
                            os.remove(filepath)
                            cleaned_count += 1
                            freed_space += file_size

                except Exception as e:
                    logger.warning(f"Failed to cleanup {filepath}: {e}")

            if cleaned_count > 0:
                logger.info(f"🧹 Cleaned {cleaned_count} files, " f"freed {freed_space / 1024 / 1024:.2f}MB")

            self.total_cleaned += cleaned_count
            self.last_cleanup = time.time()
            return cleaned_count

        except Exception as e:
            logger.error(f"Error during file cleanup: {e}")
            return 0

    async def start_cleanup_scheduler(self, interval_hours=6):
        logger.info(f"Starting file cleanup scheduler (every {interval_hours}h)")

        while True:
            try:
                await asyncio.sleep(interval_hours * 3600)
                await self.cleanup_old_files()
            except asyncio.CancelledError:
                logger.info("File cleanup scheduler stopped")
                break
            except Exception as e:
                logger.error(f"Error in cleanup scheduler: {e}")
