from aiogram import Router, F
from aiogram.types import Message
from sqlalchemy.ext.asyncio import AsyncSession

from db.crud import get_active_subscription
from bot import texts

router = Router()

@router.message(F.text == texts.MY_SUBSCRIPTION)
@router.message(F.text == "/cabinet")
async def show_cabinet(message: Message, session: AsyncSession, db_user):
    sub = await get_active_subscription(session, db_user.telegram_id)
    if sub:
        # In a real app we might regenerate the link or fetch it from DB if we saved it
        link = f"vless://{sub.xray_client_id}@server:port?type=tcp&security=none"
        expires = sub.expires_at.strftime("%Y-%m-%d %H:%M:%S")
        await message.answer(
            texts.CABINET_INFO_ACTIVE.format(plan=sub.plan, expires_at=expires, link=link),
            parse_mode="HTML"
        )
    else:
        await message.answer(texts.CABINET_INFO_INACTIVE, parse_mode="HTML")
