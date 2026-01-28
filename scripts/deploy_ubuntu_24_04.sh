#!/usr/bin/env bash
set -euo pipefail

APP_DIR=${APP_DIR:-"$HOME/partner-m"}
REPO_URL=${REPO_URL:-""}
BOT_TOKEN=${BOT_TOKEN:-""}
DB_USER=${DB_USER:-"partner"}
DB_PASSWORD=${DB_PASSWORD:-"partner"}
DB_NAME=${DB_NAME:-"partner_m"}

if [[ -z "$REPO_URL" ]]; then
  echo "REPO_URL is required (e.g. https://github.com/you/partner-m.git)"
  exit 1
fi

if [[ -z "$BOT_TOKEN" ]]; then
  echo "BOT_TOKEN is required"
  exit 1
fi

sudo apt-get update
sudo apt-get install -y \
  git \
  python3 \
  python3-venv \
  python3-pip \
  build-essential \
  libpq-dev \
  postgresql \
  postgresql-contrib \
  redis-server

if [[ ! -d "$APP_DIR" ]]; then
  git clone "$REPO_URL" "$APP_DIR"
else
  cd "$APP_DIR"
  git pull
fi

sudo systemctl enable --now postgresql

sudo -u postgres psql <<SQL
DO $$
BEGIN
  IF NOT EXISTS (SELECT FROM pg_roles WHERE rolname = '${DB_USER}') THEN
    CREATE ROLE ${DB_USER} LOGIN PASSWORD '${DB_PASSWORD}';
  END IF;
END$$;

DO $$
BEGIN
  IF NOT EXISTS (SELECT FROM pg_database WHERE datname = '${DB_NAME}') THEN
    CREATE DATABASE ${DB_NAME} OWNER ${DB_USER};
  END IF;
END$$;

\c ${DB_NAME}
CREATE EXTENSION IF NOT EXISTS pg_trgm;
SQL

cd "$APP_DIR"
python3 -m venv .venv
source .venv/bin/activate
pip install --upgrade pip
pip install -r requirements.txt

cat > .env <<ENV
BOT_TOKEN=${BOT_TOKEN}
DATABASE_URL=postgresql+asyncpg://${DB_USER}:${DB_PASSWORD}@localhost:5432/${DB_NAME}
ADMIN_PHONE=89047678710
MANAGER_PHONE=+7999999999
ENV

cat > /etc/systemd/system/partner-m-api.service <<SERVICE
[Unit]
Description=Partner-m API
After=network.target postgresql.service

[Service]
Type=simple
WorkingDirectory=${APP_DIR}
EnvironmentFile=${APP_DIR}/.env
ExecStart=${APP_DIR}/.venv/bin/uvicorn app.main:app --host 0.0.0.0 --port 8000
Restart=always

[Install]
WantedBy=multi-user.target
SERVICE

cat > /etc/systemd/system/partner-m-bot.service <<SERVICE
[Unit]
Description=Partner-m Telegram Bot
After=network.target postgresql.service

[Service]
Type=simple
WorkingDirectory=${APP_DIR}
EnvironmentFile=${APP_DIR}/.env
ExecStart=${APP_DIR}/.venv/bin/python -m app.bot.main
Restart=always

[Install]
WantedBy=multi-user.target
SERVICE

sudo systemctl daemon-reload
sudo systemctl enable --now partner-m-api
sudo systemctl enable --now partner-m-bot

echo "Deployment complete. API on :8000, bot running."
