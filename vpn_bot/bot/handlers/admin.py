from aiogram import Router, F
from aiogram.filters import Command
from aiogram.types import Message, CallbackQuery
from sqlalchemy.ext.asyncio import AsyncSession
from aiogram.fsm.context import FSMContext
from aiogram.fsm.state import State, StatesGroup

from db.crud import get_all_users_count, get_active_subs_count, get_revenue_stats
from bot import texts
from bot.keyboards.inline import admin_keyboard, cancel_keyboard
from config import config

router = Router()

class AdminStates(StatesGroup):
    broadcast = State()

@router.message(Command("admin"))
async def admin_cmd(message: Message, session: AsyncSession):
    if message.from_user.id not in config.admin_ids_list:
        return

    users = await get_all_users_count(session)
    subs = await get_active_subs_count(session)
    revenue = await get_revenue_stats(session)

    await message.answer(
        texts.ADMIN_PANEL.format(
            total_users=users,
            active_subs=subs,
            revenue_today=revenue['today'],
            revenue_month=revenue['month']
        ),
        reply_markup=admin_keyboard(),
        parse_mode="HTML"
    )

@router.callback_query(F.data == "admin_broadcast")
async def admin_broadcast_cb(callback: CallbackQuery, state: FSMContext):
    if callback.from_user.id not in config.admin_ids_list:
        return
    await state.set_state(AdminStates.broadcast)
    await callback.message.edit_text("Send message to broadcast:", reply_markup=cancel_keyboard())
    await callback.answer()

@router.callback_query(F.data == "cancel_action")
async def cancel_action(callback: CallbackQuery, state: FSMContext):
    await state.clear()
    await callback.message.edit_text("Action canceled.")
    await callback.answer()

from sqlalchemy import select
from db.models import User

@router.message(AdminStates.broadcast)
async def process_broadcast(message: Message, state: FSMContext, session: AsyncSession):
    await state.clear()
    await message.answer("Broadcast started...")

    result = await session.execute(select(User))
    users = result.scalars().all()

    count = 0
    for u in users:
        try:
            await message.bot.send_message(u.telegram_id, message.text, parse_mode="HTML")
            count += 1
        except Exception:
            pass

    await message.answer(f"Broadcast finished. Sent to {count} users.")
