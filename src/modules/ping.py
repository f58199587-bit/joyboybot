from src.command import absen_cmd, mping_cmd, settext_cmd
from src.helpers import mycmd


@mycmd("set_text", scope="navy")
async def _(client, message, langs):
    return await settext_cmd(client, message, langs)


@mycmd("ping", multicmd=True, scope="navy")
async def _(client, message, langs):
    return await mping_cmd(client, message, langs)


@mycmd("absen", fakedevcmd=True, devcmd=True, scope="navy")
async def _(client, message, langs):
    return await absen_cmd(client, message, langs)
