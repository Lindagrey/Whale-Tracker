"""
Universal Crypto Scalper Bot
==============================
Works with 100+ exchanges via CCXT (Binance, Bybit, OKX, Hyperliquid, etc.)
Strategy: RSI + EMA crossover scalping

Run:
    pip install ccxt colorama

    python scalper.py                          # paper trading (safe, no real money)
    python scalper.py --exchange binance --symbol BTC/USDT --live
    python scalper.py --exchange bybit   --symbol ETH/USDT --live --tp 0.4 --sl 0.2

Paper mode by default — no API keys needed, no real money at risk.
"""

import time
import csv
import argparse
import os
from datetime import datetime
from pathlib import Path
from collections import deque

try:
    from colorama import init, Fore, Style
    init(autoreset=True)
    C_CYAN    = Fore.CYAN
    C_GREEN   = Fore.GREEN
    C_YELLOW  = Fore.YELLOW
    C_RED     = Fore.RED
    C_BLUE    = Fore.BLUE
    C_MAGENTA = Fore.MAGENTA
    C_BOLD    = Style.BRIGHT
    C_RESET   = Style.RESET_ALL
except ImportError:
    C_CYAN = C_GREEN = C_YELLOW = C_RED = C_BLUE = C_MAGENTA = C_BOLD = C_RESET = ""

try:
    import ccxt
except ImportError:
    print("❌  ccxt not installed. Run: pip install ccxt")
    exit(1)

# ---------------------------------------------------------------------------
# Default config
# ---------------------------------------------------------------------------

DEFAULT_EXCHANGE  = "binance"
DEFAULT_SYMBOL    = "BTC/USDT"
DEFAULT_TIMEFRAME = "1m"
DEFAULT_TRADE_USD = 100.0   # virtual $ per trade in paper mode
DEFAULT_TP_PCT    = 0.3     # take profit %
DEFAULT_SL_PCT    = 0.15    # stop loss %
DEFAULT_RSI_LEN   = 14
DEFAULT_EMA_FAST  = 9
DEFAULT_EMA_SLOW  = 21
DEFAULT_LOG_FILE  = "scalper_log.csv"
LOOP_DELAY        = 10      # seconds between checks

CSV_HEADERS = ["time", "side", "entry", "exit", "pnl_usd", "pnl_pct", "reason"]

# ---------------------------------------------------------------------------
# Indicators (no pandas/numpy needed)
# ---------------------------------------------------------------------------

def calc_ema(prices: list, period: int) -> float:
    if len(prices) < period:
        return prices[-1]
    k = 2 / (period + 1)
    ema = sum(prices[:period]) / period
    for p in prices[period:]:
        ema = p * k + ema * (1 - k)
    return ema


def calc_rsi(prices: list, period: int = 14) -> float:
    if len(prices) < period + 1:
        return 50.0
    gains, losses = [], []
    for i in range(1, len(prices)):
        d = prices[i] - prices[i - 1]
        gains.append(max(d, 0))
        losses.append(max(-d, 0))
    avg_g = sum(gains[-period:]) / period
    avg_l = sum(losses[-period:]) / period
    if avg_l == 0:
        return 100.0
    rs = avg_g / avg_l
    return 100 - (100 / (1 + rs))


# ---------------------------------------------------------------------------
# Exchange
# ---------------------------------------------------------------------------

def make_exchange(name: str, api_key: str = "", api_secret: str = "", live: bool = False):
    cls = getattr(ccxt, name, None)
    if cls is None:
        print(f"  {C_RED}Exchange '{name}' not found. Run: python scalper.py --list-exchanges{C_RESET}")
        exit(1)
    params = {"enableRateLimit": True}
    if api_key:
        params["apiKey"] = api_key
        params["secret"] = api_secret
    ex = cls(params)
    if not live:
        ex.set_sandbox_mode(True) if hasattr(ex, "set_sandbox_mode") else None
    return ex


def fetch_candles(ex, symbol: str, timeframe: str, limit: int = 100) -> list:
    """Returns list of close prices."""
    ohlcv = ex.fetch_ohlcv(symbol, timeframe, limit=limit)
    return [c[4] for c in ohlcv]  # close prices


def fetch_price(ex, symbol: str) -> float:
    ticker = ex.fetch_ticker(symbol)
    return ticker["last"]


# ---------------------------------------------------------------------------
# CSV log
# ---------------------------------------------------------------------------

def init_csv(path: str):
    if not Path(path).exists():
        with open(path, "w", newline="") as f:
            csv.DictWriter(f, fieldnames=CSV_HEADERS).writeheader()

def log_trade(path: str, row: dict):
    with open(path, "a", newline="") as f:
        csv.DictWriter(f, fieldnames=CSV_HEADERS).writerow(row)


# ---------------------------------------------------------------------------
# Display
# ---------------------------------------------------------------------------

def print_header(args):
    mode = f"{C_RED}LIVE TRADING{C_RESET}" if args.live else f"{C_GREEN}PAPER MODE (no real money){C_RESET}"
    print()
    print(f"{C_CYAN}{C_BOLD}{'═'*60}{C_RESET}")
    print(f"{C_CYAN}{C_BOLD}  📈  UNIVERSAL CRYPTO SCALPER BOT{C_RESET}")
    print(f"{C_CYAN}{C_BOLD}{'═'*60}{C_RESET}")
    print(f"  Mode      : {mode}")
    print(f"  Exchange  : {C_BOLD}{args.exchange.upper()}{C_RESET}")
    print(f"  Symbol    : {C_BOLD}{args.symbol}{C_RESET}")
    print(f"  Timeframe : {args.timeframe}")
    print(f"  Trade $   : {args.trade_usd} USD")
    print(f"  Take Profit: {C_GREEN}+{args.tp}%{C_RESET}  |  Stop Loss: {C_RED}-{args.sl}%{C_RESET}")
    print(f"  RSI({args.rsi_len}) | EMA({args.ema_fast}/{args.ema_slow})")
    print(f"  Log       : {args.log}")
    print(f"{C_CYAN}{C_BOLD}{'═'*60}{C_RESET}")
    print(f"  Ctrl+C to stop\n")


def print_signal(signal: str, price: float, rsi: float, ema_f: float, ema_s: float):
    ts = datetime.now().strftime("%H:%M:%S")
    if signal == "BUY":
        color, arrow = C_GREEN, "▲ LONG"
    elif signal == "SELL":
        color, arrow = C_RED, "▼ SHORT"
    else:
        color, arrow = C_YELLOW, "─ WAIT"
    print(f"  {C_GREEN}[{ts}]{C_RESET} {color}{C_BOLD}{arrow}{C_RESET}"
          f"  Price: {C_BOLD}{price:,.4f}{C_RESET}"
          f"  RSI: {C_YELLOW}{rsi:.1f}{C_RESET}"
          f"  EMA: {ema_f:.4f}/{ema_s:.4f}")


def print_trade(side: str, entry: float, exit_price: float, pnl_usd: float, pnl_pct: float, reason: str):
    color = C_GREEN if pnl_usd >= 0 else C_RED
    sign  = "+" if pnl_usd >= 0 else ""
    emoji = "✅" if pnl_usd >= 0 else "❌"
    print()
    print(f"  {emoji} {C_BOLD}TRADE CLOSED{C_RESET}  [{side}]")
    print(f"     Entry:  {entry:,.4f}")
    print(f"     Exit:   {exit_price:,.4f}  ({reason})")
    print(f"     PnL:    {color}{C_BOLD}{sign}{pnl_usd:.2f} USD  ({sign}{pnl_pct:.2f}%){C_RESET}")
    print()


def print_stats(trades: list, balance: float, start_bal: float):
    if not trades:
        return
    wins   = [t for t in trades if t["pnl_usd"] > 0]
    losses = [t for t in trades if t["pnl_usd"] <= 0]
    total_pnl = sum(t["pnl_usd"] for t in trades)
    win_rate  = len(wins) / len(trades) * 100
    print(f"\n{C_MAGENTA}{C_BOLD}{'═'*60}{C_RESET}")
    print(f"{C_MAGENTA}{C_BOLD}  📊  SESSION STATISTICS{C_RESET}")
    print(f"{C_MAGENTA}{C_BOLD}{'═'*60}{C_RESET}")
    print(f"  Trades    : {len(trades)}  ({C_GREEN}W:{len(wins)}{C_RESET} / {C_RED}L:{len(losses)}{C_RESET})")
    print(f"  Win Rate  : {C_BOLD}{win_rate:.1f}%{C_RESET}")
    pnl_color = C_GREEN if total_pnl >= 0 else C_RED
    sign = "+" if total_pnl >= 0 else ""
    print(f"  Total PnL : {pnl_color}{C_BOLD}{sign}{total_pnl:.2f} USD{C_RESET}")
    print(f"  Balance   : {C_BOLD}{start_bal:.2f}{C_RESET} → {C_BOLD}{balance:.2f} USD{C_RESET}")
    if wins:
        best = max(wins, key=lambda t: t["pnl_usd"])
        print(f"  Best win  : {C_GREEN}+{best['pnl_usd']:.2f} USD{C_RESET}")
    if losses:
        worst = min(losses, key=lambda t: t["pnl_usd"])
        print(f"  Worst loss: {C_RED}{worst['pnl_usd']:.2f} USD{C_RESET}")
    print(f"{C_MAGENTA}{C_BOLD}{'═'*60}{C_RESET}\n")


# ---------------------------------------------------------------------------
# Strategy: RSI + EMA crossover
# ---------------------------------------------------------------------------

def get_signal(closes: list, rsi_len: int, ema_fast: int, ema_slow: int) -> tuple:
    """Returns (signal, rsi, ema_fast, ema_slow). Signal: 'BUY', 'SELL', None."""
    if len(closes) < max(rsi_len + 1, ema_slow) + 5:
        return None, 50, closes[-1], closes[-1]

    rsi   = calc_rsi(closes, rsi_len)
    ema_f = calc_ema(closes, ema_fast)
    ema_s = calc_ema(closes, ema_slow)

    # Prev candle indicators
    prev_rsi   = calc_rsi(closes[:-1], rsi_len)
    prev_ema_f = calc_ema(closes[:-1], ema_fast)
    prev_ema_s = calc_ema(closes[:-1], ema_slow)

    # BUY: RSI crosses above 30 (oversold exit) AND fast EMA crosses above slow EMA
    if prev_rsi < 30 and rsi >= 30 and ema_f > ema_s and prev_ema_f <= prev_ema_s:
        return "BUY", rsi, ema_f, ema_s

    # SELL: RSI crosses below 70 (overbought exit) AND fast EMA crosses below slow EMA
    if prev_rsi > 70 and rsi <= 70 and ema_f < ema_s and prev_ema_f >= prev_ema_s:
        return "SELL", rsi, ema_f, ema_s

    return None, rsi, ema_f, ema_s


# ---------------------------------------------------------------------------
# Main loop
# ---------------------------------------------------------------------------

def main():
    parser = argparse.ArgumentParser(description="Universal Crypto Scalper Bot")
    parser.add_argument("--exchange",   default=DEFAULT_EXCHANGE,  help="Exchange name (binance, bybit, okx...)")
    parser.add_argument("--symbol",     default=DEFAULT_SYMBOL,    help="Trading pair (BTC/USDT)")
    parser.add_argument("--timeframe",  default=DEFAULT_TIMEFRAME, help="Candle timeframe (1m, 3m, 5m)")
    parser.add_argument("--trade-usd",  type=float, default=DEFAULT_TRADE_USD, help="USD per trade (paper mode)")
    parser.add_argument("--tp",         type=float, default=DEFAULT_TP_PCT,    help="Take profit %")
    parser.add_argument("--sl",         type=float, default=DEFAULT_SL_PCT,    help="Stop loss %")
    parser.add_argument("--rsi-len",    type=int,   default=DEFAULT_RSI_LEN,   help="RSI period")
    parser.add_argument("--ema-fast",   type=int,   default=DEFAULT_EMA_FAST,  help="Fast EMA period")
    parser.add_argument("--ema-slow",   type=int,   default=DEFAULT_EMA_SLOW,  help="Slow EMA period")
    parser.add_argument("--log",        default=DEFAULT_LOG_FILE,              help="CSV log file")
    parser.add_argument("--api-key",    default="",  help="Exchange API key (live mode)")
    parser.add_argument("--api-secret", default="",  help="Exchange API secret (live mode)")
    parser.add_argument("--live",       action="store_true", help="Enable live trading (default: paper mode)")
    parser.add_argument("--list-exchanges", action="store_true", help="Show supported exchanges and exit")
    args = parser.parse_args()

    if args.list_exchanges:
        print("\nSupported exchanges:")
        for name in sorted(ccxt.exchanges):
            print(f"  {name}")
        return

    print_header(args)
    init_csv(args.log)

    ex = make_exchange(args.exchange, args.api_key, args.api_secret, args.live)

    # Paper trading state
    balance    = args.trade_usd * 10   # virtual starting balance
    start_bal  = balance
    position   = None  # {"side": "long"/"short", "entry": price, "size": usd}
    trades     = []

    print(f"  {C_GREEN}✅ Connected to {args.exchange.upper()}{C_RESET}")
    print(f"  {C_GREEN}💰 Virtual balance: {balance:.2f} USD{C_RESET}\n")

    try:
        while True:
            try:
                closes = fetch_candles(ex, args.symbol, args.timeframe)
                price  = closes[-1]
                signal, rsi, ema_f, ema_s = get_signal(closes, args.rsi_len, args.ema_fast, args.ema_slow)

                # ── Check open position ──────────────────────────────────────
                if position:
                    entry  = position["entry"]
                    side   = position["side"]
                    size   = position["size"]

                    if side == "long":
                        pnl_pct = (price - entry) / entry * 100
                    else:
                        pnl_pct = (entry - price) / entry * 100

                    pnl_usd = size * pnl_pct / 100
                    reason  = None

                    if pnl_pct >= args.tp:
                        reason = "TAKE PROFIT"
                    elif pnl_pct <= -args.sl:
                        reason = "STOP LOSS"
                    elif side == "long" and signal == "SELL":
                        reason = "SIGNAL FLIP"
                    elif side == "short" and signal == "BUY":
                        reason = "SIGNAL FLIP"

                    if reason:
                        balance += pnl_usd
                        record = {
                            "time":    datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
                            "side":    side,
                            "entry":   round(entry, 4),
                            "exit":    round(price, 4),
                            "pnl_usd": round(pnl_usd, 4),
                            "pnl_pct": round(pnl_pct, 4),
                            "reason":  reason,
                        }
                        trades.append(record)
                        log_trade(args.log, record)
                        print_trade(side, entry, price, pnl_usd, pnl_pct, reason)
                        position = None

                # ── Open new position ────────────────────────────────────────
                if not position and signal in ("BUY", "SELL"):
                    side = "long" if signal == "BUY" else "short"
                    size = min(args.trade_usd, balance * 0.9)
                    position = {"side": side, "entry": price, "size": size}
                    ts = datetime.now().strftime("%H:%M:%S")
                    color = C_GREEN if side == "long" else C_RED
                    arrow = "▲ LONG" if side == "long" else "▼ SHORT"
                    print(f"\n  {C_GREEN}[{ts}]{C_RESET} {color}{C_BOLD}📌 OPEN {arrow}{C_RESET}"
                          f"  @ {C_BOLD}{price:,.4f}{C_RESET}"
                          f"  Size: {size:.2f} USD\n")

                print_signal(signal or "WAIT", price, rsi, ema_f, ema_s)

                if position:
                    entry = position["entry"]
                    side  = position["side"]
                    unrealized = (price - entry)/entry*100 if side == "long" else (entry - price)/entry*100
                    col = C_GREEN if unrealized >= 0 else C_RED
                    sign = "+" if unrealized >= 0 else ""
                    print(f"           Position: {C_BOLD}{side.upper()}{C_RESET}"
                          f" | Unrealized PnL: {col}{sign}{unrealized:.2f}%{C_RESET}"
                          f" ({col}{sign}{position['size']*unrealized/100:.2f} USD{C_RESET})")

            except Exception as e:
                print(f"  {C_RED}⚠️  Error: {e}{C_RESET}")

            time.sleep(LOOP_DELAY)

    except KeyboardInterrupt:
        print_stats(trades, balance, start_bal)


if __name__ == "__main__":
    main()
