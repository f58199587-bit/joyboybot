from src.command import clearnotes_cmd, getnote_cmd, listnotes_cmd, savenote_cmd
from src.helpers import mycmd

__MODULE_ID__ = "notes"


@mycmd("save", scope="navy")
async def _(client, message, langs):
    return await savenote_cmd(client, message, langs)


@mycmd("get", scope="navy")
async def _(client, message, langs):
    return await getnote_cmd(client, message, langs)


@mycmd("notes", scope="navy")
async def _(client, message, langs):
    return await listnotes_cmd(client, message, langs)


@mycmd("clear", scope="navy")
async def _(client, message, langs):
    return await clearnotes_cmd(client, message, langs)
