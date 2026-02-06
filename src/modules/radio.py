from src.command import radio_cmd_handler
from src.helpers import mycmd

IS_PRO = True


@mycmd(["radio"], scope="navy", is_calls=True)
async def _(client, message, langs):
    return await radio_cmd_handler(client, message, langs)
