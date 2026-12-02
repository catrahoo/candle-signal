---
name: candle-signal
description: Baca pola candlestick dari data OHLC (CSV/Excel/screenshot chart) lalu beri arah BUY/SELL/WAIT, entry, stop loss, take profit, dan backtest win rate.
---

# Candle Signal — pembaca pola candle + Entry/SL/TP

Dipakai saat user minta baca chart/candle, sinyal buy/sell, atau menentukan SL/TP untuk saham, crypto, forex, atau emas.

## 1. Ambil data (gratis, tanpa TradingView berbayar)
Urutan pilihan:
1. **File dari user** (CSV/XLSX) yang punya kolom open, high, low, close (+ tanggal). Sumber gratis yang bisa disarankan:
   - Saham IDX/US: Yahoo Finance → halaman saham → Historical Data → Download (atau investing.com).
   - Forex/emas: MetaTrader 4/5 → Tools → History Center → Export (CSV).
   - Crypto: halaman Binance → Data download (data.binance.vision), atau minta Claude ambil lewat WebFetch:
     `https://api.binance.com/api/v3/klines?symbol=BTCUSDT&interval=4h&limit=500`
     (kolom array: [openTime, open, high, low, close, volume, ...]) → simpan sebagai CSV.
2. **Screenshot chart**: kalau hanya ada gambar, baca candle secara visual (tren, pola 1–3 candle terakhir, support/resistance terdekat). Beri Entry/SL/TP perkiraan, lalu tandai jelas bahwa ini **perkiraan visual, tanpa backtest**, dan sarankan minta data CSV supaya hasilnya presisi.

Jumlah data minimal 60 candle, idealnya 200 candle atau lebih. Tanyakan timeframe-nya (1H/4H/D1) kalau belum jelas.

## 2. Jalankan skrip
Skrip ada di `scripts/candle_signal.py` (di folder skill ini). Jalankan:
```
python3 scripts/candle_signal.py data.csv            # default: RR 1:1.5 & 1:2.5, SL = low/high pola - 0.5 ATR
python3 scripts/candle_signal.py data.csv --rr1 2 --rr2 3 --atr-sl 1 --min-score 4   # lebih ketat
```
Kalau file berbentuk XLSX, konversi dulu ke CSV dengan pandas.

## 3. Cara membaca & menyampaikan hasil
- Output: kondisi terakhir (tren EMA20/50, RSI, ATR, support/resistance), sinyal candle terakhir, 5 sinyal terakhir, dan backtest.
- Logika: pola candle (engulfing, hammer, shooting star, morning/evening star, piercing/dark cloud, harami, three soldiers/crows, marubozu) diberi bobot, lalu ditambah skor jika searah tren, memantul dari support, atau mendapat tolakan di resistance, dan disesuaikan dengan RSI. Kalau skor di bawah min-score, hasilnya **WAIT**.
- Sajikan ringkas dalam Bahasa Indonesia: Arah, Entry, SL, TP1, TP2, alasan (pola + tren), lalu hasil backtest.
- **Wajib jujur soal backtest**: kalau win rate di bawah titik impas atau ekspektasinya ≤ 0R, katakan setup ini tidak terbukti menguntungkan di data tersebut dan sarankan coba timeframe lain atau setting yang lebih ketat.
- Sarankan manajemen risiko: risiko maksimal 1–2% modal per trade, SL selalu dipasang, ambil sebagian di TP1 lalu geser SL ke entry.
- Tutup dengan satu baris: sinyal berbasis aturan teknikal, bukan prediksi pasti dan bukan saran investasi; keputusan ada di user.
