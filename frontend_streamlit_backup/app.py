import streamlit as st
import requests
import json
import pandas as pd
import time
import os

API_BASE_URL = os.environ.get("API_BASE_URL", "http://localhost:8000")

st.set_page_config(
    page_title="FinStack AI - Indian Stock Analyst",
    page_icon="📊",
    layout="wide",
    initial_sidebar_state="expanded"
)

# Custom Premium Styling
st.markdown("""
<style>
    .main {
        background-color: #0f1116;
        color: #e2e8f0;
    }
    .stAppHeader {
        background-color: #0f1116;
    }
    .metric-card {
        background-color: #1e222b;
        border-radius: 8px;
        padding: 15px;
        border: 1px solid #2e3440;
        margin-bottom: 10px;
    }
    .metric-title {
        font-size: 0.85rem;
        color: #8892b0;
        text-transform: uppercase;
        letter-spacing: 0.5px;
    }
    .metric-value {
        font-size: 1.5rem;
        font-weight: bold;
        color: #64ffda;
    }
    .section-header {
        border-left: 4px solid #64ffda;
        padding-left: 10px;
        margin-top: 20px;
        margin-bottom: 15px;
        font-size: 1.25rem;
        font-weight: bold;
    }
    .synthesis-card {
        background-color: #1a1f29;
        border: 1px dashed #64ffda;
        border-radius: 8px;
        padding: 20px;
        margin-bottom: 20px;
    }
</style>
""", unsafe_allow_html=True)

st.title("📊 FinStack AI")
st.subheader("Multi-Agent Financial Analyst for Indian Listed Companies")

# Sidebar settings
st.sidebar.header("Settings")
force_refresh = st.sidebar.checkbox("Force Cache Refresh", value=False, help="Bypasses cache and performs active scraping/API queries.")

# Initialize state variables
if "resolved_ticker" not in st.session_state:
    st.session_state.resolved_ticker = None
if "disambiguation_candidates" not in st.session_state:
    st.session_state.disambiguation_candidates = None
if "current_query" not in st.session_state:
    st.session_state.current_query = None

# Search box
query_input = st.text_input("Search for a company (e.g. TCS, HDFC Bank, Reliance, Tata):", key="search_query")

# Resolve Query on button press or enter
if query_input and query_input != st.session_state.current_query:
    st.session_state.current_query = query_input
    with st.spinner("Resolving symbol..."):
        try:
            res = requests.post(f"{API_BASE_URL}/resolve", json={"query": query_input})
            if res.status_code == 200:
                data = res.json()
                st.session_state.resolved_ticker = data.get("resolved_ticker")
                st.session_state.disambiguation_candidates = data.get("disambiguation_candidates")
            else:
                st.error("Failed resolving company query.")
                st.session_state.resolved_ticker = None
                st.session_state.disambiguation_candidates = None
        except Exception as e:
            st.error(f"Cannot connect to backend API: {e}")

# Disambiguation selection
if st.session_state.disambiguation_candidates:
    st.warning("Ambiguous name detected! Please select one of the following:")
    selected_candidate = st.selectbox(
        "Select correct company:",
        st.session_state.disambiguation_candidates
    )
    if st.button("Confirm Ticker Selection"):
        st.session_state.resolved_ticker = selected_candidate
        st.session_state.disambiguation_candidates = None

# If ticker is resolved, start streaming analysis
if st.session_state.resolved_ticker:
    symbol = st.session_state.resolved_ticker
    st.info(f"Analyzing resolved symbol: **{symbol}**")
    
    if st.button("Run Multi-Agent Analysis"):
        # Section Placeholders
        st.markdown("<div class='section-header'>Analysis Progress</div>", unsafe_allow_html=True)
        
        status_md = st.empty()
        status_md.info("Connecting to agent swarm stream...")
        
        # Incremental Display Containers
        market_placeholder = st.empty()
        fundamentals_placeholder = st.empty()
        technical_placeholder = st.empty()
        news_placeholder = st.empty()
        synthesis_placeholder = st.empty()
        
        # Initialize dictionary to collect incremental data
        data_store = {
            "market_data": None,
            "fundamentals": None,
            "technical": None,
            "news": None,
            "synthesis": None
        }
        
        # Start POST analyze stream
        try:
            response = requests.post(
                f"{API_BASE_URL}/analyze?stream=true",
                json={"query": symbol, "force_refresh": force_refresh},
                stream=True
            )
            
            if response.status_code == 200:
                for line in response.iter_lines():
                    if line:
                        decoded_line = line.decode('utf-8')
                        if decoded_line.startswith("data: "):
                            event_str = decoded_line[6:]
                            event_data = json.loads(event_str)
                            
                            # Stream can yield errors from backend
                            if "error" in event_data:
                                st.error(f"Stream error: {event_data['error']}")
                                break
                                
                            # Check updates from node keys
                            for node_key, update_val in event_data.items():
                                if node_key == "market_data":
                                    data_store["market_data"] = update_val.get("market_data")
                                    status_md.info("Market data resolved! Calculating technical indicators next...")
                                    
                                    # Render Market Data immediately
                                    md = data_store["market_data"]
                                    with market_placeholder.container():
                                        st.markdown("<div class='section-header'>Market Data</div>", unsafe_allow_html=True)
                                        c1, c2, c3, c4 = st.columns(4)
                                        with c1:
                                            st.markdown(f"<div class='metric-card'><div class='metric-title'>Current Price</div><div class='metric-value'>₹{md['current_price']}</div></div>", unsafe_allow_html=True)
                                        with c2:
                                            st.markdown(f"<div class='metric-card'><div class='metric-title'>Daily Change</div><div class='metric-value'>{md['day_change_percent']:.2f}%</div></div>", unsafe_allow_html=True)
                                        with c3:
                                            st.markdown(f"<div class='metric-card'><div class='metric-title'>52-Week High</div><div class='metric-value'>₹{md['fifty_two_week_high']}</div></div>", unsafe_allow_html=True)
                                        with c4:
                                            st.markdown(f"<div class='metric-card'><div class='metric-title'>52-Week Low</div><div class='metric-value'>₹{md['fifty_two_week_low']}</div></div>", unsafe_allow_html=True)
                                            
                                        # Parse and render history chart
                                        history_list = md.get("history", [])
                                        if history_list:
                                            df_hist = pd.DataFrame(history_list)
                                            df_hist["date"] = pd.to_datetime(df_hist["date"])
                                            df_hist.set_index("date", inplace=True)
                                            st.line_chart(df_hist["close"], use_container_width=True)
                                            
                                elif node_key == "fundamentals":
                                    data_store["fundamentals"] = update_val.get("fundamentals")
                                    status_md.info("Fundamentals scraped successfully! Processing details...")
                                    
                                    # Render Fundamentals
                                    fnd = data_store["fundamentals"]
                                    if fnd:
                                        with fundamentals_placeholder.container():
                                            st.markdown("<div class='section-header'>Company Fundamentals</div>", unsafe_allow_html=True)
                                            col1, col2 = st.columns(2)
                                            with col1:
                                                st.write(f"**P/E Ratio:** {fnd['pe']}")
                                                st.write(f"**P/B Ratio:** {fnd['pb']}")
                                                st.write(f"**ROE:** {fnd['roe']}%")
                                                st.write(f"**ROCE:** {fnd['roce']}%")
                                                st.write(f"**Debt-to-Equity:** {fnd['debt_to_equity']}")
                                            with col2:
                                                st.write(f"**Current Ratio:** {fnd['current_ratio']}")
                                                st.write(f"**Dividend Yield:** {fnd['dividend_yield']}%")
                                                st.write(f"**YoY Sales Growth:** {fnd['sales_growth_yoy']}%")
                                                st.write(f"**YoY Profit Growth:** {fnd['profit_growth_yoy']}%")
                                                st.write(f"**Promoter Holding:** {fnd['promoter_holding']}%")
                                                
                                            # Render quarterly results
                                            st.subheader("Latest Quarterly Performance")
                                            df_q = pd.DataFrame(fnd.get("quarterly_results", []))
                                            if not df_q.empty:
                                                df_q.columns = ["Quarter", "Revenue (Cr)", "Net Profit (Cr)", "OPM %"]
                                                st.dataframe(df_q, use_container_width=True)
                                                
                                elif node_key == "technical":
                                    data_store["technical"] = update_val.get("technical")
                                    status_md.info("Technical indicators calculated!")
                                    
                                    # Render Technicals
                                    tech = data_store["technical"]
                                    if tech:
                                        with technical_placeholder.container():
                                            st.markdown("<div class='section-header'>Technical Analysis Indicators</div>", unsafe_allow_html=True)
                                            t1, t2, t3 = st.columns(3)
                                            with t1:
                                                st.markdown(f"<div class='metric-card'><div class='metric-title'>RSI (14)</div><div class='metric-value'>{tech['rsi']['value']:.2f}</div><div>Bias: {tech['rsi']['signal']}</div></div>", unsafe_allow_html=True)
                                            with t2:
                                                st.markdown(f"<div class='metric-card'><div class='metric-title'>Moving Averages</div><div class='metric-value'>{tech['sma']['signal_label']}</div><div>50SMA: ₹{tech['sma']['sma_50']:.1f}<br>200SMA: ₹{tech['sma']['sma_200']:.1f}</div></div>", unsafe_allow_html=True)
                                            with t3:
                                                st.markdown(f"<div class='metric-card'><div class='metric-title'>Bollinger Bands</div><div class='metric-value'>{tech['bollinger_bands']['signal_label']}</div><div>Lower: ₹{tech['bollinger_bands']['lower']:.1f}<br>Upper: ₹{tech['bollinger_bands']['upper']:.1f}</div></div>", unsafe_allow_html=True)
                                                
                                elif node_key == "news":
                                    data_store["news"] = update_val.get("news")
                                    status_md.info("Recent news and sentiment parsed!")
                                    
                                    # Render News
                                    nws = data_store["news"]
                                    if nws:
                                        with news_placeholder.container():
                                            st.markdown("<div class='section-header'>News & Sentiment Aggregation</div>", unsafe_allow_html=True)
                                            st.write(f"**Overall News Sentiment:** {nws['overall_sentiment'].upper()}")
                                            st.write(f"*Reasoning:* {nws['reasoning']}")
                                            
                                            with st.expander("Show Latest News Articles"):
                                                for art in nws.get("articles", []):
                                                    st.write(f"**[{art['headline']}]({art['url']})** ({art['source']})")
                                                    st.write(f"*{art['summary']}*")
                                                    st.markdown("---")
                                                    
                                elif node_key == "synthesis":
                                    data_store["synthesis"] = update_val.get("synthesis")
                                    status_md.success("Multi-agent analysis completed successfully!")
                                    
                                    # Render Synthesis
                                    syn = data_store["synthesis"]
                                    if syn:
                                        with synthesis_placeholder.container():
                                            st.markdown("<div class='synthesis-card'>", unsafe_allow_html=True)
                                            st.markdown("<h3>🎯 Executive Research Summary</h3>", unsafe_allow_html=True)
                                            st.write(syn["executive_summary"])
                                            
                                            st.markdown("<h4>Key Highlights & Points to Note</h4>", unsafe_allow_html=True)
                                            for pt in syn.get("points_to_note", []):
                                                st.markdown(f"- {pt}")
                                                
                                            st.markdown("<h4>Neutral Data Readouts</h4>", unsafe_allow_html=True)
                                            col_t1, col_t2 = st.columns(2)
                                            with col_t1:
                                                st.write(f"**Technical indicators read:** {syn['technical_read']}")
                                            with col_t2:
                                                st.write(f"**News/Sentiment read:** {syn['news_sentiment_summary']}")
                                                
                                            st.markdown("</div>", unsafe_allow_html=True)
            else:
                st.error("Failed contacting SSE stream.")
        except Exception as ex:
            st.error(f"Streaming request failed: {ex}")
            
    # Q&A Box
    st.markdown("<div class='section-header'>Corporate Filings RAG Q&A</div>", unsafe_allow_html=True)
    st.write("Ask questions grounded in uploaded company filings (Annual Reports, Concalls, Presentations).")
    
    # Simple File Ingest layout
    uploaded_file = st.file_uploader("Upload a filing (PDF only):", type=["pdf"])
    doc_type = st.selectbox("Select document type:", ["annual_report", "concall", "investor_presentation"])
    
    if uploaded_file and st.button("Ingest Uploaded Filing"):
        with st.spinner("Parsing and indexing PDF..."):
            try:
                files = {"file": (uploaded_file.name, uploaded_file.getvalue(), "application/pdf")}
                data_form = {"doc_type": doc_type}
                res = requests.post(f"{API_BASE_URL}/filings/{symbol}/ingest", files=files, data=data_form)
                if res.status_code == 200:
                    st.success(f"Successfully ingested filing: {res.json()['message']}")
                else:
                    st.error("Ingestion failed.")
            except Exception as e:
                st.error(f"Error during ingestion: {e}")
                
    # Ask Q&A
    user_question = st.text_input("Ask a question about this company's filings:")
    if user_question and st.button("Ask Q&A Agent"):
        with st.spinner("Searching vector index and drafting grounded answer..."):
            try:
                res = requests.post(f"{API_BASE_URL}/filings/{symbol}/ask", json={"question": user_question})
                if res.status_code == 200:
                    ans_data = res.json()
                    st.markdown("### Answer")
                    st.write(ans_data["answer"])
                    
                    st.markdown("#### Citations / Sources")
                    for cit in ans_data.get("citations", []):
                        st.markdown(f"- **{cit['document_name']}** (Page {cit['page_number']})")
                else:
                    st.error("RAG retrieval failed.")
            except Exception as e:
                st.error(f"Error querying filings Q&A: {e}")
