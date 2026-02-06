from src.command import alfabet_cmd, toxic_cmd
from src.helpers import mycmd

__MODULE_ID__ = "toxic"


IS_BASIC = True


@mycmd(["ngentot", "ngatain", "goblok", "yatim", "hina", "alay", "ngaca", "kontol"], scope="navy")
async def _(client, message, langs):
    return await toxic_cmd(client, message, langs)


@mycmd(
    ["a", "b", "c", "d", "e", "f", "g", "h", "i", "j", "k", "l", "m", "o", "p", "r", "s", "t", "u", "v", "w", "x", "z"],
    scope="navy",
)
async def _(client, message, langs):
    return await alfabet_cmd(client, message, langs)
