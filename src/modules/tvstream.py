from src.command import streamtv_cmd
from src.helpers import mycmd

IS_PRO = True


@mycmd(["streamtv"], scope="navy", is_calls=True)
async def _(client, message, langs):
    return await streamtv_cmd(client, message, langs)
