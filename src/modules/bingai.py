from src.command import bingai_cmd
from src.command.gen_img_command import cai_genimg_cmd
from src.helpers import mycmd

IS_PRO = True

__MODULE_ID__ = "bingai"


@mycmd("bingai", scope="navy")
async def _(client, message, langs):
    return await bingai_cmd(client, message, langs)


@mycmd("caigen", scope="navy")
async def _(client, message, langs):
    return await cai_genimg_cmd(client, message, langs)
