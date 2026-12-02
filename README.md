# candle-signal — Skill Claude untuk membaca pola candle

Skill Claude yang membaca pola candlestick dari data OHLC (CSV/Excel) atau screenshot chart, lalu memberi:
- Arah **BUY / SELL / WAIT** (16 pola candle + konfirmasi tren EMA20/50, RSI, support/resistance)
- **Entry, Stop Loss (berbasis ATR), TP1 & TP2** (risk:reward 1:1,5 dan 1:2,5, bisa diatur)
- **Backtest** otomatis: berapa persen sinyal kena TP1 vs SL di data tersebut

Tanpa TradingView berbayar — data bisa dari Yahoo Finance, MetaTrader (History Center), atau Binance.

## Cara pasang
**Claude.ai / aplikasi Claude:** download folder `candle-signal/` sebagai ZIP → Settings → Capabilities → Skills → Upload skill.

**Claude Code:** salin folder `candle-signal/` ke `~/.claude/skills/`.

## Cara pakai
Kirim file CSV harga (kolom open, high, low, close + tanggal) atau screenshot chart, lalu tulis: *"baca candle ini"*.

Manual:
```
pip install pandas numpy
python3 candle-signal/scripts/candle_signal.py data.csv
python3 candle-signal/scripts/candle_signal.py data.csv --rr1 2 --rr2 3 --atr-sl 1 --min-score 4
```

## Penting
Pola candle tidak memastikan arah harga. Selalu cek hasil backtest untuk aset & timeframe yang dipakai.
Sinyal berbasis aturan teknikal, **bukan saran investasi**. Risiko trading sepenuhnya tanggung jawab pengguna.

---
Develop Program By Nurman Catra
