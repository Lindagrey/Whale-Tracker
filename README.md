# Ethereum Whale Tracker 🐋

> Track large ETH transactions in real time — terminal, Telegram, browser, sound.

![Python](https://img.shields.io/badge/Python-3.8+-blue?logo=python)
![Etherscan](https://img.shields.io/badge/Etherscan-Free_API-lightblue)
![Flask](https://img.shields.io/badge/Web_Dashboard-localhost:5050-black?logo=flask)
![License](https://img.shields.io/badge/License-MIT-yellow)

---

## What it does

Scans every new Ethereum block and fires an alert the moment a transaction above your threshold appears. Works in three modes at once: terminal, Telegram bot on your phone, and a live web dashboard in your browser.

---

## Quick Start

```bash
# Install
pip install requests colorama flask

# Set your Etherscan API key in tracker.py:
# ETHERSCAN_API_KEY = "your_key"   ← get it free at etherscan.io/apis

# Run
python tracker.py
```

---

## Examples

```bash
# Basic
python tracker.py

# Only show transactions ≥ 500 ETH
python tracker.py --min-eth 500

# Open web dashboard at http://localhost:5050
python tracker.py --web

# Play a sound on every alert
python tracker.py --sound

# Watch a specific wallet (any size)
python tracker.py --watch 0xYOUR_WALLET

# Send Telegram alerts
python tracker.py --tg-token YOUR_BOT_TOKEN --tg-chat YOUR_CHAT_ID

# Everything at once
python tracker.py --web --sound --min-eth 100 --tg-token TOKEN --tg-chat ID --watch 0x...
```

---

## Telegram in 2 steps

1. Message **@BotFather** → `/newbot` → copy token
2. Message **@userinfobot** → copy your chat ID

Alert looks like this:
```
🔴 Whale Alert
💰 1,250.00 ETH
📤 From: 0x1234...abcd
📥 To: 0x5678...ef01
🔗 View on Etherscan
```

---

## Transaction tiers

| | Size | Color |
|---|---|---|
| 🔴 Mega Whale | ≥ 1,000 ETH | Red |
| 🟡 Large Whale | ≥ 500 ETH | Yellow |
| 🔵 Whale | ≥ 100 ETH | Cyan |
| 🟢 Watched wallet | any size | Green |

---

## All flags

| Flag | Default | Description |
|------|---------|-------------|
| `--min-eth` | `100` | Minimum ETH to trigger alert |
| `--interval` | `15` | Seconds between block scans |
| `--log` | `whales.csv` | CSV log file path |
| `--sound` | off | Beep on each alert |
| `--web` | off | Start web dashboard |
| `--tg-token` | — | Telegram bot token |
| `--tg-chat` | — | Telegram chat ID |
| `--watch` | — | Wallet addresses to always track |

---

## Press Ctrl+C to see session stats

```
══════════════════════════════════════════
  📊  SESSION STATISTICS
══════════════════════════════════════════
  Duration  : 12m 34s
  Alerts    : 7
  Volume    : 4,821.00 ETH
  🔴 Mega   : 2
  🟡 Large  : 3
  🔵 Whale  : 2

  🏆 Biggest: 1,800.00 ETH
  💾 Saved to: whales.csv
══════════════════════════════════════════
```

---

## Stack

- `requests` — Etherscan API
- `colorama` — terminal colors
- `flask` — web dashboard with live streaming (SSE)

No paid APIs. No registration required beyond Etherscan free tier.

---

## License

MIT
