from pyrogram import filters
from src.command import create_fake_quote, iqc_cmd, qcolor_cmd, qoutly_cmd, quotly_cmd2
from src.helpers import mycmd

__MODULE_ID__ = "quote"


IS_BASIC = True


@mycmd("q", scope="navy", sudo=False, filter=filters.me)
async def _(client, message, langs):
    return await quotly_cmd2(client, message, langs)


@mycmd(["qcolor", "iqc", "mq", "q2"], scope="navy")
async def _(client, message, langs):
    if message.command[0] == "qcolor":
        return await qcolor_cmd(client, message, langs)
    elif message.command[0] == "iqc":
        return await iqc_cmd(client, message, langs)
    elif message.command[0] == "mq":
        return await create_fake_quote(client, message, langs)
