__MODULE_ID__ = "tagall"


from src.command import all_cmd, tagadmins_cmd
from src.helpers import mycmd

IS_BASIC = True


@mycmd(["all", "tagall"], group=True, scope="navy")
async def _(client, message, langs):
    return await all_cmd(client, message, langs)


@mycmd(regex=r"^(@admins)", group=True, scope="navy")
async def _(client, message, langs):
    return await tagadmins_cmd(client, message, langs)
