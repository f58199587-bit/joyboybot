from src.command import react2_cmd, react_cmd
from src.helpers import mycmd

__MODULE_ID__ = "reaction"

IS_PRO = True


@mycmd("react", scope="navy")
async def _(client, message, langs):
    return await react_cmd(client, message, langs)


@mycmd("react2", scope="navy")
async def _(client, message, langs):
    return await react2_cmd(client, message, langs)
