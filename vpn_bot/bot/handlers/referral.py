from aiogram import Router, F
from aiogram.types import Message
from sqlalchemy.ext.asyncio import AsyncSession

from db.crud import get_referral_stats
from bot import texts
from config import config

router = Router()

@router.message(F.text == texts.REFERRAL_PROGRAM)
async def referral_cmd(message: Message, session: AsyncSession, db_user):
    stats = await get_referral_stats(session, db_user.telegram_id)
    bot_info = await message.bot.get_me()
    ref_link = f"https://t.me/{bot_info.username}?start=ref_{db_user.telegram_id}"

    await message.answer(
        texts.REFERRAL_TEXT.format(
            bonus_percent=config.REFERRAL_BONUS_PERCENT,
            ref_link=ref_link,
            count=stats['count'],
            earned=stats['total_earned'],
            balance=db_user.balance
        ),
        parse_mode="HTML"
    )
