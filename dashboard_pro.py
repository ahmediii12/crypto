# professional_scanner_v9_ultimate.py
import streamlit as st
import pandas as pd
import ccxt
import time
from datetime import datetime
from concurrent.futures import ThreadPoolExecutor, as_completed

# ----------------- 1. ENTERPRISE PAGE CONFIG -----------------
st.set_page_config(
    page_title="PRO TRADING TERMINAL v9",
    layout="wide",
    initial_sidebar_state="expanded",
    page_icon="🦅"
)

# Custom CSS for Professional Look
st.markdown("""
    <style>
        .stMetric {
            background-color: #0E1117;
            border: 1px solid #262730;
            padding: 10px;
            border-radius: 5px;
        }
        div[data-testid="stDataFrame"] {
            font-family: 'IBM Plex Mono', monospace;
        }
    </style>
""", unsafe_allow_html=True)

st.title("🦅 ULTIMATE TRADING TERMINAL (God Mode + Enterprise)")
st.markdown("##### ⚡ Money Flow • Liquidity Zones • Risk Calc • MTF Matrix")
st.divider()

# ----------------- 2. SIDEBAR CONFIGURATION -----------------
with st.sidebar:
    st.header("⚙️ Scanner Settings")
    
    with st.expander("📊 Strategy Parameters", expanded=True):
        ema_period = st.slider("Trend EMA Period", 50, 200, 200)
        rsi_period = 14
        lookback_candles = 500
        timeframe = st.selectbox("Primary Timeframe", ["15m", "1h", "4h", "1d"], index=1)

    with st.expander("🎯 Risk Management", expanded=True):
        risk_reward = st.slider("Risk : Reward Ratio", 1.0, 5.0, 2.0)
        atr_mult = st.slider("ATR Multiplier (SL)", 1.0, 3.0, 1.5)

    with st.expander("🔎 Scan Settings", expanded=True):
        coin_limit = st.slider("Max Coins to Scan", 10, 100, 30)
        min_vol_m = st.slider("Min Volume ($M)", 1, 500, 10)
    
    st.markdown("---")
    run_btn = st.button("🚀 INITIATE ULTIMATE SCAN", use_container_width=True)
    st.caption(f"System Ready • v9.0 • {datetime.now().strftime('%H:%M')}")

# ----------------- 3. EXCHANGE CONNECTION -----------------
@st.cache_resource
def init_exchange():
    return ccxt.binance({
        'enableRateLimit': True,
        'options': {'defaultType': 'spot'}
    })

exchange = init_exchange()

# ----------------- 4. PROFESSIONAL ANALYTICS MODULES -----------------

def fetch_market_sentiment():
    """Fetches BTC & ETH status for Top Dashboard"""
    try:
        tickers = exchange.fetch_tickers(['BTC/USDT', 'ETH/USDT'])
        return tickers
    except:
        return None

def calculate_technical_indicators(df):
    """Calculates EMA, RSI, ATR, Money Flow, Liquidity"""
    try:
        # --- STANDARD INDICATORS ---
        df['ema'] = df['c'].ewm(span=ema_period, adjust=False).mean()
        
        delta = df['c'].diff()
        gain = (delta.where(delta > 0, 0)).rolling(window=rsi_period).mean()
        loss = (-delta.where(delta < 0, 0)).rolling(window=rsi_period).mean()
        rs = gain / (loss + 1e-9)
        df['rsi'] = 100 - (100 / (1 + rs))
        
        df['tr0'] = abs(df['h'] - df['l'])
        df['tr1'] = abs(df['h'] - df['c'].shift())
        df['tr2'] = abs(df['l'] - df['c'].shift())
        tr = df[['tr0', 'tr1', 'tr2']].max(axis=1)
        df['atr'] = tr.rolling(window=14).mean()

        # --- GOD MODE: MONEY FLOW ---
        # Logic: Agar close > open hai to Volume * Price add karo, warna minus karo
        df['mf_raw'] = df.apply(lambda x: x['v'] * x['c'] if x['c'] > x['o'] else -x['v'] * x['c'], axis=1)
        # Last 5 candles ka total flow calculation
        net_flow_val = df['mf_raw'].iloc[-5:].sum()

        # --- GOD MODE: LIQUIDITY ZONES (Pivots) ---
        last = df.iloc[-2]
        P = (last['h'] + last['l'] + last['c']) / 3
        r1 = (2 * P) - last['l'] # Resistance Liquidity
        s1 = (2 * P) - last['h'] # Support Liquidity
        
        return df, net_flow_val, s1, r1
    except Exception:
        return None, 0, 0, 0

def get_trend_status(symbol, tf):
    """Quickly checks trend on other timeframes (MTF Logic)"""
    try:
        bars = exchange.fetch_ohlcv(symbol, tf, limit=210)
        if not bars: return "⚪"
        df = pd.DataFrame(bars, columns=['t', 'o', 'h', 'l', 'c', 'v'])
        ema = df['c'].ewm(span=ema_period, adjust=False).mean().iloc[-2]
        price = df['c'].iloc[-2]
        return "🟢 UP" if price > ema else "🔴 DOWN"
    except:
        return "⚪ N/A"

def analyze_asset(symbol):
    """Main Analysis Function - The Brain"""
    try:
        # Fetch Data
        bars = exchange.fetch_ohlcv(symbol, timeframe, limit=lookback_candles)
        if not bars or len(bars) < 200: return None
        
        df = pd.DataFrame(bars, columns=['t', 'o', 'h', 'l', 'c', 'v'])
        
        # Calculate Indicators + God Mode Metrics
        df, net_flow, liq_supp, liq_res = calculate_technical_indicators(df)
        
        if df is None: return None
        
        # --- CONFIRMED CANDLE LOGIC (Index -2) ---
        curr = df.iloc[-2]
        prev = df.iloc[-3]
        
        price = curr['c']
        atr = curr['atr']
        
        # Signal Generation
        signal = "NEUTRAL"
        reason = "---"
        
        # TREND LOGIC
        is_uptrend = price > curr['ema']
        
        # Money Flow formatting (Millions)
        flow_str = f"${net_flow/1_000_000:.2f}M"
        is_inflow = net_flow > 0
        
        if is_uptrend:
            if curr['rsi'] > 50 and prev['rsi'] <= 50:
                signal = "BUY"
                reason = "Breakout + RSI Cross"
            elif curr['rsi'] < 40 and is_inflow: # Dip buy with Money Inflow
                signal = "SMART BUY (Dip)"
                reason = "Uptrend + Money Inflow"
            elif curr['rsi'] < 40:
                signal = "WAIT (Dip)"
                reason = "Oversold in Uptrend"
        else:
            if curr['rsi'] < 50 and prev['rsi'] >= 50:
                signal = "SELL"
                reason = "Breakdown + RSI Cross"
            elif curr['rsi'] > 60 and not is_inflow: # Rally sell with Money Outflow
                signal = "SMART SELL (Rally)"
                reason = "Downtrend + Money Outflow"
            elif curr['rsi'] > 60:
                signal = "WAIT (Rally)"
                reason = "Overbought in Downtrend"
        
        # Risk Calculation
        sl = 0.0
        tp = 0.0
        
        if "BUY" in signal:
            sl = price - (atr * atr_mult)
            risk = price - sl
            tp = price + (risk * risk_reward)
            # Agar Liquidity Resistance pass hai to TP wahan rakho
            if liq_res > price and liq_res < tp:
                tp = liq_res 
                
        elif "SELL" in signal:
            sl = price + (atr * atr_mult)
            risk = sl - price
            tp = price - (risk * risk_reward)
            # Agar Liquidity Support pass hai to TP wahan rakho
            if liq_supp < price and liq_supp > tp:
                tp = liq_supp
            
        # MTF Confirmation
        t15 = get_trend_status(symbol, '15m')
        t1h = get_trend_status(symbol, '1h')
        t4h = get_trend_status(symbol, '4h')
        
        return {
            "Symbol": symbol,
            "Price": price,
            "Signal": signal,
            "Reason": reason,
            "Money Flow": flow_str,
            "Net Flow Val": net_flow, # For sorting
            "Liq Support": liq_supp,
            "Liq Resist": liq_res,
            "RSI": float(f"{curr['rsi']:.1f}"),
            "Stop Loss": sl if sl > 0 else None,
            "Target": tp if tp > 0 else None,
            "T-15m": t15,
            "T-1H": t1h,
            "T-4H": t4h
        }
        
    except Exception as e:
        return None

# ----------------- 5. MAIN EXECUTION ENGINE -----------------

if run_btn:
    # A. Dashboard: Market Sentiment
    sent_cols = st.columns(4)
    with sent_cols[0]: st.write("Scanning Market...")
    
    sentiment = fetch_market_sentiment()
    if sentiment:
        btc_p = sentiment['BTC/USDT']['last']
        btc_chg = sentiment['BTC/USDT']['percentage']
        eth_p = sentiment['ETH/USDT']['last']
        eth_chg = sentiment['ETH/USDT']['percentage']
        
        with sent_cols[0]: st.metric("Bitcoin (BTC)", f"${btc_p:,.0f}", f"{btc_chg:.2f}%")
        with sent_cols[1]: st.metric("Ethereum (ETH)", f"${eth_p:,.0f}", f"{eth_chg:.2f}%")
    
    start_time = time.time()
    
    # B. Fetch & Filter Coins
    try:
        with st.spinner("Fetching Market Data & filtering by volume..."):
            tickers = exchange.fetch_tickers()
            pairs = [s for s in tickers if s.endswith('/USDT')]
            sorted_pairs = sorted(pairs, key=lambda x: tickers[x]['quoteVolume'], reverse=True)
            valid_pairs = [s for s in sorted_pairs if tickers[s]['quoteVolume'] > (min_vol_m * 1_000_000)][:coin_limit]
        
        # C. Parallel Scanning
        results = []
        prog_bar = st.progress(0)
        status_text = st.empty()
        
        with ThreadPoolExecutor(max_workers=8) as executor:
            futures = {executor.submit(analyze_asset, s): s for s in valid_pairs}
            completed = 0
            
            for future in as_completed(futures):
                res = future.result()
                if res: results.append(res)
                completed += 1
                prog = completed / len(valid_pairs)
                prog_bar.progress(prog)
                status_text.text(f"Analyzing {completed}/{len(valid_pairs)} assets...")
        
        prog_bar.empty()
        status_text.empty()
        
        # D. Display Results
        if results:
            df = pd.DataFrame(results)
            elapsed = time.time() - start_time
            st.success(f"Scan Completed in {elapsed:.2f} seconds.")
            
            # Organize Data Columns
            cols = ["Symbol", "Price", "Signal", "Money Flow", "Liq Support", "Liq Resist", "Stop Loss", "Target", "T-15m", "T-1H", "T-4H"]
            
            # Final Clean DF
            df_display = df[cols].copy()
            
            # Sorting (Signals First)
            df_display['sort_key'] = df_display['Signal'].apply(lambda x: 0 if "BUY" in x or "SELL" in x else 1)
            df_display = df_display.sort_values(by=['sort_key', 'Symbol'])
            del df_display['sort_key']
            
            # TABS
            tab1, tab2 = st.tabs(["⚡ ACTIONABLE SIGNALS", "📂 MARKET OVERVIEW"])
            
            # --- TAB 1: SIGNALS ---
            with tab1:
                active_df = df_display[df_display['Signal'].str.contains("BUY|SELL")]
                if not active_df.empty:
                    st.info(f"Found {len(active_df)} Active Trades with Money Flow Logic.")
                    
                    # Formatting
                    st.dataframe(
                        active_df,
                        use_container_width=True,
                        column_config={
                            "Price": st.column_config.NumberColumn(format="$%.4f"),
                            "Stop Loss": st.column_config.NumberColumn(format="$%.4f"),
                            "Target": st.column_config.NumberColumn(format="$%.4f"),
                            "Liq Support": st.column_config.NumberColumn(format="$%.4f"),
                            "Liq Resist": st.column_config.NumberColumn(format="$%.4f"),
                        },
                        hide_index=True
                    )
                else:
                    st.warning("No confirmed signals. Market is choppy or low volume.")

            # --- TAB 2: OVERVIEW ---
            with tab2:
                st.dataframe(
                    df_display, 
                    use_container_width=True,
                    column_config={
                         "Price": st.column_config.NumberColumn(format="$%.4f"),
                         "Stop Loss": st.column_config.NumberColumn(format="$%.4f"), 
                         "Target": st.column_config.NumberColumn(format="$%.4f"),
                         "Liq Support": st.column_config.NumberColumn(format="$%.4f"),
                         "Liq Resist": st.column_config.NumberColumn(format="$%.4f"),
                    },
                    hide_index=True
                )
                
        else:
            st.error("Scan returned no data. Check API or Volume settings.")
            
    except Exception as e:
        st.error(f"Critical Error: {str(e)}")