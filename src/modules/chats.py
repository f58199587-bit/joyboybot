from src.command import (
    cc_cmd,
    cekmember_cmd,
    cekmsg_cmd,
    cekonline_cmd,
    clean_up_member,
    create_cmd,
    endchat_cmd,
    getlink_cmd,
)
from src.helpers import mycmd

__MODULE_ID__ = "chats"


IS_BASIC = True


@mycmd("cc", scope="navy")
async def _(client, message, langs):
    return await cc_cmd(client, message, langs)


@mycmd("endchat", scope="navy")
async def _(client, message, langs):
    return await endchat_cmd(client, message, langs)


@mycmd("create", scope="navy")
async def _(client, message, langs):
    return await create_cmd(client, message, langs)


@mycmd("getlink", scope="navy")
async def _(client, message, langs):
    return await getlink_cmd(client, message, langs)


@mycmd("cekmember", scope="navy")
async def _(client, message, langs):
    return await cekmember_cmd(client, message, langs)


@mycmd("cekonline", scope="navy")
async def _(client, message, langs):
    return await cekonline_cmd(client, message, langs)


@mycmd("cekmsg", scope="navy")
async def _(client, message, langs):
    return await cekmsg_cmd(client, message, langs)


@mycmd("cleanup", scope="navy")
async def _(client, message, langs):
    return await clean_up_member(client, message, langs)
