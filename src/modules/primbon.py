from src.command import artiname_cmd, tafsir_cmd, zodiak_cmd
from src.helpers import mycmd

__MODULE_ID__ = "primbon"


IS_PRO = True


@mycmd(["artinama", "nama"], scope="navy")
async def _(client, message, langs):
    return await artiname_cmd(client, message, langs)


@mycmd(["artimimpi", "mimpi"], scope="navy")
async def _(client, message, langs):
    return await tafsir_cmd(client, message, langs)


@mycmd(["zodiak", "zodiac"], scope="navy")
async def _(client, message, langs):
    return await zodiak_cmd(client, message, langs)
