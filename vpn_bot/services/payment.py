import uuid
import logging
from yookassa import Configuration, Payment
from config import config

logger = logging.getLogger(__name__)

if config.YOOKASSA_SHOP_ID and config.YOOKASSA_SECRET_KEY:
    Configuration.account_id = config.YOOKASSA_SHOP_ID
    Configuration.secret_key = config.YOOKASSA_SECRET_KEY

import asyncio

async def create_payment_url(amount: float, description: str, metadata: dict) -> dict:
    if not config.YOOKASSA_SHOP_ID or not config.YOOKASSA_SECRET_KEY:
        logger.warning("Yookassa credentials not provided. Using mock payment url.")
        payment_id = str(uuid.uuid4())
        return {
            "payment_id": payment_id,
            "url": f"https://mock-payment-gateway.local/pay/{payment_id}"
        }

    try:
        payment = await asyncio.to_thread(Payment.create, {
            "amount": {
                "value": str(amount),
                "currency": "RUB"
            },
            "confirmation": {
                "type": "redirect",
                "return_url": config.WEBHOOK_URL
            },
            "capture": True,
            "description": description,
            "metadata": metadata
        }, str(uuid.uuid4()))
        return {
            "payment_id": payment.id,
            "url": payment.confirmation.confirmation_url
        }
    except Exception as e:
        logger.error(f"Yookassa create payment failed: {e}")
        raise e

async def check_payment_status(payment_id: str) -> str:
    if not config.YOOKASSA_SHOP_ID or not config.YOOKASSA_SECRET_KEY:
        logger.warning("Yookassa credentials not provided. Returning mock payment status 'succeeded'.")
        return "succeeded"

    try:
        payment = await asyncio.to_thread(Payment.find_one, payment_id)
        return payment.status
    except Exception as e:
        logger.error(f"Yookassa check payment failed: {e}")
        return "pending"
