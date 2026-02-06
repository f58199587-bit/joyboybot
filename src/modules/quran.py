from src.command import listsurah_cmd, quran_cmd
from src.helpers import mycmd

__MODULE_ID__ = "quran"


IS_BASIC = True


@mycmd("listsurah", scope="navy")
async def _(client, message, langs):
    return await listsurah_cmd(client, message, langs)


@mycmd(["surat", "surah", "quran"], scope="navy")
async def _(client, message, langs):
    return await quran_cmd(client, message, langs)
