import asyncio
import os
from pyrogram import Client, filters
from pyrogram.errors import SessionPasswordNeeded

# ───────────────
# إعدادات من البيئة
# ───────────────
API_ID = int(os.getenv("API_ID"))
API_HASH = os.getenv("API_HASH")
BOT_TOKEN = os.getenv("BOT_TOKEN")

bot = Client("bot", api_id=API_ID, api_hash=API_HASH, bot_token=BOT_TOKEN)

user_steps = {}
enabled_users = {}


# ───────────────
# تشغيل اليوزر
# ───────────────
async def run_user(session, user_id):
    app = Client(
        f"user_{user_id}",
        api_id=API_ID,
        api_hash=API_HASH,
        session_string=session
    )

    enabled_users[user_id] = False

    @app.on_message(filters.me)
    async def dot_system(client, msg):
        text = msg.text

        if not text:
            return

        # أوامر
        if text == ".تفعيل":
            enabled_users[user_id] = True
            await msg.edit("✅ تم التفعيل")
            return

        if text == ".تعطيل":
            enabled_users[user_id] = False
            await msg.edit("❌ تم التعطيل")
            return

        # إذا مو مفعل
        if not enabled_users.get(user_id):
            return

        # تجاهل الأوامر
        if text.startswith("."):
            return

        # إذا ما منتهي بـ " ."
        if not text.endswith(" ."):
            await msg.edit(text + " .")

    await app.start()
    print(f"✅ اشتغل للمستخدم {user_id}")
    await asyncio.Event().wait()


# ───────────────
# واجهة البوت
# ───────────────
@bot.on_message(filters.command("start") & filters.private)
async def start(client, message):
    await message.reply(
        "هلا 👋\n\n"
        "أرسل:\n"
        "رقم → للتسجيل برقمك\n"
        "سيزون → لإضافة Session"
    )
    user_steps[message.chat.id] = {"step": "choose"}


@bot.on_message(filters.private & filters.text)
async def handler(client, message):
    cid = message.chat.id
    text = message.text.strip()

    if cid not in user_steps:
        return

    step = user_steps[cid]["step"]

    if step == "choose":
        if text == "رقم":
            user_steps[cid]["step"] = "phone"
            await message.reply("📱 أرسل رقمك مع رمز الدولة")
        elif text == "سيزون":
            user_steps[cid]["step"] = "session"
            await message.reply("🔑 أرسل السيزون")

    elif step == "phone":
        tmp = Client(None, api_id=API_ID, api_hash=API_HASH, in_memory=True)
        await tmp.connect()

        try:
            sent = await tmp.send_code(text)
            user_steps[cid] = {
                "client": tmp,
                "phone": text,
                "hash": sent.phone_code_hash,
                "step": "code"
            }
            await message.reply("📩 أرسل الكود")
        except Exception as e:
            await message.reply(f"❌ خطأ: {e}")

    elif step == "code":
        data = user_steps[cid]
        try:
            await data["client"].sign_in(
                data["phone"],
                data["hash"],
                text
            )
            session = await data["client"].export_session_string()
            await data["client"].disconnect()

            asyncio.create_task(run_user(session, cid))
            await message.reply("✅ تم تسجيل الدخول")

            del user_steps[cid]

        except SessionPasswordNeeded:
            user_steps[cid]["step"] = "pass"
            await message.reply("🔐 أرسل كلمة السر")

    elif step == "pass":
        data = user_steps[cid]
        await data["client"].check_password(text)

        session = await data["client"].export_session_string()
        await data["client"].disconnect()

        asyncio.create_task(run_user(session, cid))
        await message.reply("✅ تم تسجيل الدخول")

        del user_steps[cid]

    elif step == "session":
        asyncio.create_task(run_user(text, cid))
        await message.reply("✅ تم التشغيل")
        del user_steps[cid]


print("🚀 Bot Running...")
bot.run()
