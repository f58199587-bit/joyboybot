from src.command import invite_cmd, inviteall_cmd
from src.helpers import mycmd

__MODULE_ID__ = "invite"


@mycmd("invite", scope="navy")
async def _(client, message, langs):
    return await invite_cmd(client, message, langs)


@mycmd("inviteall", scope="navy")
async def _(client, message, langs):
    return await inviteall_cmd(client, message, langs)
