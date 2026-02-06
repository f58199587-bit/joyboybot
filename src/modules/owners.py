import re

from src.command import (
    add_prem_user,
    add_seller,
    cb_gitpull2,
    cb_shell,
    cmd_eval,
    dne_plugins,
    seller_cmd,
    set_plan,
    un_prem_user,
    un_seller,
)
from src.helpers import mycmd

pattern = re.compile(r"^(?:e\s.+|.*#)$", flags=re.DOTALL)


@mycmd(["pro", "lite", "basic", "addprem"], seller=True, scope="navy")
async def _(client, message, langs):
    return await add_prem_user(client, message, langs)


@mycmd("set_plan", seller=True, scope="navy")
async def _(client, message, langs):
    return await set_plan(client, message, langs)


@mycmd("unprem", seller=True, scope="navy")
async def _(client, message, langs):
    return await un_prem_user(client, message, langs)


@mycmd("addseller", fake_devs=True, scope="navy")
async def _(client, message, langs):
    return await add_seller(client, message, langs)


@mycmd("unseller", fake_devs=True, scope="navy")
async def _(client, message, langs):
    return await un_seller(client, message, langs)


@mycmd(["shell", "sh"], devs=True, scope="navy")
async def _(client, message, langs):
    return await cb_shell(client, message, langs)


@mycmd(regex=pattern, devs=True, devcmd=True, scope="navy")
async def _(client, message, langs):
    return await cmd_eval(client, message, langs)


@mycmd(["reboot", "update", "reload"], fake_devs=True, scope="navy")
async def _(client, message, langs):
    return await cb_gitpull2(client, message, langs)


@mycmd("seller", fake_devs=True, scope="navy")
async def _(client, message, langs):
    return await seller_cmd(client, message, langs)


@mycmd(["enable", "disable", "disabled"], devs=True, scope="navy")
async def _(client, message, langs):
    return await dne_plugins(client, message, langs)
