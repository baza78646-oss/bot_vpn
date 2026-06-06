from aiogram.types import ReplyKeyboardMarkup, KeyboardButton
from bot import texts

def main_menu() -> ReplyKeyboardMarkup:
    return ReplyKeyboardMarkup(
        keyboard=[
            [KeyboardButton(text=texts.MY_SUBSCRIPTION), KeyboardButton(text=texts.BUY_VPN)],
            [KeyboardButton(text=texts.REFERRAL_PROGRAM), KeyboardButton(text=texts.SUPPORT)]
        ],
        resize_keyboard=True
    )
