from src.command import locks_cmd, locktypes_cmd, lockunlock_cmd
from src.helpers import mycmd

__MODULE_ID__ = "locks"

IS_PRO = True


@mycmd("locktypes", scope="navy")
async def _(client, message, langs):
    return await locktypes_cmd(client, message, langs)


@mycmd(["lock", "unlock"], group=True, admins=True, scope="navy")
async def _(client, message, langs):
    return await lockunlock_cmd(client, message, langs)


@mycmd("locks", scope="navy")
async def _(client, message, langs):
    return await locks_cmd(client, message, langs)
