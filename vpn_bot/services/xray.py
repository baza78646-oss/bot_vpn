import uuid
import logging
from py3xui import AsyncApi
from config import config

logger = logging.getLogger(__name__)

_fake_clients = {}

async def _get_api() -> AsyncApi:
    api = AsyncApi(
        config.XRAY_PANEL_URL,
        config.XRAY_USERNAME,
        config.XRAY_PASSWORD
    )
    return api

async def create_client(email: str, inbound_id: int) -> dict:
    client_uuid = str(uuid.uuid4())
    if not config.XRAY_PANEL_URL or not config.XRAY_USERNAME or not config.XRAY_PASSWORD:
        logger.warning("3x-ui API credentials not configured. Using mock response.")
        vless_link = f"vless://{client_uuid}@127.0.0.1:443?type=tcp&security=reality#MockVPN"
        _fake_clients[client_uuid] = True
        return {"client_id": client_uuid, "link": vless_link}

    try:
        api = await _get_api()
        await api.login()
        await api.client.add(
            inbound_id=inbound_id,
            email=email,
            uuid=client_uuid,
            enable=True,
            flow="xtls-rprx-vision",
            limitIp=0,
            totalGB=0,
            expireTime=0,
            tgId="",
            subId=""
        )

        inbound = await api.inbound.get_by_id(inbound_id)
        port = inbound.port
        vless_link = f"vless://{client_uuid}@{config.XRAY_PANEL_URL.replace('http://', '').replace('https://', '')}:{port}?type=tcp&security=reality#vpn_{email}"
        return {"client_id": client_uuid, "link": vless_link}
    except Exception as e:
        logger.warning(f"3x-ui API failed (create_client): {e}. Using mock response.")
        vless_link = f"vless://{client_uuid}@127.0.0.1:443?type=tcp&security=reality#MockVPN"
        _fake_clients[client_uuid] = True
        return {"client_id": client_uuid, "link": vless_link}

async def delete_client(client_uuid: str, inbound_id: int) -> bool:
    if not config.XRAY_PANEL_URL:
        if client_uuid in _fake_clients:
            del _fake_clients[client_uuid]
        return True
    try:
        api = await _get_api()
        await api.login()
        await api.client.delete(inbound_id=inbound_id, email="", uuid=client_uuid)
        return True
    except Exception as e:
        logger.warning(f"3x-ui API failed (delete_client): {e}. Using mock response.")
        if client_uuid in _fake_clients:
            del _fake_clients[client_uuid]
        return True

async def get_client_stats(client_email: str) -> dict:
    if not config.XRAY_PANEL_URL:
        return {"up": 0, "down": 0, "total": 0}
    try:
        api = await _get_api()
        await api.login()
        stat = await api.client.get_traffic_by_email(client_email)
        return {
            "up": stat.up,
            "down": stat.down,
            "total": stat.up + stat.down
        }
    except Exception as e:
        logger.warning(f"3x-ui API failed (get_client_stats): {e}. Using mock response.")
        return {"up": 0, "down": 0, "total": 0}
