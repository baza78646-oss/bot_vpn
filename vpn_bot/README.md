# VPN Bot

A Telegram VPN bot written in Python using aiogram 3.x, SQLAlchemy 2.0 (async), PostgreSQL, Redis, Yookassa for payments, and py3xui for 3x-ui panel integration (VLESS/Xray).

## Prerequisites

- Docker and Docker Compose
- A Telegram Bot Token
- A running 3x-ui panel instance
- Yookassa shop ID and secret key (optional, will use mock responses if omitted)

## Setup

1. Clone the repository and enter the directory:
   ```bash
   cd vpn_bot
   ```

2. Copy the example `.env` file:
   ```bash
   cp .env.example .env
   ```

3. Edit `.env` with your actual tokens and credentials.
   - Set `BOT_TOKEN` to your Telegram Bot token.
   - Set `ADMIN_IDS` to a comma-separated list of admin Telegram IDs.
   - Set `XRAY_*` variables to point to your 3x-ui panel.
   - Set `YOOKASSA_*` variables if you have Yookassa integration ready.

4. Start the application:
   ```bash
   docker-compose up --build -d
   ```

This will automatically start PostgreSQL, Redis, and the bot. The bot container will run Alembic migrations on startup.
