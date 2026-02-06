from src.command import auto_reply_trigger, autorep_cmd
from src.helpers import mycmd

__MODULE_ID__ = "autorep"

IS_BASIC = True


@mycmd("autorep", scope="navy")
async def _(client, message, langs):
    return await autorep_cmd(client, message, langs)


@mycmd._costum_cmd("AUTOREPLY", scope="navy")
async def _(client, message, langs):
    return await auto_reply_trigger(client, message, langs)
