#!/usr/bin/env python3
"""Candle pattern signal: deteksi pola candle + arah BUY/SELL + Entry/SL/TP + backtest.
Pemakaian: python candle_signal.py data.csv [--rr1 1.5] [--rr2 2.5] [--atr-sl 0.5] [--last 5]
CSV minimal punya kolom open, high, low, close (nama kolom bebas huruf besar/kecil).
"""
import sys, argparse
import pandas as pd
import numpy as np

ALIAS = {
    "open": ["open", "o", "buka", "pembukaan", "terakhir_buka"],
    "high": ["high", "h", "tinggi", "tertinggi"],
    "low": ["low", "l", "rendah", "terendah"],
    "close": ["close", "c", "tutup", "penutupan", "adj close", "price", "terakhir"],
    "date": ["date", "time", "datetime", "timestamp", "tanggal", "waktu", "<date>"],
}

def load(path):
    sep = None
    df = pd.read_csv(path, sep=sep, engine="python")
    cols = {c: c.strip().lower().strip("<>") for c in df.columns}
    df = df.rename(columns=cols)
    out = {}
    for key, names in ALIAS.items():
        for n in names:
            n = n.strip("<>")
            if n in df.columns:
                out[key] = df[n]; break
    for k in ["open", "high", "low", "close"]:
        if k not in out:
            sys.exit(f"Kolom '{k}' tidak ditemukan. Kolom tersedia: {list(df.columns)}")
        out[k] = pd.to_numeric(out[k].astype(str).str.replace(",", "", regex=False), errors="coerce")
    d = pd.DataFrame(out).dropna(subset=["open", "high", "low", "close"]).reset_index(drop=True)
    if "date" not in d: d["date"] = d.index.astype(str)
    # urutkan lama -> baru bila tanggal bisa dibaca
    try:
        t = pd.to_datetime(d["date"], errors="coerce", dayfirst=False)
        if t.notna().mean() > 0.9:
            d["date"] = t; d = d.sort_values("date").reset_index(drop=True)
    except Exception:
        pass
    return d

def indicators(d):
    d["ema20"] = d.close.ewm(span=20, adjust=False).mean()
    d["ema50"] = d.close.ewm(span=50, adjust=False).mean()
    pc = d.close.shift()
    tr = pd.concat([d.high - d.low, (d.high - pc).abs(), (d.low - pc).abs()], axis=1).max(axis=1)
    d["atr"] = tr.ewm(alpha=1/14, adjust=False).mean()
    delta = d.close.diff()
    up = delta.clip(lower=0).ewm(alpha=1/14, adjust=False).mean()
    dn = (-delta.clip(upper=0)).ewm(alpha=1/14, adjust=False).mean()
    d["rsi"] = 100 - 100 / (1 + up / dn.replace(0, np.nan))
    d["swing_low"] = d.low.rolling(20).min()
    d["swing_high"] = d.high.rolling(20).max()
    d["trend"] = np.where((d.close > d.ema50) & (d.ema20 > d.ema50), "NAIK",
                  np.where((d.close < d.ema50) & (d.ema20 < d.ema50), "TURUN", "SIDEWAYS"))
    return d

def patterns(d):
    o, h, l, c = d.open, d.high, d.low, d.close
    body = (c - o).abs(); rng = (h - l).replace(0, np.nan)
    upper = h - pd.concat([o, c], axis=1).max(axis=1)
    lower = pd.concat([o, c], axis=1).min(axis=1) - l
    bull, bear = c > o, c < o
    o1, c1, h1, l1, b1 = o.shift(1), c.shift(1), h.shift(1), l.shift(1), body.shift(1)
    o2, c2, b2 = o.shift(2), c.shift(2), body.shift(2)
    avgb = body.rolling(10).mean()
    downtrend_prev = c1 < d.ema20.shift(1)
    uptrend_prev = c1 > d.ema20.shift(1)
    small = body <= 0.35 * rng
    P = {}
    # (arah, bobot)
    P["Hammer"] = (small & (lower >= 2 * body) & (upper <= 0.3 * rng) & downtrend_prev, "BUY", 2)
    P["Inverted Hammer"] = (small & (upper >= 2 * body) & (lower <= 0.3 * rng) & downtrend_prev, "BUY", 1)
    P["Hanging Man"] = (small & (lower >= 2 * body) & (upper <= 0.3 * rng) & uptrend_prev, "SELL", 1)
    P["Shooting Star"] = (small & (upper >= 2 * body) & (lower <= 0.3 * rng) & uptrend_prev, "SELL", 2)
    P["Bullish Engulfing"] = (bull & (c1 < o1) & (c >= o1) & (o <= c1) & (body > b1), "BUY", 3)
    P["Bearish Engulfing"] = (bear & (c1 > o1) & (c <= o1) & (o >= c1) & (body > b1), "SELL", 3)
    P["Piercing Line"] = (bull & (c1 < o1) & (o < c1) & (c > (o1 + c1) / 2) & (c < o1), "BUY", 2)
    P["Dark Cloud Cover"] = (bear & (c1 > o1) & (o > c1) & (c < (o1 + c1) / 2) & (c > o1), "SELL", 2)
    P["Bullish Harami"] = (bull & (c1 < o1) & (b1 > avgb) & (o > c1) & (c < o1), "BUY", 1)
    P["Bearish Harami"] = (bear & (c1 > o1) & (b1 > avgb) & (o < c1) & (c > o1), "SELL", 1)
    star_mid = b1 <= 0.3 * b2
    P["Morning Star"] = ((c2 < o2) & (b2 > avgb) & star_mid & bull & (c > (o2 + c2) / 2), "BUY", 3)
    P["Evening Star"] = ((c2 > o2) & (b2 > avgb) & star_mid & bear & (c < (o2 + c2) / 2), "SELL", 3)
    P["Three White Soldiers"] = (bull & (c1 > o1) & (c2 > o2) & (c > c1) & (c1 > c2) & (body > 0.5 * avgb) & (b1 > 0.5 * avgb), "BUY", 2)
    P["Three Black Crows"] = (bear & (c1 < o1) & (c2 < o2) & (c < c1) & (c1 < c2) & (body > 0.5 * avgb) & (b1 > 0.5 * avgb), "SELL", 2)
    P["Bullish Marubozu"] = (bull & (body >= 0.9 * rng) & (body > 1.5 * avgb), "BUY", 1)
    P["Bearish Marubozu"] = (bear & (body >= 0.9 * rng) & (body > 1.5 * avgb), "SELL", 1)
    P["Doji"] = ((body <= 0.1 * rng), "NETRAL", 0)
    return P

def signals(d, P, rr1, rr2, atr_sl, min_score):
    rows = []
    for i in range(len(d)):
        found = [(n, a, w) for n, (m, a, w) in P.items() if bool(m.iloc[i]) if not pd.isna(m.iloc[i])]
        if not found: continue
        buy = sum(w for _, a, w in found if a == "BUY"); sell = sum(w for _, a, w in found if a == "SELL")
        r = d.iloc[i]
        if pd.isna(r.atr) or pd.isna(r.swing_low): continue
        side = "BUY" if buy > sell else "SELL" if sell > buy else None
        score = max(buy, sell)
        if side is None:
            rows.append(dict(i=i, side="WAIT", score=0, pats=", ".join(n for n, _, _ in found))); continue
        # konfirmasi tren & RSI
        if side == "BUY":
            if r.trend == "NAIK": score += 1
            if r.trend == "TURUN" and r.close - r.swing_low <= 1.0 * r.atr: score += 1   # pantulan di support
            if r.rsi < 35: score += 1
            if r.rsi > 70: score -= 2
        else:
            if r.trend == "TURUN": score += 1
            if r.trend == "NAIK" and r.swing_high - r.close <= 1.0 * r.atr: score += 1  # tolakan di resistance
            if r.rsi > 65: score += 1
            if r.rsi < 30: score -= 2
        pats = ", ".join(n for n, a, _ in found)
        if score < min_score:
            rows.append(dict(i=i, side="WAIT", score=score, pats=pats, hint=side)); continue
        entry = r.close
        if side == "BUY":
            lo = min(d.low.iloc[max(0, i - 2):i + 1].min(), r.low)
            sl = lo - atr_sl * r.atr
            risk = entry - sl; tp1 = entry + rr1 * risk; tp2 = entry + rr2 * risk
        else:
            hi = max(d.high.iloc[max(0, i - 2):i + 1].max(), r.high)
            sl = hi + atr_sl * r.atr
            risk = sl - entry; tp1 = entry - rr1 * risk; tp2 = entry - rr2 * risk
        rows.append(dict(i=i, side=side, score=score, pats=pats, entry=entry, sl=sl, tp1=tp1, tp2=tp2, risk=risk))
    return rows

def backtest(d, rows, horizon=20):
    res = []
    for s in rows:
        if s["side"] not in ("BUY", "SELL") or s["i"] + 1 >= len(d): continue
        fut = d.iloc[s["i"] + 1: s["i"] + 1 + horizon]; out = "OPEN"
        for _, f in fut.iterrows():
            if s["side"] == "BUY":
                if f.low <= s["sl"]: out = "SL"; break
                if f.high >= s["tp1"]: out = "TP1"; break
            else:
                if f.high >= s["sl"]: out = "SL"; break
                if f.low <= s["tp1"]: out = "TP1"; break
        if out == "OPEN" and len(fut) < horizon: continue  # belum cukup data
        res.append(out)
    return res

def fmt(x):
    if x is None or pd.isna(x): return "-"
    return f"{x:,.2f}" if abs(x) >= 1 else f"{x:.6f}"

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("csv"); ap.add_argument("--rr1", type=float, default=1.5)
    ap.add_argument("--rr2", type=float, default=2.5); ap.add_argument("--atr-sl", type=float, default=0.5)
    ap.add_argument("--min-score", type=int, default=3); ap.add_argument("--last", type=int, default=5)
    a = ap.parse_args()
    d = indicators(load(a.csv))
    if len(d) < 60: print(f"⚠ Data hanya {len(d)} candle; minimal 60 disarankan (ideal 200+).")
    rows = signals(d, patterns(d), a.rr1, a.rr2, a.atr_sl, a.min_score)
    r = d.iloc[-1]
    print(f"## Kondisi terakhir ({r.date})")
    print(f"Close {fmt(r.close)} | Tren {r.trend} | EMA20 {fmt(r.ema20)} | EMA50 {fmt(r.ema50)} | RSI {r.rsi:.1f} | ATR {fmt(r.atr)}")
    print(f"Support (low 20 candle) {fmt(r.swing_low)} | Resistance (high 20 candle) {fmt(r.swing_high)}\n")
    last_i = len(d) - 1
    cur = [s for s in rows if s["i"] == last_i]
    print("## Sinyal candle terakhir")
    if not cur: print("Tidak ada pola pada candle terakhir → WAIT (tunggu setup).\n")
    else:
        s = cur[0]
        if s["side"] == "WAIT":
            print(f"Pola: {s['pats']} | Skor {s['score']} < {a.min_score} → WAIT" + (f" (condong {s.get('hint')}, belum terkonfirmasi)" if s.get('hint') else "") + "\n")
        else:
            print(f"**{s['side']}** | Pola: {s['pats']} | Skor {s['score']}")
            print(f"Entry {fmt(s['entry'])} | Stop Loss {fmt(s['sl'])} | TP1 {fmt(s['tp1'])} (RR 1:{a.rr1}) | TP2 {fmt(s['tp2'])} (RR 1:{a.rr2})")
            print("Saran eksekusi: pasang SL sejak awal, ambil sebagian di TP1 lalu geser SL ke entry.\n")
    print(f"## {a.last} sinyal BUY/SELL terakhir")
    act = [s for s in rows if s["side"] in ("BUY", "SELL")][-a.last:]
    if act:
        print("| Tanggal | Arah | Pola | Entry | SL | TP1 | TP2 |\n|---|---|---|---|---|---|---|")
        for s in act:
            print(f"| {d.date.iloc[s['i']]} | {s['side']} | {s['pats']} | {fmt(s['entry'])} | {fmt(s['sl'])} | {fmt(s['tp1'])} | {fmt(s['tp2'])} |")
    else: print("Belum ada sinyal.")
    bt = backtest(d, rows)
    print("\n## Backtest sinyal di data ini (TP1 vs SL, maks 20 candle)")
    if bt:
        w = bt.count("TP1"); l = bt.count("SL"); o = bt.count("OPEN"); n = len(bt)
        exp = (w * a.rr1 - l) / n
        print(f"Total {n} | Kena TP1 {w} ({w/n:.0%}) | Kena SL {l} ({l/n:.0%}) | Tidak kena keduanya {o}")
        print(f"Ekspektasi ≈ {exp:+.2f}R per trade (R = jarak entry–SL). Negatif = setup ini rugi di data ini.")
        print(f"Win rate impas untuk RR 1:{a.rr1} = {1/(1+a.rr1):.0%}.")
    else: print("Belum cukup sinyal untuk backtest.")
    print("\n_Sinyal berbasis aturan teknikal, bukan prediksi pasti dan bukan saran investasi._")

if __name__ == "__main__":
    main()
