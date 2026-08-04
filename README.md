# 🐋 Ethereum Whale Tracker

![Python](https://img.shields.io/badge/Python-3.8+-blue?logo=python)
![Etherscan](https://img.shields.io/badge/API-Etherscan-lightblue)
![Flask](https://img.shields.io/badge/Flask-3.x-black?logo=flask)
![License](https://img.shields.io/badge/License-MIT-yellow)

Monitors the Ethereum blockchain in real time and alerts you whenever a large transaction is detected — in terminal, Telegram, browser, and with sound.

---

## Features

| | Feature | How to enable |
|---|---|---|
| 🎨 | Colored terminal output (🔴🟡🔵 by size) | default |
| 📄 | CSV log of all transactions | default |
| 📊 | Session statistics on Ctrl+C | default |
| 📱 | Telegram alerts to your phone | `--tg-token` `--tg-chat` |
| 👁 | Watch a specific wallet address | `--watch 0x...` |
| 🔊 | Sound alert on new whale | `--sound` |
| 🌐 | Live web dashboard at localhost:5050 | `--web` |

---

## Setup

```bash
# 1. Get a free API key → https://etherscan.io/apis

# 2. Open tracker.py, set your key at line 1:
ETHERSCAN_API_KEY = "your_key_here"

# 3. Install
pip install requests colorama flask

# 4. Run
python tracker.py
```

---

## Usage

```bash
# Terminal only (default)
python tracker.py

# Web dashboard → open http://localhost:5050
python tracker.py --web

# Only show 500+ ETH transactions
python tracker.py --min-eth 500

# Sound + web + custom threshold
python tracker.py --sound --web --min-eth 200

# Watch a specific wallet
python tracker.py --watch 0xABC123...

# Telegram alerts
python tracker.py --tg-token YOUR_TOKEN --tg-chat YOUR_CHAT_ID

# Full power mode
python tracker.py --web --sound --min-eth 100 \
  --tg-token TOKEN --tg-chat ID \
  --watch 0xABC... 0xDEF...
```

---

## All Options

| Flag | Default | Description |
|------|---------|-------------|
| `--min-eth` | `100` | Min transaction size in ETH |
| `--interval` | `15` | Seconds between blockchain scans |
| `--log` | `whales.csv` | Output CSV file |
| `--sound` | off | Play sound on each alert |
| `--web` | off | Start web dashboard |
| `--tg-token` | — | Telegram bot token |
| `--tg-chat` | — | Telegram chat ID |
| `--watch` | — | One or more wallet addresses to track |

---

## Telegram Setup

1. Open Telegram → message **@BotFather** → `/newbot` → copy your token
2. Message **@userinfobot** → copy your chat ID
3. Run:
```bash
python tracker.py --tg-token 123456:ABC... --tg-chat 987654321
```

You'll get a message like this on your phone for every whale:

```
🔴 Whale Alert
💰 1,250.00 ETH
📤 From: 0x1234...abcd
📥 To: 0x5678...ef01
🔗 View on Etherscan
🕐 2024-01-15 14:23:11
```

---

## Whale Tiers

| Color | Tier | Size |
|-------|------|------|
| 🔴 | Mega Whale | ≥ 1,000 ETH |
| 🟡 | Large Whale | ≥ 500 ETH |
| 🔵 | Whale | ≥ 100 ETH (or custom) |
| 🟢 | Watched Wallet | any size |

---

## Stack

- **requests** — Etherscan API
- **colorama** — colored terminal
- **flask** — web dashboard with SSE live streaming
- Etherscan free tier (no credit card required)

---

## License

MIT
