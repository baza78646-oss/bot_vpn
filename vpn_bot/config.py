import json
from typing import List, Dict, Any
from pydantic_settings import BaseSettings, SettingsConfigDict

class Settings(BaseSettings):
    BOT_TOKEN: str = "fallback_token"
    ADMIN_IDS: str = "123456789"
    DATABASE_URL: str = "postgresql+asyncpg://user:password@db:5432/vpn_bot"
    REDIS_URL: str = "redis://redis:6379/0"
    XRAY_PANEL_URL: str = ""
    XRAY_USERNAME: str = ""
    XRAY_PASSWORD: str = ""
    XRAY_INBOUND_ID: int = 1
    YOOKASSA_SHOP_ID: str = ""
    YOOKASSA_SECRET_KEY: str = ""
    WEBHOOK_URL: str = ""
    REFERRAL_BONUS_PERCENT: int = 10
    PLANS: str = '{"1month": {"days": 30, "price": 199}, "3months": {"days": 90, "price": 499}, "6months": {"days": 180, "price": 899}}'

    model_config = SettingsConfigDict(env_file=".env", env_file_encoding="utf-8", extra="ignore")

    @property
    def admin_ids_list(self) -> List[int]:
        return [int(x.strip()) for x in self.ADMIN_IDS.split(",") if x.strip().isdigit()]

    @property
    def plans_dict(self) -> Dict[str, Dict[str, Any]]:
        return json.loads(self.PLANS)

config = Settings()
