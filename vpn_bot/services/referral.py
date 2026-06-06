from sqlalchemy.ext.asyncio import AsyncSession
from db.crud import get_user, update_user_balance, create_referral_reward
from config import config

from sqlalchemy import select
from db.models import Payment

async def process_referral_purchase(session: AsyncSession, user_id: int, purchase_amount: float):
    user = await get_user(session, user_id)
    if not user or not user.referrer_id:
        return

    # Check if this is the first purchase
    result = await session.execute(select(Payment).where(Payment.user_id == user_id, Payment.status == "paid"))
    paid_payments = result.scalars().all()

    # We allow the current payment to be in the list, so if len > 1, it's not the first purchase
    if len(paid_payments) > 1:
        return

    referrer = await get_user(session, user.referrer_id)
    if not referrer:
        return

    bonus_amount = (purchase_amount * config.REFERRAL_BONUS_PERCENT) / 100

    await update_user_balance(session, referrer.telegram_id, bonus_amount)
    await create_referral_reward(session, referrer.telegram_id, user_id, bonus_amount)
