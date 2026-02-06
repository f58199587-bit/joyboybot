from src.command import (
    joinos_cmd,
    joinvc_cmd,
    leavevc_cmd,
    listner_cmd,
    startvc_cmd,
    stopvc_cmd,
    turunos_cmd,
    vctitle_cmd,
)
from src.helpers import mycmd

__MODULE_ID__ = "vctools"


@mycmd("startvc", group=True, scope="navy")
async def _(client, message, langs):
    return await startvc_cmd(client, message, langs)


@mycmd("stopvc", group=True, scope="navy")
async def _(client, message, langs):
    return await stopvc_cmd(client, message, langs)


@mycmd(["joinvc", "jvc"], fakedevcmd=True, scope="navy", is_calls=True)
async def _(client, message, langs):
    return await joinvc_cmd(client, message, langs)


@mycmd(["leavevc", "lvc"], fakedevcmd=True, scope="navy", is_calls=True)
async def _(client, message, langs):
    return await leavevc_cmd(client, message, langs)


@mycmd(["listeners", "listos"], scope="navy", is_calls=True)
async def _(client, message, langs):
    return await listner_cmd(client, message, langs)


@mycmd("vctitle", group=True, scope="navy")
async def _(client, message, langs):
    return await vctitle_cmd(client, message, langs)


@mycmd("joinos", fake_devs=True, scope="navy", is_calls=True)
async def _(client, message, langs):
    return await joinos_cmd(client, message, langs)


@mycmd("turunos", fake_devs=True, scope="navy", is_calls=True)
async def _(client, message, langs):
    return await turunos_cmd(client, message, langs)
