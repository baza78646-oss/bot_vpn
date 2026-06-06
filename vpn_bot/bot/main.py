import asyncio
import logging
from aiohttp import web
from aiogram import Bot, Dispatcher
from aiogram.client.default import DefaultBotProperties
from aiogram.enums import ParseMode
from aiogram.fsm.storage.redis import RedisStorage
from sqlalchemy.ext.asyncio import create_async_engine, async_sessionmaker
from apscheduler.schedulers.asyncio import AsyncIOScheduler
from aiogram.types import InlineKeyboardMarkup, InlineKeyboardButton

from config import config
from bot.middlewares.auth import AuthMiddleware
from bot.handlers import start, cabinet, subscription, referral, admin
from db.crud import get_expired_subscriptions, get_expiring_subscriptions, update_subscription_status, get_payment_by_provider_id, get_user
from services.xray import delete_client

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

async def expiry_check_job(session_maker, bot: Bot):
    async with session_maker() as session:
        expired = await get_expired_subscriptions(session)
        for sub in expired:
            await update_subscription_status(session, sub.id, "expired")
            await delete_client(sub.xray_client_id, config.XRAY_INBOUND_ID)

            user = await get_user(session, sub.user_id) # sub.user_id is telegram_id
            if user:
                try:
                    await bot.send_message(user.telegram_id, "⚠️ Your VPN subscription has expired and your connection has been removed. You can renew it in the menu.")
                except Exception as e:
                    logger.error(f"Failed to send expiry message to {user.telegram_id}: {e}")
            logger.info(f"Subscription {sub.id} expired and client removed from Xray.")

async def expiry_warning_job(session_maker, bot: Bot):
    async with session_maker() as session:
        expiring = await get_expiring_subscriptions(session, threshold_days=3)
        for sub in expiring:
            try:
                days_left = (sub.expires_at - __import__('datetime').datetime.utcnow()).days
                keyboard = InlineKeyboardMarkup(inline_keyboard=[
                    [InlineKeyboardButton(text="Renew Subscription", callback_data="buy_")] # we can just let them go to the menu
                ])
                await bot.send_message(
                    sub.user_id,
                    f"⏰ Your VPN subscription will expire in {days_left} days. Don't forget to renew it to stay connected!",
                    reply_markup=InlineKeyboardMarkup(inline_keyboard=[
                        [InlineKeyboardButton(text="Renew now", callback_data="buy_1month")] # Example quick renew
                    ])
                )
            except Exception as e:
                logger.error(f"Failed to send expiry warning to {sub.user_id}: {e}")

async def handle_webhook(request):
    bot = request.app['bot']
    session_maker = request.app['session_maker']
    try:
        data = await request.json()
        logger.info(f"Received webhook: {data}")

        event = data.get("event")
        if event == "payment.succeeded":
            payment_obj = data.get("object", {})
            payment_id = payment_obj.get("id")
            if payment_id:
                async with session_maker() as session:
                    payment = await get_payment_by_provider_id(session, payment_id)
                    if payment and payment.status != "paid":
                        user = await get_user(session, payment.user_id)
                        # We simulate a message context to send the result
                        class MockBotCall:
                            def __init__(self, bot, chat_id):
                                self.bot = bot
                                self.chat_id = chat_id
                            async def answer(self, text, parse_mode=None):
                                await self.bot.send_message(self.chat_id, text, parse_mode=parse_mode)

                        mock_call = MockBotCall(bot, payment.user_id)
                        await subscription.complete_payment_and_activate(session, mock_call, user, payment)

        return web.Response(text="OK")
    except Exception as e:
        logger.error(f"Webhook error: {e}")
        return web.Response(status=400)

async def main():
    engine = create_async_engine(config.DATABASE_URL)
    session_maker = async_sessionmaker(engine, expire_on_commit=False)

    storage = RedisStorage.from_url(config.REDIS_URL)
    bot = Bot(token=config.BOT_TOKEN, default=DefaultBotProperties(parse_mode=ParseMode.HTML))
    dp = Dispatcher(storage=storage)

    @dp.update.outer_middleware()
    async def db_session_middleware(handler, event, data):
        async with session_maker() as session:
            data['session'] = session
            return await handler(event, data)

    dp.message.middleware(AuthMiddleware())
    dp.callback_query.middleware(AuthMiddleware())

    dp.include_routers(
        start.router,
        cabinet.router,
        subscription.router,
        referral.router,
        admin.router
    )

    scheduler = AsyncIOScheduler()
    scheduler.add_job(expiry_check_job, "cron", hour=0, minute=0, args=[session_maker, bot])
    scheduler.add_job(expiry_warning_job, "cron", hour=12, minute=0, args=[session_maker, bot])
    scheduler.start()

    app = web.Application()
    app['bot'] = bot
    app['session_maker'] = session_maker
    app.router.add_post('/webhook', handle_webhook)
    runner = web.AppRunner(app)
    await runner.setup()
    site = web.TCPSite(runner, '0.0.0.0', 8080)
    await site.start()

    logger.info("Starting bot...")
    await dp.start_polling(bot)

if __name__ == "__main__":
    asyncio.run(main())
