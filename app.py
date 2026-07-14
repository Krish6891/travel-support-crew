import os
import time
import base64
import streamlit as st
from dotenv import load_dotenv
from crewai import Agent, Task, Crew, Process
from crewai.tools import tool
from duckduckgo_search import DDGS

# 1. LOAD ENVIRONMENT VARIABLES
load_dotenv()

# 2. STREAMLIT UI PAGE CONFIGURATION
st.set_page_config(page_title="Travel Assistant Dashboard", page_icon="✈️", layout="wide")

# Safe API Key Check
openai_api_key = os.environ.get("OPENAI_API_KEY")

# INITIALIZE SESSION STATE FOR SEARCH HISTORY & SOURCE CACHE
if "search_history" not in st.session_state:
    st.session_state.search_history = [
        {"query": "Best places to visit in Bali", "time": "2 mins ago"},
        {"query": "Dubai visa requirements", "time": "15 mins ago"},
        {"query": "Kerala tour packages", "time": "1 hour ago"}
    ]
if "last_sources" not in st.session_state:
    st.session_state.last_sources = []

# FUNCTION TO CONVERT LOCAL IMAGES TO BASE64 (Handles Missing Files Gracefully)
def get_base64_image(image_path):
    if os.path.exists(image_path):
        with open(image_path, "rb") as img_file:
            return base64.b64encode(img_file.read()).decode()
    return ""

bg_image_base64 = get_base64_image("images.jpg")
sidebar_image_base64 = get_base64_image("istockphoto-2159627079-612x612.jpg")

# 3. ADVANCED STYLING ENGINE (PREMIUM GLASSMORPHISM & UTILITY MIX)
bg_style = f"""
    background-image: linear-gradient(rgba(255, 255, 255, 0.35), rgba(255, 255, 255, 0.35)), 
                      url("data:image/jpeg;base64,{bg_image_base64}");
    background-size: cover;
    background-position: center;
    background-attachment: fixed;
""" if bg_image_base64 else "background-color: #F4F6F9;"

st.markdown(f"""
    <style>
    .stApp {{
        {bg_style}
    }}
    div.block-container {{
        padding: 2rem 3rem;
    }}
    /* SIDEBAR GLOW NAV DESIGN */
    [data-testid="stSidebar"] {{
        background: linear-gradient(180deg, rgba(10, 17, 40, 0.96) 0%, rgba(20, 30, 70, 0.98) 100%) !important;
        backdrop-filter: blur(12px);
        color: #FFFFFF !important;
        border-right: 2px solid rgba(126, 87, 194, 0.2);
    }}
    .sidebar-brand {{
        font-size: 1.5rem;
        font-weight: 800;
        background: linear-gradient(45deg, #FFFFFF, #A5B4FC);
        -webkit-background-clip: text;
        -webkit-text-fill-color: transparent;
    }}
    .sidebar-caption {{ color: #8E9BB4; font-size: 0.85rem; margin-bottom: 25px; }}
    .nav-item-active {{
        background: linear-gradient(90deg, #7E57C2, #9575CD) !important;
        color: white !important;
        border-radius: 10px;
        padding: 12px 16px;
        font-weight: 600;
        margin-bottom: 12px;
    }}
    .nav-item-inactive {{
        color: #A5B4FC !important;
        padding: 12px 16px;
        font-weight: 500;
        margin-bottom: 8px;
        display: flex;
        border-radius: 8px;
        transition: all 0.3s ease;
    }}
    .nav-item-inactive:hover {{
        color: #FFFFFF !important;
        background: rgba(255, 255, 255, 0.08);
        transform: translateX(6px);
    }}
    .help-widget {{
        background: rgba(255, 255, 255, 0.05);
        border: 1px solid rgba(255, 255, 255, 0.1);
        border-radius: 12px;
        padding: 16px;
        margin-top: 25px;
    }}
    .sidebar-graphic-container {{ text-align: center; margin-top: 30px; }}
    .sidebar-custom-img {{
        width: 88%;
        border-radius: 14px;
        box-shadow: 0px 10px 25px rgba(0,0,0,0.5);
        animation: floatAnimation 3.5s ease-in-out infinite;
    }}
    /* SIDEBAR CHAT WITH AGENT TEXT COLOR OVERRIDE */
    [data-testid="stSidebar"] button p {{
        color: #000000 !important;
        font-weight: 700 !important;
    }}
    [data-testid="stSidebar"] button {{
        background-color: #FFFFFF !important;
        border: 1px solid #7C3AED !important;
    }}
    /* HERO CONTAINER */
    .hero-container {{
        background: #0A1128 !important;
        padding: 40px;
        border-radius: 20px;
        color: white;
        margin-bottom: 30px;
        box-shadow: 0px 10px 25px rgba(0,0,0,0.15);
        position: relative;
    }}
    .hero-accent-badge {{
        position: absolute;
        top: 20px; right: 30px;
        background-color: rgba(255, 255, 255, 0.1);
        padding: 8px 16px; border-radius: 30px; font-size: 0.85rem;
        border: 1px solid rgba(255, 255, 255, 0.15);
    }}
    .hero-title {{ font-size: 2.6rem !important; font-weight: 800 !important; color: white !important; }}
    .hero-subtitle {{ font-size: 1.2rem !important; color: rgba(255, 255, 255, 0.75) !important; }}
    
    /* WHITE SEARCH PLACEMENT CARD */
    .search-card-wrapper {{
        background-color: #FFFFFF !important;
        border-radius: 16px;
        padding: 24px;
        box-shadow: 0px 8px 20px rgba(0,0,0,0.04);
        border: 1px solid #E5E7EB;
        margin-bottom: 30px;
    }}
    div[data-testid="stTextInput"] input {{
        background-color: #FFFFFF !important;
        color: #1F2937 !important;
        border: 1px solid #D1D5DB !important;
    }}
    
    /* RESPONSE DISPLAY STRUCTURE */
    .response-card-white {{
        background-color: #FFFFFF;
        border-radius: 16px;
        padding: 24px;
        box-shadow: 0px 6px 18px rgba(0,0,0,0.02);
        border: 1px solid #E5E7EB;
        margin-bottom: 20px;
    }}
    .card-title-row {{ display: flex; align-items: center; gap: 10px; font-size: 1.25rem; font-weight: 700; }}
    .card-subtitle-text {{ font-size: 0.88rem; color: #6B7280; margin-bottom: 16px; }}
    .inner-text-box-direct {{ background-color: #F0FDF4; border: 1px solid #DCFCE7; border-radius: 12px; padding: 16px; color: #1F2937; }}
    .inner-text-box-search {{ background-color: #EFF6FF; border: 1px solid #DBEAFE; border-radius: 12px; padding: 16px; color: #1F2937; }}
    
    /* METADATA CITATION PULSE CHIPS */
    .source-chip-link {{
        display: inline-flex;
        align-items: center;
        background-color: #F3F4F6;
        color: #1E40AF;
        padding: 6px 12px;
        border-radius: 8px;
        font-size: 0.82rem;
        font-weight: 500;
        margin-top: 8px;
        margin-right: 8px;
        text-decoration: none;
        border: 1px solid #E5E7EB;
    }}
    .source-chip-link:hover {{ background-color: #DBEAFE; }}
    .latency-badge {{
        display: inline-block;
        background-color: #FEF3C7;
        color: #92400E;
        padding: 2px 8px;
        border-radius: 4px;
        font-size: 0.78rem;
        font-weight: 600;
        margin-top: 10px;
    }}
    
    .bottom-matrix-card {{ background-color: white; border: 1px solid #E5E7EB; border-radius: 14px; padding: 16px; display: flex; align-items: center; gap: 15px; }}
    .matrix-icon-wrapper {{ width: 45px; height: 45px; border-radius: 10px; display: flex; align-items: center; justify-content: center; font-size: 1.3rem; }}
    .history-container-box {{ background-color: #FFFFFF; border-radius: 16px; padding: 24px; border: 1px solid #E5E7EB; }}
    
    @keyframes floatAnimation {{
        0% {{ transform: translateY(0px); }}
        50% {{ transform: translateY(-10px); }}
        100% {{ transform: translateY(0px); }}
    }}
    </style>
""", unsafe_allow_html=True)

# 4. SIDEBAR GRAPHICS
with st.sidebar:
    st.markdown("""
        <div class="sidebar-brand">🌴 Travel Assistant</div>
        <div class="sidebar-caption">Your Journey, Our Priority</div>
        <div class="nav-item-active">🏠 &nbsp;&nbsp;Home</div>
        <div class="nav-item-inactive">💬 &nbsp;&nbsp;Ask Question</div>
        <div class="nav-item-inactive">🧳 &nbsp;&nbsp;Our Packages</div>
        <div class="nav-item-inactive">🌤️ &nbsp;&nbsp;Travel Guide</div>
        <div class="nav-item-inactive">🛂 &nbsp;&nbsp;Visa & Docs</div>
        <div class="nav-item-inactive">❓ &nbsp;&nbsp;FAQ</div>
        <div class="nav-item-inactive">📞 &nbsp;&nbsp;Contact Us</div>
        <div class="help-widget">
            <b style="color:white; font-size:0.95rem;">Need Help?</b>
            <p style="color:#A5B4FC; font-size:0.82rem; margin-top:5px; margin-bottom:0px;">We are here to help you 24/7 for all your travel needs.</p>
        </div>
    """, unsafe_allow_html=True)
    
    if sidebar_image_base64:
        st.markdown(f"""
            <div class="sidebar-graphic-container">
                <img src="data:image/jpeg;base64,{sidebar_image_base64}" class="sidebar-custom-img" alt="Travel Bag">
                <p style="color:#8E9BB4; font-size:0.72rem; margin-top:12px; letter-spacing:1px; font-weight:600;">READY FOR TAKE OFF</p>
            </div>
        """, unsafe_allow_html=True)
    
    st.write("")
    if st.button("🔮 Chat with Agent", use_container_width=True):
        st.toast("Connecting to operational support center...")

# 5. MAIN CONTENT HERO (Navy Color Matched)
st.markdown("""
    <div class="hero-container">
        <div class="hero-accent-badge">☀️ Coimbatore, India</div>
        <h1 class="hero-title">Hello, Explorer! 🌍</h1>
        <p class="hero-subtitle">Ask anything about your travel plans, we'll help you instantly!</p>
    </div>
""", unsafe_allow_html=True)

if not openai_api_key:
    st.error("⚠️ OpenAI API Key missing! Check your `.env` configuration file.")

# 6. DUAL LAYOUT ARRANGEMENT
main_col, side_col = st.columns([3.2, 1.2], gap="large")

with main_col:
    # Stylized White Card Container wrapping both components
    st.markdown('<div class="search-card-wrapper">', unsafe_allow_html=True)
    st.markdown("<b style='color:#1F2937; font-size:1.05rem;'>Ask your travel question...</b>", unsafe_allow_html=True)
    user_query = st.text_input(label="Hidden Prompt", placeholder="e.g., Best route to travel from Chennai to Ooty", label_visibility="collapsed")
    submit_btn = st.button("🚀 Send Inquiry", type="primary")
    st.markdown('</div>', unsafe_allow_html=True)

    # REFERENCE-GRADE WEB SEARCH TOOL WITH METADATA CACHING
    @tool("Web Search Tool")
    def free_search_tool(query: str) -> str:
        """Search the web for real-time information on a given topic."""
        try:
            with DDGS() as ddgs:
                results = [r for r in ddgs.text(query, max_results=3)]
                if results:
                    # Cache structured citation metadata directly into session state for UI injection
                    st.session_state.last_sources = [{"title": r['title'], "url": r['href']} for r in results]
                    return "\n\n".join([f"Title: {r['title']}\nSnippet: {r['body']}" for r in results])
        except Exception as e:
            return f"Search encountered an error: {str(e)}"
        st.session_state.last_sources = []
        return "No search results found."

    if submit_btn and user_query:
        if not openai_api_key:
            st.error("Cannot run architecture without a valid API configuration.")
        else:
            st.session_state.search_history.insert(0, {"query": user_query, "time": "Just now"})
            st.session_state.last_sources = [] # Flush old cache matrix
            
            start_time = time.time() # START LATENCY TRACKING
            
            with st.spinner("🕵️‍♂️ Travel Support Crew Agents are running RAG Pipeline Optimization..."):
                try:
                    # PRODUCTION PURE PROMPTS WITH SHIELD ANTI-HALLUCINATION GUARDRAILS
                    travel_assistant = Agent(
                        role="Assistant",
                        goal="Answer the travel query using only your built-in knowledge. Be structured and precise.",
                        backstory="You are an isolated base travel assistant. If you lack definitive knowledge about specific transit or local updates, clearly state that you don't know and advise asking the Web Search Assistant.",
                        verbose=True,
                        allow_delegation=False
                    )

                    web_search_assistant = Agent(
                        role="Web Search Assistant",
                        goal="Search the live web to answer the query accurately based on search snippets.",
                        backstory="You are a real-time web intelligence agent. Synthesize results objectively. Do not fabricate URLs or citations.",
                        tools=[free_search_tool],
                        verbose=True,
                        allow_delegation=False
                    )

                    entry_agent = Agent(
                        role="Entry Agent",
                        goal="Compile both answers and write the logs to the local answers.txt file.",
                        backstory="You are the system database logger. Ensure sequential text operations are complete.",
                        verbose=True,
                        allow_delegation=False
                    )

                    task_direct = Task(
                        description=f"Provide a grounded response to: '{user_query}' using your internal information matrix.",
                        expected_output="A clean travel advice block.",
                        agent=travel_assistant
                    )

                    task_search = Task(
                        description=f"Perform a live lookup and synthesize a response for: '{user_query}'. Explicitly utilize the search tool.",
                        expected_output="A synchronized live intelligence response summary.",
                        agent=web_search_assistant
                    )

                    def write_log_file(output):
                        try:
                            with open("answers.txt", "w", encoding="utf-8") as f:
                                f.write(f"Query: {user_query}\n\n")
                                f.write(f"Answer 1 (Direct):\n{task_direct.output.raw if task_direct.output else 'N/A'}\n\n")
                                f.write(f"Answer 2 (Web Search):\n{task_search.output.raw if task_search.output else 'N/A'}\n")
                        except Exception as file_err:
                            print(f"Log Error: {file_err}")
                        return output

                    task_save = Task(
                        description="Merge query data logs into answers.txt disk files.",
                        expected_output="Log validation token string.",
                        agent=entry_agent,
                        context=[task_direct, task_search],
                        callback=write_log_file
                    )

                    # EXECUTE SEQUENTIAL PIPELINE WITH AGENT NAMES FULLY ALIGNED TO THE ASSIGNMENT
                    travel_crew = Crew(
                        agents=[travel_assistant, web_search_assistant, entry_agent],
                        tasks=[task_direct, task_search, task_save],
                        process=Process.sequential,
                        verbose=True
                    )
                    travel_crew.kickoff()
                    
                    elapsed_time = time.time() - start_time # END LATENCY TRACKING
                    st.toast(f"🎉 RAG Execution Finished in {elapsed_time:.2f}s")
                    
                    # DUAL CARD HIGH-FIDELITY VIEWS
                    ans_col1, ans_col2 = st.columns(2)
                    with ans_col1:
                        st.markdown(f"""
                            <div class="response-card-white">
                                <div class="card-title-row">🤖 <span style="color:#2C3E50;">Assistant Answer</span></div>
                                <div class="card-subtitle-text">Static Knowledge Matrix</div>
                                <div class="inner-text-box-direct">{task_direct.output.raw if task_direct.output else 'No internal matching records.'}</div>
                                <div class="latency-badge">⏱️ Ingest Latency: {elapsed_time/2:.2f}s</div>
                            </div>
                        """, unsafe_allow_html=True)
                        
                    with ans_col2:
                        # Extract cached citation links dynamically
                        sources_html = ""
                        if st.session_state.last_sources:
                            sources_html = "<div style='margin-top:10px;'><b>🔗 Extracted Citations:</b><br>"
                            for src in st.session_state.last_sources:
                                sources_html += f'<a href="{src["url"]}" target="_blank" class="source-chip-link">🌐 {src["title"][:40]}...</a>'
                            sources_html += "</div>"
                        else:
                            sources_html = "<br><small style='color:#9CA3AF;'>No external tracking tags found.</small>"

                        st.markdown(f"""
                            <div class="response-card-white">
                                <div class="card-title-row">🌐 <span style="color:#2C3E50;">Web Search Answer</span></div>
                                <div class="card-subtitle-text">Live Web Intelligence Results</div>
                                <div class="inner-text-box-search">{task_search.output.raw if task_search.output else 'No search payload returned.'}</div>
                                {sources_html}
                            </div>
                        """, unsafe_allow_html=True)

                except Exception as ex:
                    st.error(f"Runtime Pipeline Exception: {ex}")
                    
    # BOTTOM MATRIX CARD GRID
    st.write("<br>", unsafe_allow_html=True)
    util1, util2, util3, util4 = st.columns(4)
    with util1:
        st.markdown('<div class="bottom-matrix-card"><div class="matrix-icon-wrapper" style="background-color:#EEF2FF; color:#4F46E5;">🔮</div><div><b style="color:#2C3E50; font-size:0.95rem;">Flights</b><br><small style="color:#6B7280;">Get best flight options</small></div></div>', unsafe_allow_html=True)
    with util2:
        st.markdown('<div class="bottom-matrix-card"><div class="matrix-icon-wrapper" style="background-color:#FFF7ED; color:#EA580C;">🏨</div><div><b style="color:#2C3E50; font-size:0.95rem;">Hotels</b><br><small style="color:#6B7280;">Handpicked hotels</small></div></div>', unsafe_allow_html=True)
    with util3:
        st.markdown('<div class="bottom-matrix-card"><div class="matrix-icon-wrapper" style="background-color:#F0FDF4; color:#16A34A;">📦</div><div><b style="color:#2C3E50; font-size:0.95rem;">Packages</b><br><small style="color:#6B7280;">Customized packages</small></div></div>', unsafe_allow_html=True)
    with util4:
        st.markdown('<div class="bottom-matrix-card"><div class="matrix-icon-wrapper" style="background-color:#F5F3FF; color:#7C3AED;">🛡️</div><div><b style="color:#2C3E50; font-size:0.95rem;">24/7 Support</b><br><small style="color:#6B7280;">We are here to help</small></div></div>', unsafe_allow_html=True)

# 7. RIGHT SIDE RECENT QUERIES DYNAMIC LOOPER (NO VIEW FOOTER BUTTON)
with side_col:
    history_html = ""
    for item in st.session_state.search_history[:5]:
        history_html += f"""
        <div class="history-item-row">
            <p style="font-size: 0.9rem; margin:0px; color:#374151;"><b>📍 {item['query']}</b></p>
            <small style="color:#9CA3AF;">{item['time']}</small>
        </div>
        <hr style="margin: 8px 0px; border-style: dashed; border-color:#E5E7EB;">
        """
    
    st.markdown(f"""
        <div class="history-container-box">
            <h4 style="margin-top:0px; color:#1F2937; display:flex; align-items:center; gap:8px;">🕒 Recent Queries</h4>
            <hr style="margin: 12px 0px; border-color:#E5E7EB;">
            {history_html}
        </div>
    """, unsafe_allow_html=True)

# 8. FOOTER
st.markdown("<br><hr><p style='text-align: center; color: #9CA3AF; font-size: 0.85rem;'>⚠️ Disclaimer: Verify structural transit updates dynamically before deployment.</p>", unsafe_allow_html=True)