from src.command import (
    list_recordings,
    recording_status,
    start_recording,
    stop_recording,
)
from src.helpers import mycmd

__MODULE_ID__ = "record"

IS_PRO = True


@mycmd("record", group=True, scope="navy", is_calls=True)
async def _(client, message, langs):
    if len(message.command) < 2:
        return
    args = message.command
    action = args[1].lower()
    if action == "start":
        return await start_recording(client, message, langs)
    elif action == "stop":
        return await stop_recording(client, message, langs)
    elif action == "list":
        return await list_recordings(client, message, langs)
    elif action == "status":
        return await recording_status(client, message, langs)
