from datetime import datetime, timedelta
from aiogram import Router, F
from aiogram.types import Message, CallbackQuery
from sqlalchemy.ext.asyncio import AsyncSession

from db.crud import update_user_balance, create_payment, get_payment_by_provider_id, update_payment_status, create_subscription, get_active_subscription
from services.payment import create_payment_url, check_payment_status
from services.xray import create_client
from services.referral import process_referral_purchase
from bot.keyboards.inline import plans_keyboard, payment_keyboard
from bot import texts
from config import config

router = Router()

@router.message(F.text == texts.BUY_VPN)
async def buy_vpn_cmd(message: Message, db_user):
    await message.answer(
        texts.BUY_PLAN_TEXT.format(balance=db_user.balance),
        reply_markup=plans_keyboard()
    )

@router.callback_query(F.data.startswith("buy_"))
async def process_buy_plan(callback: CallbackQuery, session: AsyncSession, db_user):
    plan_id = callback.data.split("_")[1]
    if plan_id not in config.plans_dict:
        await callback.answer("Invalid plan")
        return

    plan_data = config.plans_dict[plan_id]
    price = plan_data['price']

    amount_to_pay = max(0.0, price - db_user.balance)

    if amount_to_pay == 0:
        await update_user_balance(session, db_user.telegram_id, -price)
        await activate_subscription(session, callback.message, db_user, plan_id, price)
        await callback.answer("Subscription activated using balance!", show_alert=True)
        return

    payment_info = await create_payment_url(amount_to_pay, f"VPN Subscription: {plan_id}", {"user_id": db_user.telegram_id, "plan_id": plan_id})
    await create_payment(session, db_user.telegram_id, amount_to_pay, payment_info["payment_id"], plan_id)

    await callback.message.edit_text(
        texts.PAYMENT_PENDING,
        reply_markup=payment_keyboard(payment_info["url"], payment_info["payment_id"])
    )
    await callback.answer()

@router.callback_query(F.data.startswith("check_pay_"))
async def check_payment_cb(callback: CallbackQuery, session: AsyncSession, db_user):
    payment_id = callback.data.split("check_pay_")[1]
    payment = await get_payment_by_provider_id(session, payment_id)

    if not payment:
        await callback.answer("Payment not found.")
        return

    if payment.status == "paid":
        await callback.answer("Already paid.")
        return

    status = await check_payment_status(payment_id)
    if status == "succeeded":
        await complete_payment_and_activate(session, callback.message, db_user, payment)
    else:
        await callback.answer(texts.PAYMENT_FAILED, show_alert=True)

async def complete_payment_and_activate(session: AsyncSession, message_or_bot_call, db_user, payment):
    if payment.status == "paid":
        return

    await update_payment_status(session, payment.id, "paid")

    plan_price = config.plans_dict[payment.plan_id]['price']
    balance_used = plan_price - payment.amount
    if balance_used > 0:
        await update_user_balance(session, db_user.telegram_id, -balance_used)

    await process_referral_purchase(session, db_user.telegram_id, payment.amount)

    # Check existing
    plan_data = config.plans_dict[payment.plan_id]
    days = plan_data['days']
    existing = await get_active_subscription(session, db_user.telegram_id)

    if existing:
        expires_at = existing.expires_at + timedelta(days=days)
        existing.expires_at = expires_at
        existing.plan = payment.plan_id
        await session.commit()
        text = f"Subscription extended until {expires_at.strftime('%Y-%m-%d')}"
    else:
        expires_at = datetime.utcnow() + timedelta(days=days)
        email = f"user_{db_user.telegram_id}"
        client_info = await create_client(email, config.XRAY_INBOUND_ID)

        if not client_info:
            text = "❌ Payment successful, but we failed to create your VPN client. Please contact support."
        else:
            await create_subscription(session, db_user.telegram_id, payment.plan_id, expires_at, client_info["client_id"])
            text = (
                f"✅ Subscription created! Expires at: {expires_at.strftime('%Y-%m-%d')}\n\n"
                f"Your Link:\n<code>{client_info['link']}</code>"
            )

    if hasattr(message_or_bot_call, "edit_text"):
        await message_or_bot_call.edit_text(text, parse_mode="HTML")
    elif hasattr(message_or_bot_call, "answer"):
        await message_or_bot_call.answer(text, parse_mode="HTML")

async def activate_subscription(session: AsyncSession, message: Message, db_user, plan_id: str, paid_amount: float):
    # This is for zero-cost activation (full balance use)
    plan_data = config.plans_dict[plan_id]
    days = plan_data['days']
    existing = await get_active_subscription(session, db_user.telegram_id)

    if existing:
        expires_at = existing.expires_at + timedelta(days=days)
        existing.expires_at = expires_at
        existing.plan = plan_id
        await session.commit()
        await message.answer(f"Subscription extended until {expires_at.strftime('%Y-%m-%d')}")
    else:
        expires_at = datetime.utcnow() + timedelta(days=days)
        email = f"user_{db_user.telegram_id}"
        client_info = await create_client(email, config.XRAY_INBOUND_ID)

        if not client_info:
            await message.answer("❌ Payment successful, but we failed to create your VPN client. Please contact support.")
        else:
            await create_subscription(session, db_user.telegram_id, plan_id, expires_at, client_info["client_id"])
            await message.answer(
                f"✅ Subscription created! Expires at: {expires_at.strftime('%Y-%m-%d')}\n\n"
                f"Your Link:\n<code>{client_info['link']}</code>",
                parse_mode="HTML"
            )
