from src.command import fake_action_cmd, task_cmd
from src.helpers import mycmd

IS_PRO = True

__MODULE_ID__ = "fake"


@mycmd("fake", scope="navy")
async def _(client, message, langs):
    return await fake_action_cmd(client, message, langs)


@mycmd("tasks", scope="navy")
async def _(client, message, langs):
    return await task_cmd(client, message, langs)
