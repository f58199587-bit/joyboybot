from src.command import story_cmd
from src.helpers import mycmd

__MODULE_ID__ = "story"

IS_BASIC = True


@mycmd("story", scope="navy")
async def _(client, message, langs):
    return await story_cmd(client, message, langs)
