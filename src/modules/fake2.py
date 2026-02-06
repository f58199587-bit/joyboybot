from src.command import create_fake_sosmed
from src.helpers import mycmd

IS_BASIC = True

__MODULE_ID__ = "fake-2"


@mycmd(["wa", "ig", "tweet"], scope="navy")
async def _(client, message, langs):
    return await create_fake_sosmed(client, message, langs)
