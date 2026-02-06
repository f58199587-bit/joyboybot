from src.command import catur_cmd, game_cmd
from src.helpers import mycmd

__MODULE_ID__ = "games"


IS_BASIC = True


@mycmd("catur", scope="navy")
async def _(client, message, langs):
    return await catur_cmd(client, message, langs)


@mycmd("game", scope="navy")
async def _(client, message, langs):
    return await game_cmd(client, message, langs)
