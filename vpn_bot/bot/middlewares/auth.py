from typing import Callable, Dict, Any, Awaitable
from aiogram import BaseMiddleware
from aiogram.types import Message, CallbackQuery
from sqlalchemy.ext.asyncio import AsyncSession
from db.crud import get_user, create_user

class AuthMiddleware(BaseMiddleware):
    async def __call__(
        self,
        handler: Callable[[Message | CallbackQuery, Dict[str, Any]], Awaitable[Any]],
        event: Message | CallbackQuery,
        data: Dict[str, Any]
    ) -> Any:
        session: AsyncSession = data['session']
        telegram_user = event.from_user

        if telegram_user:
            user = await get_user(session, telegram_user.id)
            if not user:
                user = await create_user(session, telegram_user.id, telegram_user.username)
            data['db_user'] = user

        return await handler(event, data)
