from aiogram import Router, F
from aiogram.filters import CommandStart, CommandObject
from aiogram.types import Message
from sqlalchemy.ext.asyncio import AsyncSession

from db.crud import get_user, create_user
from bot import texts
from bot.keyboards.reply import main_menu

router = Router()

@router.message(CommandStart())
async def start_cmd(message: Message, command: CommandObject, session: AsyncSession, db_user):
    args = command.args
    referrer_id = None

    if args and args.startswith("ref_"):
        try:
            ref_id_str = args.split("_")[1]
            if ref_id_str.isdigit():
                parsed_ref_id = int(ref_id_str)
                if parsed_ref_id != message.from_user.id:
                    referrer = await get_user(session, parsed_ref_id)
                    if referrer:
                        referrer_id = parsed_ref_id
        except Exception:
            pass

    if not db_user.referrer_id and referrer_id:
        db_user.referrer_id = referrer_id
        await session.commit()

    await message.answer(texts.WELCOME, reply_markup=main_menu())
