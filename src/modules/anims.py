from src.command import (
    adadino_cmd,
    ange_cmd,
    anjg_cmd,
    awk_cmd,
    babi_cmd,
    bundir_cmd,
    hack_cmd,
    heli_cmd,
    hmmm_cmd,
    kntl_cmd,
    kocokk_cmd,
    lipkoll_cmd,
    lopeyu_cmd,
    nahh_cmd,
    nakall_cmd,
    peace_cmd,
    pns_cmd,
    rumah_cmd,
    sponge_cmd,
    syg_cmd,
    tank_cmd,
    tembak_cmd,
    tq_cmd,
    ysaja_cmd,
)
from src.helpers import mycmd

DEFAULTUSER = "Nay"


NOBLE = [
    "╲╲╲┏━━┓╭━━━╮╱╱╱\n╲╲╲┗┓┏┛┃╭━╮┃╱╱╱\n╲╲╲╲┃┃┏┫┃╭┻┻┓╱╱\n╱╱╱┏╯╰╯┃╰┫┏━╯╱╱\n╱╱┏┻━┳┳┻━┫┗┓╱╱╱\n╱╱╰━┓┃┃╲┏┫┏┛╲╲╲\n╱╱╱╱┃╰╯╲┃┃┗━╮╲╲\n╱╱╱╱╰━━━╯╰━━┛╲╲",
    "┏━╮\n┃▔┃▂▂┏━━┓┏━┳━━━┓\n┃▂┣━━┻━╮┃┃▂┃▂┏━╯\n┃▔┃▔╭╮▔┃┃┃▔┃▔┗━┓\n┃▂┃▂╰╯▂┃┗╯▂┃▂▂▂┃\n┃▔┗━━━╮┃▔▔▔┃▔┏━╯\n┃▂▂▂▂▂┣╯▂▂▂┃▂┗━╮\n┗━━━━━┻━━━━┻━━━┛",
    "┏┓┏━┳━┳━┳━┓\n┃┗┫╋┣┓┃┏┫┻┫\n┗━┻━┛┗━┛┗━┛\n────­­­­­­­­­YOU────",
    "╦──╔╗─╗╔─╔ ─\n║──║║─║║─╠ ─\n╚═─╚╝─╚╝─╚ ─\n╦─╦─╔╗─╦╦   \n╚╦╝─║║─║║ \n─╩──╚╝─╚╝",
    "╔══╗....<3 \n╚╗╔╝..('\\../') \n╔╝╚╗..( •.• ) \n╚══╝..(,,)(,,) \n╔╗╔═╦╦╦═╗ ╔╗╔╗ \n║╚╣║║║║╩╣ ║╚╝║ \n╚═╩═╩═╩═╝ ╚══╝",
    "░I░L░O░V░E░Y░O░U░",
    "┈┈╭━╱▔▔▔▔╲━╮┈┈┈\n┈┈╰╱╭▅╮╭▅╮╲╯┈┈┈\n╳┈┈▏╰┈▅▅┈╯▕┈┈┈┈\n┈┈┈╲┈╰━━╯┈╱┈┈╳┈\n┈┈┈╱╱▔╲╱▔╲╲┈┈┈┈\n┈╭━╮▔▏┊┊▕▔╭━╮┈╳\n┈┃┊┣▔╲┊┊╱▔┫┊┃┈┈\n┈╰━━━━╲╱━━━━╯┈╳",
    "╔ღ═╗╔╗\n╚╗╔╝║║ღ═╦╦╦═ღ\n╔╝╚╗ღ╚╣║║║║╠╣\n╚═ღ╝╚═╩═╩ღ╩═╝",
    "╔══╗ \n╚╗╔╝ \n╔╝(¯'v'¯) \n╚══'.¸./\n╔╗╔═╦╦╦═╗ ╔╗╔╗ \n║╚╣║║║║╩╣ ║╚╝║ \n╚═╩═╩═╩═╝ ╚══╝",
    "╔╗ \n║║╔═╦═╦═╦═╗ ╔╦╗ \n║╚╣╬╠╗║╔╣╩╣ ║║║ \n╚═╩═╝╚═╝╚═╝ ╚═╝ \n╔═╗ \n║═╬═╦╦╦═╦═╦═╦═╦═╗ \n║╔╣╬║╔╣╩╬╗║╔╣╩╣╔╝ \n╚╝╚═╩╝╚═╝╚═╝╚═╩╝",
    "╔══╗ \n╚╗╔╝ \n╔╝╚╗ \n╚══╝ \n╔╗ \n║║╔═╦╦╦═╗ \n║╚╣║║║║╚╣ \n╚═╩═╩═╩═╝ \n╔╗╔╗ ♥️ \n║╚╝╠═╦╦╗ \n╚╗╔╣║║║║ \n═╚╝╚═╩═╝",
    "╔══╗╔╗  ♡ \n╚╗╔╝║║╔═╦╦╦╔╗ \n╔╝╚╗║╚╣║║║║╔╣ \n╚══╝╚═╩═╩═╩═╝\n­­­─────­­­­­­­­­YOU─────",
    "╭╮╭╮╮╭╮╮╭╮╮╭╮╮ \n┃┃╰╮╯╰╮╯╰╮╯╰╮╯ \n┃┃╭┳━━┳━╮╭━┳━━╮ \n┃┃┃┃╭╮┣╮┃┃╭┫╭╮┃ \n┃╰╯┃╰╯┃┃╰╯┃┃╰┻┻╮ \n╰━━┻━━╯╰━━╯╰━━━╯",
    "┊┊╭━╮┊┊┊┊┊┊┊┊┊┊┊ \n━━╋━╯┊┊┊┊┊┊┊┊┊┊┊ \n┊┊┃┊╭━┳╮╭┓┊╭╮╭━╮ \n╭━╋━╋━╯┣╯┃┊┃╰╋━╯ \n╰━╯┊╰━━╯┊╰━┛┊╰━━",
]


__MODULE_ID__ = "animasi"


IS_BASIC = True


@mycmd("loveyou", scope="navy")
async def _(client, message, langs):
    return await lopeyu_cmd(client, message, langs)


@mycmd("hmm", scope="navy")
async def _(client, message, langs):
    return await hmmm_cmd(client, message, langs)


@mycmd("kntl", scope="navy")
async def _(client, message, langs):
    return await kntl_cmd(client, message, langs)


@mycmd("penis", scope="navy")
async def _(client, message, langs):
    return await pns_cmd(client, message, langs)


@mycmd("heli", scope="navy")
async def _(client, message, langs):
    return await heli_cmd(client, message, langs)


@mycmd("tembak", scope="navy")
async def _(client, message, langs):
    return await tembak_cmd(client, message, langs)


@mycmd("bundir", scope="navy")
async def _(client, message, langs):
    return await bundir_cmd(client, message, langs)


@mycmd("awk", scope="navy")
async def _(client, message, langs):
    return await awk_cmd(client, message, langs)


@mycmd("y", scope="navy")
async def _(client, message, langs):
    return await ysaja_cmd(client, message, langs)


@mycmd("tank", scope="navy")
async def _(client, message, langs):
    return await tank_cmd(client, message, langs)


@mycmd("babi", scope="navy")
async def _(client, message, langs):
    return await babi_cmd(client, message, langs)


@mycmd("ange", scope="navy")
async def _(client, message, langs):
    return await ange_cmd(client, message, langs)


@mycmd("lipkol", scope="navy")
async def _(client, message, langs):
    return await lipkoll_cmd(client, message, langs)


@mycmd("nakal", scope="navy")
async def _(client, message, langs):
    return await nakall_cmd(client, message, langs)


@mycmd("piss", scope="navy")
async def _(client, message, langs):
    return await peace_cmd(client, message, langs)


@mycmd("spongebob", scope="navy")
async def _(client, message, langs):
    return await sponge_cmd(client, message, langs)


@mycmd("kocok", scope="navy")
async def _(client, message, langs):
    return await kocokk_cmd(client, message, langs)


@mycmd("dino", scope="navy")
async def _(client, message, langs):
    return await adadino_cmd(client, message, langs)


@mycmd("ajg", scope="navy")
async def _(client, message, langs):
    return await anjg_cmd(client, message, langs)


@mycmd("nah", scope="navy")
async def _(client, message, langs):
    return await nahh_cmd(client, message, langs)


@mycmd("tq", scope="navy")
async def _(client, message, langs):
    return await tq_cmd(client, message, langs)


@mycmd("rumah", scope="navy")
async def _(client, message, langs):
    return await rumah_cmd(client, message, langs)


@mycmd("syg", scope="navy")
async def _(client, message, langs):
    return await syg_cmd(client, message, langs)


@mycmd("hack", scope="navy")
async def _(client, message, langs):
    return await hack_cmd(client, message, langs)
