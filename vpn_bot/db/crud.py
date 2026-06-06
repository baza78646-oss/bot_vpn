from datetime import datetime
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
from typing import Optional

from db.models import User, Subscription, Payment, ReferralReward

async def create_user(session: AsyncSession, telegram_id: int, username: Optional[str] = None, referrer_id: Optional[int] = None) -> User:
    user = User(telegram_id=telegram_id, username=username, referrer_id=referrer_id)
    session.add(user)
    await session.commit()
    await session.refresh(user)
    return user

async def get_user(session: AsyncSession, telegram_id: int) -> Optional[User]:
    result = await session.execute(select(User).where(User.telegram_id == telegram_id))
    return result.scalar_one_or_none()

async def update_user_balance(session: AsyncSession, telegram_id: int, amount: float):
    user = await get_user(session, telegram_id)
    if user:
        user.balance += amount
        await session.commit()
    return user

async def create_subscription(session: AsyncSession, user_id: int, plan: str, expires_at: datetime, xray_client_id: str) -> Subscription:
    sub = Subscription(user_id=user_id, plan=plan, expires_at=expires_at, xray_client_id=xray_client_id)
    session.add(sub)
    await session.commit()
    await session.refresh(sub)
    return sub

async def get_active_subscription(session: AsyncSession, user_id: int) -> Optional[Subscription]:
    result = await session.execute(
        select(Subscription).where(
            Subscription.user_id == user_id,
            Subscription.status == "active"
        )
    )
    return result.scalar_one_or_none()

async def update_subscription_status(session: AsyncSession, sub_id: int, status: str):
    result = await session.execute(select(Subscription).where(Subscription.id == sub_id))
    sub = result.scalar_one_or_none()
    if sub:
        sub.status = status
        await session.commit()
    return sub

async def create_payment(session: AsyncSession, user_id: int, amount: float, provider_payment_id: str, plan_id: str) -> Payment:
    payment = Payment(user_id=user_id, amount=amount, provider_payment_id=provider_payment_id, plan_id=plan_id)
    session.add(payment)
    await session.commit()
    await session.refresh(payment)
    return payment

async def get_payment_by_provider_id(session: AsyncSession, provider_payment_id: str) -> Optional[Payment]:
    result = await session.execute(select(Payment).where(Payment.provider_payment_id == provider_payment_id))
    return result.scalar_one_or_none()

async def update_payment_status(session: AsyncSession, payment_id: int, status: str):
    result = await session.execute(select(Payment).where(Payment.id == payment_id))
    payment = result.scalar_one_or_none()
    if payment:
        payment.status = status
        await session.commit()
    return payment

async def create_referral_reward(session: AsyncSession, referrer_id: int, referred_id: int, amount: float) -> ReferralReward:
    reward = ReferralReward(referrer_id=referrer_id, referred_id=referred_id, amount=amount)
    session.add(reward)
    await session.commit()
    await session.refresh(reward)
    return reward

async def get_referral_stats(session: AsyncSession, referrer_id: int) -> dict:
    count_result = await session.execute(select(User).where(User.referrer_id == referrer_id))
    count = len(count_result.scalars().all())

    amount_result = await session.execute(select(ReferralReward).where(ReferralReward.referrer_id == referrer_id))
    total_earned = sum(r.amount for r in amount_result.scalars().all())

    return {"count": count, "total_earned": total_earned}

async def get_all_users_count(session: AsyncSession) -> int:
    result = await session.execute(select(User))
    return len(result.scalars().all())

async def get_active_subs_count(session: AsyncSession) -> int:
    result = await session.execute(select(Subscription).where(Subscription.status == "active"))
    return len(result.scalars().all())

async def get_revenue_stats(session: AsyncSession) -> dict:
    today = datetime.utcnow().replace(hour=0, minute=0, second=0, microsecond=0)
    month = today.replace(day=1)

    result = await session.execute(select(Payment).where(Payment.status == "paid"))
    payments = result.scalars().all()

    revenue_today = sum(p.amount for p in payments if p.created_at >= today)
    revenue_month = sum(p.amount for p in payments if p.created_at >= month)

    return {"today": revenue_today, "month": revenue_month}

async def get_expired_subscriptions(session: AsyncSession):
    now = datetime.utcnow()
    result = await session.execute(
        select(Subscription).where(
            Subscription.status == "active",
            Subscription.expires_at <= now
        )
    )
    return result.scalars().all()

async def get_expiring_subscriptions(session: AsyncSession, threshold_days: int = 3):
    now = datetime.utcnow()
    threshold_date = now + __import__('datetime').timedelta(days=threshold_days)
    # only those that expire between now and threshold_date
    result = await session.execute(
        select(Subscription).where(
            Subscription.status == "active",
            Subscription.expires_at > now,
            Subscription.expires_at <= threshold_date
        )
    )
    return result.scalars().all()
