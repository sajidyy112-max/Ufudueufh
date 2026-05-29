#!/usr/bin/env python3
"""
Telegram Group Inviter – All Contacts to All Groups Where You Are Admin
No proxy – designed for clean cloud environments (Replit, Railway, etc.)
"""

import asyncio
import logging
import sys

# ------------------- Dependencies -------------------
try:
    from telethon import TelegramClient, errors
    from telethon.tl.functions.messages import AddChatUserRequest
    from telethon.tl.functions.channels import InviteToChannelRequest
    from telethon.errors import FloodWaitError, UserPrivacyRestrictedError, PeerFloodError
except ImportError:
    print("❌ Telethon not installed. Run: pip install -r requirements.txt")
    sys.exit(1)

# ------------------- Your API Credentials -------------------
API_ID = 32284390
API_HASH = 'd3a69f44cecf1a8ec03de9c05f983cd2'
SESSION_NAME = 'inviter_session'   # session file will be created here

# ------------------- Delay Settings (seconds) -------------------
DELAY_BETWEEN_INVITES = 10   # between adding each contact to a group
DELAY_BETWEEN_GROUPS = 30    # between processing different groups

# ------------------- Logging -------------------
logging.basicConfig(
    format='[%(asctime)s] %(levelname)s: %(message)s',
    level=logging.INFO,
    datefmt='%Y-%m-%d %H:%M:%S'
)
logger = logging.getLogger(__name__)
successful_invites = []   # for summary

# ------------------- Core Functions -------------------
async def get_all_contacts(client):
    logger.info('📞 Fetching your contacts...')
    contacts = await client.get_contacts()
    logger.info(f'✅ Found {len(contacts)} contacts.')
    return contacts

async def get_all_groups(client):
    logger.info('👥 Fetching your groups (only those you can invite to)...')
    groups = []
    async for dialog in client.iter_dialogs():
        entity = dialog.entity
        # Check if it's a group or supergroup (exclude broadcast channels)
        if hasattr(entity, 'megagroup') or hasattr(entity, 'chat') or hasattr(entity, 'channel'):
            if hasattr(entity, 'broadcast') and entity.broadcast:
                continue
            groups.append({
                'id': entity.id,
                'title': entity.title,
                'entity': entity,
                'access_hash': getattr(entity, 'access_hash', None)
            })
    logger.info(f'✅ Found {len(groups)} groups.')
    return groups

async def add_user_to_chat(client, user, group_entity):
    """Add a single user to a group (handles both basic groups and supergroups)."""
    try:
        if hasattr(group_entity, 'megagroup') and group_entity.megagroup:
            # Supergroup or channel
            if not hasattr(group_entity, 'access_hash'):
                logger.warning(f'❌ Cannot add {user.first_name} to {group_entity.title}: missing access_hash')
                return False
            await client(InviteToChannelRequest(channel=group_entity, users=[user]))
        else:
            # Basic group chat
            await client(AddChatUserRequest(chat_id=group_entity.id, user_id=user, fwd_limit=50))
        logger.info(f'✅ Added {user.first_name} to "{group_entity.title}"')
        return True
    except FloodWaitError as e:
        logger.warning(f'⏰ Flood wait {e.seconds}s. Sleeping...')
        await asyncio.sleep(e.seconds + 5)
        return await add_user_to_chat(client, user, group_entity)
    except UserPrivacyRestrictedError:
        logger.warning(f'🔒 Privacy restricted: cannot add {user.first_name}')
        return False
    except PeerFloodError:
        logger.error(f'🚫 Peer flood. Skipping {user.first_name}.')
        await asyncio.sleep(60)
        return False
    except errors.rpcerrorlist.UserAlreadyParticipantError:
        logger.info(f'👤 {user.first_name} is already in the group')
        return True
    except Exception as e:
        logger.error(f'⚠️ Unexpected error adding {user.first_name}: {e}')
        return False

async def main():
    print("\n" + "="*60)
    print("🔐 TELEGRAM CONTACT GROUP INVITER (Cloud Ready)")
    print("="*60)

    # Create client (no proxy, clean cloud connection)
    client = TelegramClient(
        SESSION_NAME,
        API_ID,
        API_HASH,
        device_model='Replit Cloud',      # custom device model – helps avoid bans
        system_version='Linux 5.15',
        app_version='1.0.0'
    )

    # ------------------- Login -------------------
    try:
        print("\n📲 Connecting to Telegram...")
        await client.start()
    except FloodWaitError as e:
        wait_seconds = e.seconds
        wait_hours = wait_seconds / 3600
        print(f"\n💥 LOGIN FLOOD: Must wait {wait_seconds}s ({wait_hours:.1f}h).")
        print("Run again later.")
        return
    except Exception as e:
        print(f"\n💥 Login error: {e}")
        return

    me = await client.get_me()
    print(f"\n✅ Logged in as {me.first_name} (ID: {me.id})")

    # ------------------- Fetch Data -------------------
    contacts = await get_all_contacts(client)
    if not contacts:
        logger.warning('No contacts found. Exiting.')
        return

    groups = await get_all_groups(client)
    if not groups:
        logger.warning('No groups found. Exiting.')
        return

    # ------------------- Process Groups -------------------
    for group in groups:
        group_entity = group['entity']
        group_title = group['title']
        logger.info(f'📌 Processing group: "{group_title}"')

        # Check admin rights
        try:
            permissions = await client.get_permissions(group_entity, 'me')
            if not permissions.is_admin:
                logger.warning(f'👑 Not admin of "{group_title}". Skipping.')
                continue
        except Exception as e:
            logger.warning(f'Admin check failed for "{group_title}": {e}. Skipping.')
            continue

        # Invite all contacts one by one
        for contact_idx, user in enumerate(contacts):
            logger.debug(f'Adding {user.first_name} ({contact_idx+1}/{len(contacts)}) to "{group_title}"')
            success = await add_user_to_chat(client, user, group_entity)
            if success:
                successful_invites.append({
                    'group': group_title,
                    'user': f'{user.first_name} ({user.id})'
                })
            await asyncio.sleep(DELAY_BETWEEN_INVITES)

        logger.info(f'Finished "{group_title}". Waiting {DELAY_BETWEEN_GROUPS}s before next group...')
        await asyncio.sleep(DELAY_BETWEEN_GROUPS)

    # ------------------- Summary -------------------
    print("\n" + "="*60)
    print("📊 FINAL SUMMARY")
    print("="*60)
    print(f"✅ Total contacts: {len(contacts)}")
    print(f"✅ Groups processed: {len(groups)}")
    print(f"✅ Successful invites: {len(successful_invites)}")
    if successful_invites:
        print("\n📋 Details:")
        for invite in successful_invites:
            print(f"   - Added {invite['user']} to {invite['group']}")

    await client.disconnect()
    print("\n👋 Script finished. Goodbye!")

if __name__ == '__main__':
    try:
        asyncio.run(main())
    except KeyboardInterrupt:
        print("\n🛑 Stopped by user.")
    except Exception as e:
        print(f"\n💥 Unhandled error: {e}")
