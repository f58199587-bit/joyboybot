import asyncio
from functools import wraps
from typing import Callable, List, Tuple

import aiocron

from src.logs import logger


class Scheduler:
    def __init__(self):
        self.jobs: List[Tuple[str, Callable]] = []
        self.active_crons = []
        self._is_started = False

    def add_job(self, spec: str, func: Callable):
        self.jobs.append((spec, func))

    def cron(self, spec: str):
        def decorator(func):
            self.add_job(spec, func)

            @wraps(func)
            def wrapper(*args, **kwargs):
                return func(*args, **kwargs)

            return wrapper

        return decorator

    def start(self):
        if self._is_started:
            return

        if aiocron is None:
            raise RuntimeError("aiocron is not installed")

        loop = asyncio.get_event_loop()
        self.active_crons = []
        for spec, func in self.jobs:
            cron = aiocron.crontab(spec, func=func, loop=loop)
            self.active_crons.append(cron)

        self._is_started = True
        logger.info(f"✅ Started {len(self.jobs)} scheduled jobs")

    def stop(self):
        if not self._is_started:
            return

        count = 0
        for cron in self.active_crons:
            cron.stop()
            count += 1

        self.active_crons.clear()
        self._is_started = False
        logger.info(f"🛑 Stopped {count} scheduled jobs")

    def get_jobs_info(self):
        return [{"spec": spec, "func": func.__name__} for spec, func in self.jobs]
