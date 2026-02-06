import asyncio

from src.config import DEVS
from src.helpers import MessageHelpers


async def toxic_cmd(client, message, langs):
    command = message.command[0]
    if command == "ngentot":
        y = await message.edit_or_reply("**WOYY NGENTOD!!**")
        await asyncio.sleep(3)
        await y.edit("**JANGAN SOK JAGOAN DAH LU**")
        await asyncio.sleep(3)
        await y.edit("**MUKA MASIH KAYA KONTOL AJA**")
        await asyncio.sleep(3)
        await y.edit("**BANGGA LU HAHAHAHA**")
        await asyncio.sleep(3)
        await y.edit("**COBA DEH NGACA MUKA LU KAN HINA BANGET**")
        await asyncio.sleep(13)
        await y.edit("**HAHAHAHA**")
        await asyncio.sleep(3)
        await y.edit("**MAKANYA GANTENG KONTOL**")
        await asyncio.sleep(3)
        await y.edit("**BIAR MUKALU GAK DIHINA TERUS**")
        await asyncio.sleep(3)
        await y.edit("**SAMA ORANG LAIN**")
        await asyncio.sleep(3)
        return await y.edit("**HAHAHAHA**")
    elif command == "ngatain":
        y = await message.edit_or_reply("**BABI!!**")
        await asyncio.sleep(3)
        await y.edit("**MUKA LU KAYA BABI**")
        await asyncio.sleep(3)
        await y.edit("**OTAK LU TUH KAYA KONTOL**")
        await asyncio.sleep(3)
        await y.edit("**MUKA LU HINA BANGET**")
        await asyncio.sleep(3)
        await y.edit("**OTAK LU KAYA BATU**")
        await asyncio.sleep(3)
        await y.edit("**HAHAHAHA**")
        await asyncio.sleep(3)
        await y.edit("**MAKANYA JANGAN SANGEAN MULU**")
        await asyncio.sleep(3)
        await y.edit("**KONTOL LU AJA MASIH BENGKOK**")
        await asyncio.sleep(3)
        await y.edit("**EHHH SANGE NYA MAU DAPAT YANG CANTIK**")
        await asyncio.sleep(1)
        return await y.edit("**HAHAHAHA**")
    elif command == "goblok":
        y = await message.edit_or_reply("**WOYY GOBLOK!!**")
        await asyncio.sleep(3)
        await y.edit("**KO LU GOBLOK BANGET SIH**")
        await asyncio.sleep(3)
        await y.edit("**OTAK LU TUH KAYA KONTOL**")
        await asyncio.sleep(3)
        await y.edit("**YANG LEMBEK KETIKA LEMAH**")
        await asyncio.sleep(3)
        await y.edit("**DAN KERAS KETIKA LU SANGE GOBLOK**")
        await asyncio.sleep(3)
        await y.edit("**HAHAHAHA**")
        await asyncio.sleep(3)
        await y.edit("**MAKANYA JANGAN SANGEAN MULU**")
        await asyncio.sleep(3)
        await y.edit("**MUKA LU AJA KAYA ASPAL JALANAN**")
        await asyncio.sleep(3)
        await y.edit("**EHHH SANGE NYA MAU DAPAT YANG CANTIK**")
        await asyncio.sleep(3)
        return await y.edit("**HAHAHAHA**")
    elif command == "yatim":
        y = await message.edit_or_reply("`Hai Anak Kontol 🙈, Jangan Lupa Makan Yaa`")
        await asyncio.sleep(3)
        await y.edit("`Jangan Bilang Lu Ga Dikasih Makan Sama Ortu 😁`")
        await asyncio.sleep(3)
        await y.edit("`APA PERLU GUA SANTUNIN ?? 🙈🙈 xixixi`")
        await asyncio.sleep(3)
        await y.edit("`OH IYAA LUPAAA, LU KAN BEBAN KELUARGA 🤣`")
        await asyncio.sleep(3)
        await y.edit("`MANA MUNGKIN ORTU LU PEDULII xixixi 🙈`")
        await asyncio.sleep(3)
        await y.edit("`KETAWA DULU BOLEH KALI YAA 😁`")
        await asyncio.sleep(3)
        await y.edit("`HAHAHAHAHAHAHA`")
        await asyncio.sleep(3)
        await y.edit("`KASIAN ORTUNYAA GAPEDULIII 🙈🤣`")
        await asyncio.sleep(3)
        await y.edit("`MAAF YA, CANDAA BEBANNNN xixixi 🙈`")
        await asyncio.sleep(3)
        return await y.edit("`Tapi Bo'ong Hiyahiyahiya`")
    elif command == "hina":
        y = await message.edit_or_reply("**IZIN PANTUN BANG...**")
        await asyncio.sleep(1.8)
        await y.edit("**KETEMU SI MAMAS DIAJAKIN KE CIBINONG...**")
        await asyncio.sleep(1.8)
        await y.edit("**PULANG NYE DIANTERIN MAKE KOPAJA...**")
        await asyncio.sleep(1.8)
        await y.edit("**EH BOCAH AMPAS TITISAN DAJJAL...**")
        await asyncio.sleep(1.8)
        await y.edit("**MUKA HINA KEK ODONG ODONG**")
        await asyncio.sleep(1.8)
        await y.edit("**GA USAH SO KERAS DEH LU KALO MENTAL BLOM SEKERAS BAJA...**")
        await asyncio.sleep(1.8)
        await y.edit("**LUH ITU MANUSIA...**")
        await asyncio.sleep(1.8)
        await y.edit("**MANUSIA HINA YANG DI CIPTAKAN DENGAN SECARA HINA**")
        await asyncio.sleep(1.8)
        return await y.edit("**MANUSIA HINA YANG DI CIPTAKAN DENGAN SECARA HINA EMANG PANTES UNTUK DI HINA HINA...**")
    elif command == "alay":
        y = await message.edit_or_reply("**Eh Kamu Ganteng-ganteng**")
        await asyncio.sleep(1.8)
        await y.edit("**Kok Alay Banget**")
        await asyncio.sleep(1.8)
        await y.edit("**Spam Bot Mulu**")
        await asyncio.sleep(1.8)
        await y.edit("**Baru Bikin Userbot Ya??**")
        await asyncio.sleep(1.8)
        return await y.edit("**Pantes Norak Xixixi**")
    elif command == "ngaca":
        y = await message.edit_or_reply("**IZIN NUMPANG PANTUN BANG...**")
        await asyncio.sleep(1.8)
        await y.edit("**BELI SEPATU KACA KE CHINA...**")
        await asyncio.sleep(1.8)
        await y.edit("**ASEEEKKKK 🤪**")
        await asyncio.sleep(1.8)
        await y.edit("**NGACA DULU BARU NGEHINA KONTOL...**")
        await asyncio.sleep(1.8)
        await y.edit("**UDAH BULUK ITEM PENDEK BERPONI BAJU KEGEDEAN KAYAK JAMET**")
        await asyncio.sleep(1.8)
        await y.edit("**UDAH BULUK ITEM SOK-SOK AN MAU NGEHINA GUA KONTOL**")
        await asyncio.sleep(1.8)
        return await y.edit("**KENA KAN MENTAL LU...**")
    elif command == "kontol":
        y = await message.edit_or_reply("**LU KONTOLL**")
        await asyncio.sleep(2.5)
        await y.edit("**LU ANAK KONTOLL**")
        await asyncio.sleep(2.5)
        await y.edit("**DI BIKIN DARI KONTOLL**")
        await asyncio.sleep(2.5)
        await y.edit("**MUKALU PERSIS KONTOLL**")
        await asyncio.sleep(2.5)
        await y.edit("**DASAR ANAK NGONTOLLLL**")
        await asyncio.sleep(2.5)
        await y.edit("**NOLEP KONTOLL**")
        await asyncio.sleep(2.5)
        await y.edit("**NGERUSUH KONTOLL**")
        await asyncio.sleep(2.5)
        await y.edit("**BENER BENER KONTOL**")
        await asyncio.sleep(2.5)
        await y.edit("**PADAHAL LO GAPUNYA KONTOLL**")
        await asyncio.sleep(2.5)
        await y.edit("**MENDING LO OPERASI KONTOLL**")
        await asyncio.sleep(2.5)
        await y.edit("**BIAR LO PUNYA KONTOLL**")
        await asyncio.sleep(2.5)
        return await y.edit("**KASIAN CACAD GAPUNYA KONTOLL**")


async def alfabet_cmd(client, message, langs):
    if message.reply_to_message and message.reply_to_message.from_user.id in DEVS:
        return await message.edit_or_reply("**AKUN LO MO ILANG BANGSAT??**")
    command = message.command[0]
    if command == "a":
        await message.edit_or_reply(
            "**ANAK KONTOL, MUKA KEK JEMBUT MASIH MAEN TELE ?**",
            reply_to_message_id=MessageHelpers.ReplyCheck(message),
        )
    elif command == "b":
        await message.edit_or_reply(
            "**BAJINGAN!! KEREN LOE GITU ? CUIH ANAK HASIL CLONE BELAGU**",
            reply_to_message_id=MessageHelpers.ReplyCheck(message),
        )
    elif command == "c":
        await message.edit_or_reply(
            "**CEBOK LAH DEK MINIMAL SEBELUM TYPING!!**",
            reply_to_message_id=MessageHelpers.ReplyCheck(message),
        )
    elif command == "d":
        await message.edit_or_reply(
            "**DARI KEMAREN GW LIATIN MUKA LU KAGA BENER-BENER!! KEBENGKEL LAS DULU SONO. TAMBEL ITU MUKA LOE YANH BOPAK**",
            reply_to_message_id=MessageHelpers.ReplyCheck(message),
        )
    elif command == "e":
        await message.edit_or_reply(
            "**EALAH INI TOH PETINGGI TELE ? JUJURLY MUKA LU KEK JAMET PASAR SENEN BANG. MENDING LOE NGADUK SEMEN!!**",
            reply_to_message_id=MessageHelpers.ReplyCheck(message),
        )
    elif command == "f":
        await message.edit_or_reply(
            "**FANTAT LOE BURIK YA ? SOALNYA MUKA LU KEREMIAN!!**",
            reply_to_message_id=MessageHelpers.ReplyCheck(message),
        )
    elif command == "g":
        await message.edit_or_reply(
            "**GOBLOK DIPIARA!! MEMEG NOH LOE PIARA BIAR BANYAK ANAK!!**",
            reply_to_message_id=MessageHelpers.ReplyCheck(message),
        )
    elif command == "h":
        await message.edit_or_reply(
            "**HAHAHAHA KOK DIEM ? BINGUNG YA LOE BACOT APAAN**",
            reply_to_message_id=MessageHelpers.ReplyCheck(message),
        )
    elif command == "i":
        await message.edit_or_reply(
            "**IDIH NAJIS BET PESAN GW DIREP AMA BOCAH KEK LOE**",
            reply_to_message_id=MessageHelpers.ReplyCheck(message),
        )
    elif command == "j":
        await message.edit_or_reply(
            "**JEMBUT LOE DAH DICUCI BELOM SI ? KOK BAU JEMBUT INI YA??**",
            reply_to_message_id=MessageHelpers.ReplyCheck(message),
        )
    elif command == "k":
        await message.edit_or_reply(
            "**KALO TYPING YANG BENER DEK!! POTRET BOCAH KAGA PERNAH MAKAN PAPAN TULIS SEKOLAH AN**",
            reply_to_message_id=MessageHelpers.ReplyCheck(message),
        )
    elif command == "l":
        await message.edit_or_reply(
            "**LAGI NGAPA BAE SI BOCAH ?? ETT DAH GW BANTING, GW GEDIK, GW BANDUT MATI LOE!!**",
            reply_to_message_id=MessageHelpers.ReplyCheck(message),
        )
    elif command == "m":
        await message.edit_or_reply(
            "**MEMEG EMA LO BURIK YA ? MUKA LO ITU KAYA DAKI MULU KAYA PINGGIRAN PANTAT BANYAK TAI KERING**",
            reply_to_message_id=MessageHelpers.ReplyCheck(message),
        )
    elif command == "n":
        await message.edit_or_reply(
            "**NETE DULU SONO BARU NGEBACOT, LAA BOCAH NGOMONG KEK SAMBIL MAKAN PASIR. MANA TAI KUCING MULU!!**",
            reply_to_message_id=MessageHelpers.ReplyCheck(message),
        )
    elif command == "o":
        await message.edit_or_reply(
            "**OHHH INI ORANG NYA? YANG SUKA NYOLONG ? PENGAMGGURAN ? MAKAN DUIT HARAM ? NGENTOT TIAP HARI ? BAHAHAHHA ORA PANTES BET MUKA-MUKA BOCAH AUTIS**",
            reply_to_message_id=MessageHelpers.ReplyCheck(message),
        )
    elif command == "p":
        await message.edit_or_reply(
            "**P for peler, MEMEK**",
            reply_to_message_id=MessageHelpers.ReplyCheck(message),
        )
    elif command == "r":
        await message.edit_or_reply(
            "**RAME AMAT YA, KEREN KALI MAH BEGITU? LAA BOCAH BARU LAHIR KEMAREN BANYAK GAYA. TONG TONG!! EMA LO NYESEL KEK NYA LAHIRIN MAKHLUK KE LU!!**",
            reply_to_message_id=MessageHelpers.ReplyCheck(message),
        )
    elif command == "s":
        await message.edit_or_reply(
            "**SIAPA ? EMA LU SIAPA ? KAGA MIRIP EMA AMA BABA LU. ANAK BOLEH MUNGUT DI PINGGIR GOT KALI LU!!**",
            reply_to_message_id=MessageHelpers.ReplyCheck(message),
        )
    elif command == "t":
        await message.edit_or_reply(
            "**TUMAN, BOCAH TUMAN. DIKASIH PANGGUNA LANTAS BAE BERTINGKAH. MENDING CAKEP LA MUKA KAYA PANTAT PENGAMEN KAGA MANDI 1 MINGGU**",
            reply_to_message_id=MessageHelpers.ReplyCheck(message),
        )
    elif command == "u":
        await message.edit_or_reply(
            "**UNTUNG GW BUKAN TEMEN NYA DIA, BUNUH BAE MAKHLUK KAYA GINI. EMANYA JUGA IKHLAS KALI DIA MATI!!**",
            reply_to_message_id=MessageHelpers.ReplyCheck(message),
        )
    elif command == "v":
        await message.edit_or_reply(
            "**APA KONTOL?**",
            reply_to_message_id=MessageHelpers.ReplyCheck(message),
        )
    elif command == "w":
        await message.edit_or_reply(
            "**WAH BAJINGAN INI LAMA LAMA KAYA JEMBUT, GA BENER BENTUKNYA!!**",
            reply_to_message_id=MessageHelpers.ReplyCheck(message),
        )
    elif command == "x":
        await message.edit_or_reply(
            "**DIEM MEMEG, MUKA JERAWATN BANYAK BACOT LU!!**",
            reply_to_message_id=MessageHelpers.ReplyCheck(message),
        )
    elif command == "z":
        await message.edit_or_reply(
            "**DIEM BANGSAT, BACOT MULU DARI KEMAREN. JADI BEBAN DOANG BELAGU LU. GAWE TONG GAWE, LAA PUNYA AKAL SI DIDIEMIN KAGA DIPAKE**",
            reply_to_message_id=MessageHelpers.ReplyCheck(message),
        )
    return
