import streamlit as st
import yfinance as yf
import pandas as pd
import plotly.graph_objects as go
import plotly.express as px
from textblob import TextBlob

# --- 設定頁面 ---
st.set_page_config(page_title="AI 股市戰情室 (雲端版)", layout="wide")
st.title("🛡️ AI 全能操盤手：永久雲端版")

# --- 資料庫 ---
SECTORS = {
    "🔥 半導體": ["2330.TW", "2454.TW", "3711.TW", "3034.TW", "2303.TW"],
    "🤖 AI 伺服器": ["3231.TW", "2382.TW", "6669.TW", "2356.TW", "2376.TW", "2317.TW"],
    "🚢 航運王": ["2603.TW", "2609.TW", "2615.TW", "2637.TW"],
    "⚡ 重電綠能": ["1519.TW", "1503.TW", "1513.TW", "1609.TW", "1514.TW"],
    "💰 金融護盤": ["2881.TW", "2882.TW", "2891.TW", "5880.TW", "2886.TW"]
}

# --- 核心函數 ---
@st.cache_data(ttl=300) # 加上快取機制，避免頻繁抓資料被擋
def get_stock_history(ticker, period):
    try:
        return yf.Ticker(ticker).history(period=period)
    except:
        return pd.DataFrame()

def get_news_sentiment(ticker):
    try:
        stock = yf.Ticker(ticker)
        news = stock.news
        score = 0
        details = []
        if news:
            for n in news[:5]:
                title = n.get('title', '')
                link = n.get('link', '')
                blob = TextBlob(title)
                pol = blob.sentiment.polarity
                score += pol
                tag = "🟢" if pol > 0 else ("🔴" if pol < 0 else "⚪")
                details.append(f"{tag} [{title}]({link})")
        
        final_tag = "利多偏強" if score > 0.1 else ("利空偏弱" if score < -0.1 else "中性看待")
        color = "green" if score > 0.1 else ("red" if score < -0.1 else "gray")
        return final_tag, color, details
    except:
        return "分析暫停", "gray", []

def trade_diagnosis(df, entry_price, mode):
    curr = df['Close'].iloc[-1]
    if "短線" in mode:
        support = df['Close'].rolling(10).mean().iloc[-1]
        support_name = "10日線"
        hard_stop_pct = 0.95
    else:
        support = df['Close'].rolling(60).mean().iloc[-1]
        support_name = "季線"
        hard_stop_pct = 0.90
        
    hard_stop_price = entry_price * hard_stop_pct if entry_price > 0 else 0
    final_stop = max(support, hard_stop_price)
    
    if entry_price > 0:
        pnl = (curr - entry_price) / entry_price * 100
        status = "獲利中 🎉" if pnl > 0 else "虧損中 ⚠️"
        if curr < final_stop:
            advice = f"🚨 **危險**：跌破防守價 {final_stop:.2f} ({support_name})，建議停損！"
            bg_color = "red"
        else:
            advice = f"✅ **安好**：防守價 **{final_stop:.2f}**，不破續抱。"
            bg_color = "green"
        return status, pnl, final_stop, advice, bg_color
    else:
        return "空手", 0, support, "目前空手，觀察支撐。", "gray"

# --- 介面 ---
tab1, tab2, tab3 = st.tabs(["🔍 個股診斷", "📡 族群雷達", "🎯 AI 選股"])

with tab1:
    st.header("個股全方位分析")
    c1, c3 = st.columns([1, 1])
    ticker = c1.text_input("代號", value="2330.TW")
    entry_price = c3.number_input("成本 (0為空手)", value=0.0, step=0.1)
    mode = st.radio("風格", ("🚀 短線 (10MA)", "🐢 波段 (60MA)"), horizontal=True)
    
    if st.button("診斷"):
        df = get_stock_history(ticker, "1y")
        if not df.empty:
            curr = df['Close'].iloc[-1]
            status, pnl, stop_price, advice, color = trade_diagnosis(df, entry_price, mode)
            news_tag, news_color, news_list = get_news_sentiment(ticker)
            
            m1, m2, m3, m4 = st.columns(4)
            m1.metric("股價", f"{curr:.2f}")
            m2.metric("損益", status, f"{pnl:.2f}%" if entry_price>0 else None)
            m3.metric("情緒", news_tag)
            m4.metric("防守價", f"{stop_price:.2f}")
            
            if color == "red": st.error(advice)
            else: st.success(advice)
            
            fig = go.Figure()
            fig.add_trace(go.Candlestick(x=df.index, open=df['Open'], high=df['High'], low=df['Low'], close=df['Close']))
            fig.add_trace(go.Scatter(x=df.index, y=df['Close'].rolling(10).mean(), name='10MA', line=dict(color='cyan')))
            fig.add_trace(go.Scatter(x=df.index, y=df['Close'].rolling(60).mean(), name='60MA', line=dict(color='blue')))
            if entry_price > 0: fig.add_hline(y=stop_price, line_color="red", line_dash="solid")
            st.plotly_chart(fig, use_container_width=True)
            with st.expander("新聞詳情"):
                for n in news_list: st.write(n)

with tab2:
    st.header("族群資金流向")
    if st.button("掃描市場"):
        results = []
        for name, tickers in SECTORS.items():
            for t in tickers:
                d = get_stock_history(t, "1mo")
                if not d.empty:
                    pct = (d['Close'].iloc[-1] - d['Close'].iloc[-5]) / d['Close'].iloc[-5] * 100
                    results.append({"族群": name.split(" ")[1], "5日漲幅(%)": pct, "最新價": d['Close'].iloc[-1]})
        df_s = pd.DataFrame(results)
        fig = px.bar(df_s.groupby("族群")['5日漲幅(%)'].mean().reset_index(), x='族群', y='5日漲幅(%)', color='5日漲幅(%)', color_continuous_scale='RdYlGn_r')
        st.plotly_chart(fig, use_container_width=True)

with tab3:
    st.header("AI 自動選股")
    if st.button("開始篩選"):
        st.info("AI 分析中...")
        picks = []
        all_t = [t for s in SECTORS.values() for t in s]
        for t in all_t:
            d = get_stock_history(t, "3mo")
            if not d.empty and len(d)>20:
                curr = d['Close'].iloc[-1]
                ma5 = d['Close'].rolling(5).mean().iloc[-1]
                rsi = 100 - (100 / (1 + (d['Close'].diff().where(lambda x: x>0,0).rolling(14).mean() / (-d['Close'].diff().where(lambda x: x<0,0).rolling(14).mean())))).iloc[-1]
                if curr > d['Close'].rolling(60).mean().iloc[-1] and curr > ma5 and rsi < 75:
                    picks.append({"代號": t, "策略": "🚀 順風車", "現價": curr, "RSI": rsi})
        if picks: st.dataframe(pd.DataFrame(picks).style.format({'現價':'{:.2f}', 'RSI':'{:.1f}'}), use_container_width=True)
        else: st.warning("無符合標的")
