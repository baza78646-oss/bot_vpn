from aiogram.types import InlineKeyboardMarkup, InlineKeyboardButton
from aiogram.utils.keyboard import InlineKeyboardBuilder
from config import config

def plans_keyboard() -> InlineKeyboardMarkup:
    builder = InlineKeyboardBuilder()
    for plan_id, plan_data in config.plans_dict.items():
        text = f"{plan_id} - {plan_data['price']} RUB"
        builder.button(text=text, callback_data=f"buy_{plan_id}")
    builder.adjust(1)
    return builder.as_markup()

def payment_keyboard(url: str, payment_id: str) -> InlineKeyboardMarkup:
    builder = InlineKeyboardBuilder()
    builder.button(text="💳 Pay", url=url)
    builder.button(text="🔄 Check Payment", callback_data=f"check_pay_{payment_id}")
    builder.adjust(1)
    return builder.as_markup()

def admin_keyboard() -> InlineKeyboardMarkup:
    builder = InlineKeyboardBuilder()
    builder.button(text="Broadcast Message", callback_data="admin_broadcast")
    builder.button(text="Manage Subs", callback_data="admin_subs")
    builder.adjust(1)
    return builder.as_markup()

def cancel_keyboard() -> InlineKeyboardMarkup:
    builder = InlineKeyboardBuilder()
    builder.button(text="Cancel", callback_data="cancel_action")
    return builder.as_markup()
