# Tune/utils/database.py - FULL MERGE
# Authored By itz arjuna © 2025

import random
from datetime import datetime
from typing import Dict, List, Union
import motor.motor_asyncio
from Tune import userbot
from Tune import config

# ═══════════════════════════════════════════════════════
# MongoDB Connection
# ═══════════════════════════════════════════════════════
client = motor.motor_asyncio.AsyncIOMotorClient(config.MONGO_DB_URI)
mongodb = client["TuneDB"]

# ═══════════════════════════════════════════════════════
# Collections
# ═══════════════════════════════════════════════════════
# Handler collections
welcome_db = mongodb.welcome_settings
nsfw_filters = mongodb.nsfw_filters
nsfw_custom_words = mongodb.nsfw_custom_words
recurring_msgs = mongodb.recurring_msgs
night_mode = mongodb.night_mode
tagalert_users = mongodb.tagalert_users
antispam_settings = mongodb.antispam_settings
handler_logs = mongodb.handler_logs

# Music bot collections
authdb = mongodb.adminauth
authuserdb = mongodb.authuser
autoenddb = mongodb.autoend
assdb = mongodb.assistants
blacklist_chatdb = mongodb.blacklistChat
blockeddb = mongodb.blockedusers
chatsdb = mongodb.chats
channeldb = mongodb.cplaymode
countdb = mongodb.upcount
gbansdb = mongodb.gban
langdb = mongodb.language
onoffdb = mongodb.onoffper
playmodedb = mongodb.playmode
playtypedb = mongodb.playtypedb
skipdb = mongodb.skipmode
sudoersdb = mongodb.sudoers
usersdb = mongodb.tgusersdb
privatedb = mongodb.privatechats
suggdb = mongodb.suggestion
cleandb = mongodb.cleanmode
queriesdb = mongodb.queries
userdb = mongodb.userstats
videodb = mongodb.vipvideocalls
chatsdbc = mongodb.chatsc
usersdbc = mongodb.tgusersdbc

# ═══════════════════════════════════════════════════════
# Runtime Caches
# ═══════════════════════════════════════════════════════
active = []
activevideo = []
assistantdict = {}
autoend = {}
count = {}
channelconnect = {}
langm = {}
loop = {}
maintenance = []
nonadmin = {}
pause = {}
playmode = {}
playtype = {}
skipmode = {}
privatechats = {}
cleanmode = []
suggestion = {}
mute = {}
audio = {}
video = {}

# ═══════════════════════════════════════════════════════
# Database Initialization
# ═══════════════════════════════════════════════════════
async def init_db():
    """Initialize database indexes"""
    try:
        await welcome_db.create_index("chat_id", unique=True)
        await nsfw_filters.create_index("chat_id", unique=True)
        await nsfw_custom_words.create_index("chat_id", unique=True)
        await recurring_msgs.create_index("chat_id", unique=True)
        await night_mode.create_index("chat_id", unique=True)
        await tagalert_users.create_index("user_id", unique=True)
        await antispam_settings.create_index("chat_id", unique=True)
        await handler_logs.create_index([("chat_id", 1), ("timestamp", -1)])
        print("✅ DATABASE INITIALIZED")
    except Exception as e:
        print(f"❌ DB INIT ERROR: {e}")

# ═══════════════════════════════════════════════════════
# Queries
# ═══════════════════════════════════════════════════════
async def get_queries() -> int:
    chat_id = 98324
    mode = await queriesdb.find_one({"chat_id": chat_id})
    return mode["mode"] if mode else 0

async def set_queries(mode: int):
    chat_id = 98324
    queries = await queriesdb.find_one({"chat_id": chat_id})
    if queries:
        mode = queries["mode"] + mode
    await queriesdb.update_one({"chat_id": chat_id}, {"$set": {"mode": mode}}, upsert=True)

# ═══════════════════════════════════════════════════════
# Assistant Management
# ═══════════════════════════════════════════════════════
async def get_client(assistant: int):
    return {
        1: userbot.one,
        2: userbot.two,
        3: userbot.three,
        4: userbot.four,
        5: userbot.five,
    }.get(int(assistant))

async def get_assistant_number(chat_id: int) -> str:
    return assistantdict.get(chat_id)

async def set_assistant_new(chat_id, number):
    number = int(number)
    await assdb.update_one(
        {"chat_id": chat_id},
        {"$set": {"assistant": number}},
        upsert=True,
    )

async def set_assistant(chat_id):
    from Tune.core.userbot import assistants
    ran_assistant = random.choice(assistants)
    assistantdict[chat_id] = ran_assistant
    await assdb.update_one(
        {"chat_id": chat_id},
        {"$set": {"assistant": ran_assistant}},
        upsert=True,
    )
    userbot_client = await get_client(ran_assistant)
    return userbot_client

async def get_assistant(chat_id: int):
    from Tune.core.userbot import assistants
    assistant = assistantdict.get(chat_id)
    if not assistant:
        dbassistant = await assdb.find_one({"chat_id": chat_id})
        if not dbassistant:
            return await set_assistant(chat_id)
        got_assis = dbassistant["assistant"]
        if got_assis in assistants:
            assistantdict[chat_id] = got_assis
            return await get_client(got_assis)
        return await set_assistant(chat_id)
    if assistant in assistants:
        return await get_client(assistant)
    return await set_assistant(chat_id)

async def set_calls_assistant(chat_id):
    from Tune.core.userbot import assistants
    ran_assistant = random.choice(assistants)
    assistantdict[chat_id] = ran_assistant
    await assdb.update_one(
        {"chat_id": chat_id},
        {"$set": {"assistant": ran_assistant}},
        upsert=True,
    )
    return ran_assistant

async def group_assistant(self, chat_id: int) -> int:
    from Tune.core.userbot import assistants
    assistant = assistantdict.get(chat_id)
    if not assistant:
        dbassistant = await assdb.find_one({"chat_id": chat_id})
        assis = await set_calls_assistant(chat_id) if not dbassistant else dbassistant["assistant"]
        if dbassistant and assis in assistants:
            assistantdict[chat_id] = assis
        else:
            assis = await set_calls_assistant(chat_id)
    else:
        assis = assistant if assistant in assistants else await set_calls_assistant(chat_id)
    
    return {1: self.one, 2: self.two, 3: self.three, 4: self.four, 5: self.five}[int(assis)]

# ═══════════════════════════════════════════════════════
# Skip Mode
# ═══════════════════════════════════════════════════════
async def is_skipmode(chat_id: int) -> bool:
    mode = skipmode.get(chat_id)
    if mode is None:
        user = await skipdb.find_one({"chat_id": chat_id})
        skipmode[chat_id] = not bool(user)
        return skipmode[chat_id]
    return mode

async def skip_on(chat_id: int):
    skipmode[chat_id] = True
    if await skipdb.find_one({"chat_id": chat_id}):
        await skipdb.delete_one({"chat_id": chat_id})

async def skip_off(chat_id: int):
    skipmode[chat_id] = False
    if not await skipdb.find_one({"chat_id": chat_id}):
        await skipdb.insert_one({"chat_id": chat_id})

# ═══════════════════════════════════════════════════════
# Upvote & Voting
# ═══════════════════════════════════════════════════════
async def get_upvote_count(chat_id: int) -> int:
    mode = count.get(chat_id)
    if not mode:
        data = await countdb.find_one({"chat_id": chat_id})
        if not data:
            return 5
        count[chat_id] = data["mode"]
        return data["mode"]
    return mode

async def set_upvotes(chat_id: int, mode: int):
    count[chat_id] = mode
    await countdb.update_one({"chat_id": chat_id}, {"$set": {"mode": mode}}, upsert=True)

# ═══════════════════════════════════════════════════════
# Autoend
# ═══════════════════════════════════════════════════════
async def is_autoend() -> bool:
    return bool(await autoenddb.find_one({"chat_id": 1234}))

async def autoend_on():
    await autoenddb.insert_one({"chat_id": 1234})

async def autoend_off():
    await autoenddb.delete_one({"chat_id": 1234})

# ═══════════════════════════════════════════════════════
# Loop
# ═══════════════════════════════════════════════════════
async def get_loop(chat_id: int) -> int:
    return loop.get(chat_id, 0)

async def set_loop(chat_id: int, mode: int):
    loop[chat_id] = mode

# ═══════════════════════════════════════════════════════
# Channel Connect Mode
# ═══════════════════════════════════════════════════════
async def get_cmode(chat_id: int):
    mode = channelconnect.get(chat_id)
    if mode is None:
        data = await channeldb.find_one({"chat_id": chat_id})
        if not data:
            return None
        channelconnect[chat_id] = data["mode"]
        return data["mode"]
    return mode

async def set_cmode(chat_id: int, mode: int):
    channelconnect[chat_id] = mode
    await channeldb.update_one({"chat_id": chat_id}, {"$set": {"mode": mode}}, upsert=True)

# ═══════════════════════════════════════════════════════
# Play Type & Mode
# ═══════════════════════════════════════════════════════
async def get_playtype(chat_id: int) -> str:
    mode = playtype.get(chat_id)
    if not mode:
        data = await playtypedb.find_one({"chat_id": chat_id})
        playtype[chat_id] = data["mode"] if data else "Everyone"
        return playtype[chat_id]
    return mode

async def set_playtype(chat_id: int, mode: str):
    playtype[chat_id] = mode
    await playtypedb.update_one({"chat_id": chat_id}, {"$set": {"mode": mode}}, upsert=True)

async def get_playmode(chat_id: int) -> str:
    mode = playmode.get(chat_id)
    if not mode:
        data = await playmodedb.find_one({"chat_id": chat_id})
        playmode[chat_id] = data["mode"] if data else "Direct"
        return playmode[chat_id]
    return mode

async def set_playmode(chat_id: int, mode: str):
    playmode[chat_id] = mode
    await playmodedb.update_one({"chat_id": chat_id}, {"$set": {"mode": mode}}, upsert=True)

# ═══════════════════════════════════════════════════════
# Language
# ═══════════════════════════════════════════════════════
async def get_lang(chat_id: int) -> str:
    mode = langm.get(chat_id)
    if not mode:
        lang = await langdb.find_one({"chat_id": chat_id})
        langm[chat_id] = lang["lang"] if lang else "en"
        return langm[chat_id]
    return mode

async def set_lang(chat_id: int, lang: str):
    langm[chat_id] = lang
    await langdb.update_one({"chat_id": chat_id}, {"$set": {"lang": lang}}, upsert=True)

# ═══════════════════════════════════════════════════════
# Music Pause
# ═══════════════════════════════════════════════════════
async def is_music_playing(chat_id: int) -> bool:
    return pause.get(chat_id, False)

async def music_on(chat_id: int):
    pause[chat_id] = True

async def music_off(chat_id: int):
    pause[chat_id] = False

# ═══════════════════════════════════════════════════════
# Mute
# ═══════════════════════════════════════════════════════
async def is_muted(chat_id: int) -> bool:
    return mute.get(chat_id, False)

async def mute_on(chat_id: int):
    mute[chat_id] = True

async def mute_off(chat_id: int):
    mute[chat_id] = False

# ═══════════════════════════════════════════════════════
# Active Chats
# ═══════════════════════════════════════════════════════
async def get_active_chats() -> list:
    return active

async def is_active_chat(chat_id: int) -> bool:
    return chat_id in active

async def add_active_chat(chat_id: int):
    if chat_id not in active:
        active.append(chat_id)

async def remove_active_chat(chat_id: int):
    if chat_id in active:
        active.remove(chat_id)

# ═══════════════════════════════════════════════════════
# Active Video Chats
# ═══════════════════════════════════════════════════════
async def get_active_video_chats() -> list:
    return activevideo

async def is_active_video_chat(chat_id: int) -> bool:
    return chat_id in activevideo

async def add_active_video_chat(chat_id: int):
    if chat_id not in activevideo:
        activevideo.append(chat_id)

async def remove_active_video_chat(chat_id: int):
    if chat_id in activevideo:
        activevideo.remove(chat_id)

# ═══════════════════════════════════════════════════════
# Non-Admin Chat
# ═══════════════════════════════════════════════════════
async def check_nonadmin_chat(chat_id: int) -> bool:
    return bool(await authdb.find_one({"chat_id": chat_id}))

async def is_nonadmin_chat(chat_id: int) -> bool:
    mode = nonadmin.get(chat_id)
    if mode is None:
        user = await authdb.find_one({"chat_id": chat_id})
        nonadmin[chat_id] = bool(user)
        return nonadmin[chat_id]
    return mode

async def add_nonadmin_chat(chat_id: int):
    nonadmin[chat_id] = True
    if not await check_nonadmin_chat(chat_id):
        await authdb.insert_one({"chat_id": chat_id})

async def remove_nonadmin_chat(chat_id: int):
    nonadmin[chat_id] = False
    if await check_nonadmin_chat(chat_id):
        await authdb.delete_one({"chat_id": chat_id})

# ═══════════════════════════════════════════════════════
# On/Off & Maintenance
# ═══════════════════════════════════════════════════════
async def is_on_off(on_off: int) -> bool:
    return bool(await onoffdb.find_one({"on_off": on_off}))

async def add_on(on_off: int):
    if not await is_on_off(on_off):
        await onoffdb.insert_one({"on_off": on_off})

async def add_off(on_off: int):
    if await is_on_off(on_off):
        await onoffdb.delete_one({"on_off": on_off})

async def is_maintenance():
    if not maintenance:
        get = await onoffdb.find_one({"on_off": 1})
        maintenance.clear()
        maintenance.append(2 if not get else 1)
        return not bool(get)
    return 1 not in maintenance

async def maintenance_off():
    maintenance.clear()
    maintenance.append(2)
    if await is_on_off(1):
        await onoffdb.delete_one({"on_off": 1})

async def maintenance_on():
    maintenance.clear()
    maintenance.append(1)
    if not await is_on_off(1):
        await onoffdb.insert_one({"on_off": 1})

# ═══════════════════════════════════════════════════════
# Served Users
# ═══════════════════════════════════════════════════════
async def is_served_user(user_id: int) -> bool:
    return bool(await usersdb.find_one({"user_id": user_id}))

async def get_served_users() -> list:
    users_list = []
    async for user in usersdb.find({"user_id": {"$gt": 0}}):
        users_list.append(user)
    return users_list

async def add_served_user(user_id: int):
    if not await is_served_user(user_id):
        await usersdb.insert_one({"user_id": user_id})

# ═══════════════════════════════════════════════════════
# Served Chats
# ═══════════════════════════════════════════════════════
async def get_served_chats() -> list:
    chats_list = []
    async for chat in chatsdb.find({"chat_id": {"$lt": 0}}):
        chats_list.append(chat)
    return chats_list

async def is_served_chat(chat_id: int) -> bool:
    return bool(await chatsdb.find_one({"chat_id": chat_id}))

async def add_served_chat(chat_id: int):
    if not await is_served_chat(chat_id):
        await chatsdb.insert_one({"chat_id": chat_id})

async def delete_served_chat(chat_id: int):
    await chatsdb.delete_one({"chat_id": chat_id})

# ═══════════════════════════════════════════════════════
# Blacklist
# ═══════════════════════════════════════════════════════
async def blacklisted_chats() -> list:
    chats_list = []
    async for chat in blacklist_chatdb.find({"chat_id": {"$lt": 0}}):
        chats_list.append(chat["chat_id"])
    return chats_list

async def blacklist_chat(chat_id: int) -> bool:
    if not await blacklist_chatdb.find_one({"chat_id": chat_id}):
        await blacklist_chatdb.insert_one({"chat_id": chat_id})
        return True
    return False

async def whitelist_chat(chat_id: int) -> bool:
    if await blacklist_chatdb.find_one({"chat_id": chat_id}):
        await blacklist_chatdb.delete_one({"chat_id": chat_id})
        return True
    return False

# ═══════════════════════════════════════════════════════
# Auth Users
# ═══════════════════════════════════════════════════════
async def _get_authusers(chat_id: int) -> Dict[str, int]:
    _notes = await authuserdb.find_one({"chat_id": chat_id})
    return _notes.get("notes", {}) if _notes else {}

async def get_authuser_names(chat_id: int) -> List[str]:
    _notes = await _get_authusers(chat_id)
    return list(_notes.keys())

async def get_authuser(chat_id: int, name: str) -> Union[bool, dict]:
    _notes = await _get_authusers(chat_id)
    return _notes.get(name, False)

async def save_authuser(chat_id: int, name: str, note: dict):
    _notes = await _get_authusers(chat_id)
    _notes[name] = note
    await authuserdb.update_one({"chat_id": chat_id}, {"$set": {"notes": _notes}}, upsert=True)

async def delete_authuser(chat_id: int, name: str) -> bool:
    notesd = await _get_authusers(chat_id)
    if name in notesd:
        del notesd[name]
        await authuserdb.update_one({"chat_id": chat_id}, {"$set": {"notes": notesd}}, upsert=True)
        return True
    return False

# ═══════════════════════════════════════════════════════
# GBan
# ═══════════════════════════════════════════════════════
async def get_gbanned() -> list:
    results = []
    async for user in gbansdb.find({"user_id": {"$gt": 0}}):
        results.append(user["user_id"])
    return results

async def is_gbanned_user(user_id: int) -> bool:
    return bool(await gbansdb.find_one({"user_id": user_id}))

async def add_gban_user(user_id: int):
    if not await is_gbanned_user(user_id):
        await gbansdb.insert_one({"user_id": user_id})

async def remove_gban_user(user_id: int):
    if await is_gbanned_user(user_id):
        await gbansdb.delete_one({"user_id": user_id})

# ═══════════════════════════════════════════════════════
# Sudoers
# ═══════════════════════════════════════════════════════
async def get_sudoers() -> list:
    sudoers = await sudoersdb.find_one({"sudo": "sudo"})
    return sudoers.get("sudoers", []) if sudoers else []

async def add_sudo(user_id: int) -> bool:
    sudoers = await get_sudoers()
    sudoers.append(user_id)
    await sudoersdb.update_one({"sudo": "sudo"}, {"$set": {"sudoers": sudoers}}, upsert=True)
    return True

async def remove_sudo(user_id: int) -> bool:
    sudoers = await get_sudoers()
    sudoers.remove(user_id)
    await sudoersdb.update_one({"sudo": "sudo"}, {"$set": {"sudoers": sudoers}}, upsert=True)
    return True

# ═══════════════════════════════════════════════════════
# Banned Users
# ═══════════════════════════════════════════════════════
async def get_banned_users() -> list:
    results = []
    async for user in blockeddb.find({"user_id": {"$gt": 0}}):
        results.append(user["user_id"])
    return results

async def get_banned_count() -> int:
    users = await blockeddb.find({"user_id": {"$gt": 0}}).to_list(length=100000)
    return len(users)

async def is_banned_user(user_id: int) -> bool:
    return bool(await blockeddb.find_one({"user_id": user_id}))

async def add_banned_user(user_id: int):
    if not await is_banned_user(user_id):
        await blockeddb.insert_one({"user_id": user_id})

async def remove_banned_user(user_id: int):
    if await is_banned_user(user_id):
        await blockeddb.delete_one({"user_id": user_id})

# ═══════════════════════════════════════════════════════
# Private Chats
# ═══════════════════════════════════════════════════════
async def get_private_served_chats() -> list:
    chats_list = []
    async for chat in privatedb.find({"chat_id": {"$lt": 0}}):
        chats_list.append(chat)
    return chats_list

async def is_served_private_chat(chat_id: int) -> bool:
    return bool(await privatedb.find_one({"chat_id": chat_id}))

async def add_private_chat(chat_id: int):
    if not await is_served_private_chat(chat_id):
        await privatedb.insert_one({"chat_id": chat_id})

async def remove_private_chat(chat_id: int):
    if await is_served_private_chat(chat_id):
        await privatedb.delete_one({"chat_id": chat_id})

# ═══════════════════════════════════════════════════════
# Suggestion
# ═══════════════════════════════════════════════════════
async def is_suggestion(chat_id: int) -> bool:
    mode = suggestion.get(chat_id)
    if mode is None:
        user = await suggdb.find_one({"chat_id": chat_id})
        suggestion[chat_id] = not bool(user)
        return suggestion[chat_id]
    return mode

async def suggestion_on(chat_id: int):
    suggestion[chat_id] = True
    if await suggdb.find_one({"chat_id": chat_id}):
        await suggdb.delete_one({"chat_id": chat_id})

async def suggestion_off(chat_id: int):
    suggestion[chat_id] = False
    if not await suggdb.find_one({"chat_id": chat_id}):
        await suggdb.insert_one({"chat_id": chat_id})

# ═══════════════════════════════════════════════════════
# Clean Mode
# ═══════════════════════════════════════════════════════
async def is_cleanmode_on(chat_id: int) -> bool:
    return chat_id not in cleanmode

async def cleanmode_off(chat_id: int):
    if chat_id not in cleanmode:
        cleanmode.append(chat_id)

async def cleanmode_on(chat_id: int):
    try:
        cleanmode.remove(chat_id)
    except:
        pass

# ═══════════════════════════════════════════════════════
# Audio/Video Bitrate
# ═══════════════════════════════════════════════════════
async def save_audio_bitrate(chat_id: int, bitrate: str):
    audio[chat_id] = bitrate

async def save_video_bitrate(chat_id: int, bitrate: str):
    video[chat_id] = bitrate

async def get_aud_bit_name(chat_id: int) -> str:
    return audio.get(chat_id, "HIGH")

async def get_vid_bit_name(chat_id: int) -> str:
    return video.get(chat_id, "HD_720p")

# ═══════════════════════════════════════════════════════
# Clone Stats
# ═══════════════════════════════════════════════════════
async def is_served_user_clone(user_id: int) -> bool:
    return bool(await usersdbc.find_one({"user_id": user_id}))

async def get_served_users_clone() -> list:
    users_list = []
    async for user in usersdbc.find({"user_id": {"$gt": 0}}):
        users_list.append(user)
    return users_list

async def add_served_user_clone(user_id: int):
    if not await is_served_user(user_id):
        await usersdbc.insert_one({"user_id": user_id})

async def get_served_chats_clone() -> list:
    chats_list = []
    async for chat in chatsdbc.find({"chat_id": {"$lt": 0}}):
        chats_list.append(chat)
    return chats_list

async def is_served_chat_clone(chat_id: int) -> bool:
    return bool(await chatsdbc.find_one({"chat_id": chat_id}))

async def add_served_chat_clone(chat_id: int):
    if not await is_served_chat(chat_id):
        await chatsdbc.insert_one({"chat_id": chat_id})

async def delete_served_chat_clone(chat_id: int):
    await chatsdbc.delete_one({"chat_id": chat_id})

# ═══════════════════════════════════════════════════════
# Logging
# ═══════════════════════════════════════════════════════
async def log_action(chat_id, action, user_id=None, user_name=None, details=""):
    await handler_logs.insert_one({
        "chat_id": chat_id,
        "timestamp": datetime.utcnow(),
        "action": action,
        "user_id": user_id,
        "user_name": user_name,
        "details": details,
    })

async def is_chatbot_enabled(chat_id: int) -> bool:
    return True

# ═══════════════════════════════════════════════════════
# Exports
# ═══════════════════════════════════════════════════════
__all__ = [
    "init_db", "get_queries", "set_queries",
    "get_client", "get_assistant", "set_assistant", "group_assistant",
    "is_skipmode", "skip_on", "skip_off",
    "get_upvote_count", "set_upvotes",
    "is_autoend", "autoend_on", "autoend_off",
    "get_loop", "set_loop",
    "get_cmode", "set_cmode",
    "get_playtype", "set_playtype",
    "get_playmode", "set_playmode",
    "get_lang", "set_lang",
    "is_music_playing", "music_on", "music_off",
    "is_muted", "mute_on", "mute_off",
    "get_active_chats", "is_active_chat", "add_active_chat", "remove_active_chat",
    "get_active_video_chats", "is_active_video_chat", "add_active_video_chat", "remove_active_video_chat",
    "is_nonadmin_chat", "add_nonadmin_chat", "remove_nonadmin_chat",
    "is_maintenance", "maintenance_on", "maintenance_off",
    "is_served_user", "get_served_users", "add_served_user",
    "is_served_chat", "get_served_chats", "add_served_chat", "delete_served_chat",
    "blacklisted_chats", "blacklist_chat", "whitelist_chat",
    "get_authuser_names", "get_authuser", "save_authuser", "delete_authuser",
    "get_gbanned", "is_gbanned_user", "add_gban_user", "remove_gban_user",
    "get_sudoers", "add_sudo", "remove_sudo",
    "get_banned_users", "get_banned_count", "is_banned_user", "add_banned_user", "remove_banned_user",
    "is_served_private_chat", "add_private_chat", "remove_private_chat",
    "is_suggestion", "suggestion_on", "suggestion_off",
    "is_cleanmode_on", "cleanmode_on", "cleanmode_off",
    "save_audio_bitrate", "save_video_bitrate", "get_aud_bit_name", "get_vid_bit_name",
    "log_action", "is_chatbot_enabled",
]
