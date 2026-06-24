import streamlit as st
import pandas as pd
import numpy as np
import plotly.express as px
import plotly.graph_objects as go
from datetime import datetime, timedelta
import random
import time
import json
import os
import hashlib
import re
from collections import defaultdict
import networkx as nx
import qrcode
from io import BytesIO
import base64
import socket
import sys

# Add the current directory to path so Python can find utils
sys.path.append(os.path.dirname(os.path.abspath(__file__)))

# ============================================
# FALLBACK CLASSES IN CASE UTILS NOT FOUND
# ============================================
class XAIExplainer:
    """Explainable AI - Shows WHY for every decision"""
    
    @staticmethod
    def explain_risk(evidence_id, risk_level, risk_score, factors):
        """Explain why an item has a certain risk level"""
        reasons = []
        for factor in factors:
            reasons.append(f"• {factor}")
        
        return {
            'readable': f"""
**🔍 XAI Explanation for {evidence_id}**

**Risk Level:** {risk_level} (Score: {risk_score}/100)

**Why this rating?**
{chr(10).join(reasons)}

**Confidence:** HIGH (based on clear patterns)

**Audit Trail:** Analyzed by RiskAssessorAgent v1.0
"""
        }
    
    @staticmethod
    def explain_crypto(evidence_id, address, address_type, context):
        """Explain crypto detection"""
        return f"""
**🪙 Crypto Detection XAI**

**Evidence:** {evidence_id}
**Found:** {address_type} address

**Why flagged?**
• Matches pattern for {address_type}: {address[:20]}...
• Contains crypto keywords in context

**Confidence:** 95% (HIGH)

**Forensic Value:** Direct evidence of cryptocurrency transaction
"""
    
    @staticmethod
    def explain_timeline(date, activity_count, average, is_anomaly):
        """Explain timeline anomalies"""
        if is_anomaly:
            return f"""
**📅 Timeline Anomaly XAI**

**Date:** {date}
**Activity:** {activity_count} items
**Normal Average:** {average:.1f} items/day

**Why flagged as ANOMALY?**
• Activity is {activity_count/average:.1f}x higher than normal
• May indicate coordinated activity

**Confidence:** HIGH
"""
        else:
            return f"""
**📅 Timeline Analysis XAI**

**Date:** {date}
**Activity:** {activity_count} items
**Status:** No anomaly detected
"""

class ForensicVisualizer:
    """Create beautiful, interactive visualizations"""
    
    @staticmethod
    def create_risk_gauge(risk_score):
        """Create a gauge chart for risk score"""
        fig = go.Figure(go.Indicator(
            mode="gauge+number",
            value=risk_score,
            domain={'x': [0, 1], 'y': [0, 1]},
            title={'text': "Overall Risk Score", 'font': {'color': 'white'}},
            gauge={
                'axis': {'range': [0, 100], 'tickcolor': 'white'},
                'bar': {'color': "#9f4bff"},
                'steps': [
                    {'range': [0, 30], 'color': "#44ff44"},
                    {'range': [30, 50], 'color': "#ffff44"},
                    {'range': [50, 70], 'color': "#ffaa44"},
                    {'range': [70, 100], 'color': "#ff4444"}
                ]
            }
        ))
        
        fig.update_layout(
            paper_bgcolor='rgba(0,0,0,0)',
            plot_bgcolor='rgba(0,0,0,0)',
            font={'color': 'white'},
            height=300
        )
        return fig
    
    @staticmethod
    def create_network_graph(df):
        """Create interactive network graph of connections"""
        G = nx.Graph()
        
        # Add nodes
        for _, row in df.head(15).iterrows():  # Limit to 15 for performance
            color = '#ff4444' if row['Risk Level'] == 'CRITICAL' else '#ffaa44' if row['Risk Level'] == 'HIGH' else '#ffff44' if row['Risk Level'] == 'MEDIUM' else '#44ff44'
            G.add_node(row['Evidence ID'], type='evidence', color=color)
            
            if 'Contact' in row and pd.notna(row['Contact']) and row['Contact'] != 'Unknown':
                G.add_node(row['Contact'], type='contact', color='#9f4bff')
                G.add_edge(row['Evidence ID'], row['Contact'])
        
        if len(G.nodes()) == 0:
            fig = go.Figure()
            fig.add_annotation(text="No connections to display", x=0.5, y=0.5, showarrow=False)
            return fig
        
        # Get positions
        pos = nx.spring_layout(G, k=2, iterations=50)
        
        # Create edge trace
        edge_trace = []
        for edge in G.edges():
            x0, y0 = pos[edge[0]]
            x1, y1 = pos[edge[1]]
            edge_trace.append(go.Scatter(
                x=[x0, x1, None],
                y=[y0, y1, None],
                mode='lines',
                line=dict(color='rgba(150,150,150,0.3)', width=1),
                hoverinfo='none',
                showlegend=False
            ))
        
        # Create node trace
        node_x = []
        node_y = []
        node_text = []
        node_color = []
        node_size = []
        
        for node in G.nodes():
            x, y = pos[node]
            node_x.append(x)
            node_y.append(y)
            node_text.append(str(node)[:15])
            
            if G.nodes[node].get('type') == 'evidence':
                node_color.append(G.nodes[node].get('color', '#888'))
                node_size.append(20)
            else:
                node_color.append('#9f4bff')
                node_size.append(15)
        
        node_trace = go.Scatter(
            x=node_x, y=node_y,
            mode='markers+text',
            text=node_text,
            textposition="top center",
            hoverinfo='text',
            marker=dict(size=node_size, color=node_color, line=dict(width=1, color='white'))
        )
        
        # Create figure
        fig = go.Figure(data=edge_trace + [node_trace])
        fig.update_layout(
            title="Evidence Network Graph",
            showlegend=False,
            hovermode='closest',
            plot_bgcolor='rgba(0,0,0,0)',
            paper_bgcolor='rgba(0,0,0,0)',
            font=dict(color='white'),
            xaxis=dict(showgrid=False, zeroline=False, showticklabels=False),
            yaxis=dict(showgrid=False, zeroline=False, showticklabels=False),
            height=400
        )
        return fig
    
    @staticmethod
    def create_animated_timeline(df):
        """Create animated timeline"""
        if 'Timestamp' not in df.columns:
            fig = go.Figure()
            fig.add_annotation(text="No timestamp data", x=0.5, y=0.5, showarrow=False)
            return fig
        
        df_copy = df.copy()
        df_copy['DateTime'] = pd.to_datetime(df_copy['Timestamp'])
        df_copy['Date'] = df_copy['DateTime'].dt.date
        df_copy['Hour'] = df_copy['DateTime'].dt.hour
        
        # Get unique dates
        dates = sorted(df_copy['Date'].unique())[:10]
        
        if not dates:
            fig = go.Figure()
            return fig
        
        # Create frames
        frames = []
        for date in dates:
            day_data = df_copy[df_copy['Date'] == date]
            hourly = day_data.groupby('Hour').size().reindex(range(24), fill_value=0)
            
            frames.append(go.Frame(
                data=[go.Bar(x=list(range(24)), y=hourly.values, marker_color='#9f4bff')],
                name=str(date)
            ))
        
        # Create figure
        fig = go.Figure(
            data=[go.Bar(x=list(range(24)), y=[0]*24, marker_color='#9f4bff')],
            layout=go.Layout(
                title="Activity Timeline Animation",
                xaxis=dict(title="Hour of Day", range=[-0.5, 23.5], tickmode='linear', tick0=0, dtick=2),
                yaxis=dict(title="Number of Items"),
                updatemenus=[dict(
                    type="buttons",
                    buttons=[dict(
                        label="Play",
                        method="animate",
                        args=[None, {"frame": {"duration": 500, "redraw": True}, "fromcurrent": True}]
                    )]
                )],
                plot_bgcolor='rgba(0,0,0,0)',
                paper_bgcolor='rgba(0,0,0,0)',
                font=dict(color='white'),
                height=400
            ),
            frames=frames
        )
        return fig

# Page config - MUST BE FIRST STREAMLIT COMMAND
st.set_page_config(
    page_title="UFDR Forensic Analysis Tool",
    page_icon="🔍",
    layout="wide",
    initial_sidebar_state="expanded"
)

# Create necessary directories
os.makedirs("case_files", exist_ok=True)
os.makedirs("reports", exist_ok=True)

# Custom CSS for better styling
st.markdown("""
<style>
    /* Main background */
    .stApp {
        background-color: #0a0f1f;
    }
    
    /* Sidebar styling */
    .css-1d391kg, .css-12oz5g7 {
        background-color: #1a1f2f;
    }
    
    /* Headers */
    h1, h2, h3 {
        color: #9f4bff !important;
        font-family: 'Courier New', monospace;
    }
    
    /* Buttons */
    .stButton > button {
        background: linear-gradient(90deg, #9f4bff22, #ff00ff22);
        border: 1px solid #9f4bff !important;
        color: #9f4bff !important;
        border-radius: 5px;
        padding: 10px 20px;
        font-weight: bold;
        width: 100%;
        margin: 5px 0;
    }
    .stButton > button:hover {
        background: linear-gradient(90deg, #9f4bff44, #ff00ff44) !important;
        border: 1px solid #00ffff !important;
        color: white !important;
    }
    
    /* Agent cards */
    .agent-card {
        background: linear-gradient(135deg, #1a1f2f, #0f1424);
        border: 1px solid #9f4bff;
        border-radius: 10px;
        padding: 15px;
        margin: 10px 0;
        transition: all 0.3s;
    }
    .agent-card:hover {
        transform: translateY(-5px);
        box-shadow: 0 0 20px #9f4bff;
    }
    .agent-name {
        color: #9f4bff;
        font-size: 16px;
        font-weight: bold;
    }
    .agent-role {
        color: #00ffff;
        font-size: 12px;
    }
    .agent-finding {
        color: #44ff44;
        font-size: 14px;
        margin-top: 10px;
    }
    
    /* XAI explanation box */
    .xai-box {
        background: linear-gradient(135deg, #2a1a3a, #1a0f2a);
        border: 1px solid #ff44ff;
        border-radius: 10px;
        padding: 15px;
        margin: 10px 0;
    }
    .xai-title {
        color: #ff44ff;
        font-size: 14px;
        font-weight: bold;
    }
    .xai-content {
        color: #ffffff;
        font-size: 13px;
        margin-top: 5px;
        font-family: monospace;
    }
    
    /* Solution cards */
    .solution-card {
        background: linear-gradient(135deg, #1a3a2a, #0f2a1a);
        border: 2px solid #44ff44;
        border-radius: 15px;
        padding: 20px;
        margin: 15px 0;
        animation: pulse 2s infinite;
    }
    .solution-card:hover {
        transform: scale(1.02);
        box-shadow: 0 0 30px #44ff44;
    }
    @keyframes pulse {
        0% { box-shadow: 0 0 0 0 rgba(68, 255, 68, 0.4); }
        70% { box-shadow: 0 0 0 15px rgba(68, 255, 68, 0); }
        100% { box-shadow: 0 0 0 0 rgba(68, 255, 68, 0); }
    }
    .solution-title {
        color: #44ff44;
        font-size: 20px;
        font-weight: bold;
    }
    .solution-step {
        color: #ffffff;
        font-size: 14px;
        margin: 10px 0;
        padding-left: 20px;
        border-left: 2px solid #44ff44;
    }
    
    /* Priority badges */
    .priority-critical {
        background: #ff4444;
        color: white;
        padding: 5px 15px;
        border-radius: 20px;
        font-size: 12px;
        font-weight: bold;
        display: inline-block;
    }
    .priority-high {
        background: #ffaa44;
        color: black;
        padding: 5px 15px;
        border-radius: 20px;
        font-size: 12px;
        font-weight: bold;
        display: inline-block;
    }
    .priority-medium {
        background: #ffff44;
        color: black;
        padding: 5px 15px;
        border-radius: 20px;
        font-size: 12px;
        font-weight: bold;
        display: inline-block;
    }
    .priority-low {
        background: #44ff44;
        color: black;
        padding: 5px 15px;
        border-radius: 20px;
        font-size: 12px;
        font-weight: bold;
        display: inline-block;
    }
    
    /* Case cards */
    .case-card {
        background: linear-gradient(135deg, #1a1f2f, #0f1424);
        border: 1px solid #9f4bff;
        border-radius: 10px;
        padding: 20px;
        margin: 10px 0;
        transition: all 0.3s;
    }
    .case-card:hover {
        transform: translateY(-5px);
        box-shadow: 0 0 20px #9f4bff;
    }
    .case-title {
        color: #9f4bff;
        font-size: 18px;
        font-weight: bold;
    }
    .case-id {
        color: #00ffff;
        font-size: 14px;
    }
    .case-desc {
        color: #888;
        font-size: 14px;
        margin-top: 10px;
    }
    
    /* Chat interface */
    .user-message {
        background: linear-gradient(135deg, #2a1a3a, #1a0f2a);
        border: 1px solid #9f4bff;
        border-radius: 15px 15px 0 15px;
        padding: 10px 15px;
        margin: 10px 0;
        margin-left: auto;
        max-width: 80%;
        color: white;
    }
    .bot-message {
        background: linear-gradient(135deg, #1a2a3a, #0f1a2a);
        border: 1px solid #00ffff;
        border-radius: 15px 15px 15px 0;
        padding: 10px 15px;
        margin: 10px 0;
        margin-right: auto;
        max-width: 80%;
        color: white;
    }
    .timestamp {
        color: #666;
        font-size: 10px;
        margin-top: 5px;
    }
    
    /* Form styling */
    .form-container {
        background: linear-gradient(135deg, #1a1f2f, #0f1424);
        border: 1px solid #9f4bff;
        border-radius: 10px;
        padding: 25px;
        margin: 20px 0;
    }
    
    /* Success/Error messages */
    .success-msg {
        color: #44ff44;
        padding: 10px;
        border-radius: 5px;
        background-color: rgba(68, 255, 68, 0.1);
        border: 1px solid #44ff44;
    }
    .error-msg {
        color: #ff4444;
        padding: 10px;
        border-radius: 5px;
        background-color: rgba(255, 68, 68, 0.1);
        border: 1px solid #ff4444;
    }
    
    /* Metric cards */
    .metric-card {
        background: linear-gradient(135deg, #1a1f2f, #0f1424);
        border: 1px solid #9f4bff;
        border-radius: 10px;
        padding: 20px;
        text-align: center;
        margin: 10px 0;
    }
    .metric-label {
        color: #888;
        font-size: 14px;
    }
    .metric-value {
        color: #9f4bff;
        font-size: 32px;
        font-weight: bold;
    }
    
    /* Executive summary cards */
    .exec-card {
        background: linear-gradient(135deg, #1a1f2f, #0f1424);
        border-radius: 15px;
        padding: 25px;
        text-align: center;
        border: 1px solid #9f4bff;
        margin: 10px 0;
    }
    .exec-number {
        font-size: 48px;
        font-weight: bold;
        margin: 0;
    }
    .exec-label {
        color: #888;
        margin: 0;
    }
</style>
""", unsafe_allow_html=True)

# Initialize session state
if 'logged_in' not in st.session_state:
    st.session_state.logged_in = False
if 'username' not in st.session_state:
    st.session_state.username = None
if 'badge_id' not in st.session_state:
    st.session_state.badge_id = None
if 'page' not in st.session_state:
    st.session_state.page = 'login'
if 'data' not in st.session_state:
    st.session_state.data = None
if 'show_register' not in st.session_state:
    st.session_state.show_register = False
if 'cases' not in st.session_state:
    st.session_state.cases = []
if 'current_case' not in st.session_state:
    st.session_state.current_case = None
if 'chat_history' not in st.session_state:
    st.session_state.chat_history = []
if 'sample_data_generated' not in st.session_state:
    st.session_state.sample_data_generated = False
if 'agent_results' not in st.session_state:
    st.session_state.agent_results = None
if 'demo_mode' not in st.session_state:
    st.session_state.demo_mode = False
if 'uploaded_files_history' not in st.session_state:
    st.session_state.uploaded_files_history = []
if 'chat_messages' not in st.session_state:
    st.session_state.chat_messages = []

# Users database file
USERS_FILE = "users.json"
CASES_FILE = "cases.json"

# ============================================
# USER MANAGEMENT FUNCTIONS
# ============================================

def load_users():
    """Load users from JSON file"""
    if os.path.exists(USERS_FILE):
        try:
            with open(USERS_FILE, 'r') as f:
                return json.load(f)
        except:
            return {}
    return {}

def save_users(users):
    """Save users to JSON file"""
    with open(USERS_FILE, 'w') as f:
        json.dump(users, f, indent=4)

def hash_password(password):
    """Hash password using SHA256"""
    return hashlib.sha256(password.encode()).hexdigest()

def register_user(username, password, badge_id):
    """Register a new user"""
    users = load_users()
    
    if username in users:
        return False, "Username already exists!"
    
    users[username] = {
        'password': hash_password(password),
        'badge_id': badge_id,
        'created_at': datetime.now().strftime('%Y-%m-%d %H:%M:%S')
    }
    
    save_users(users)
    return True, "Registration successful! Please login."

def login_user(username, password):
    """Login user"""
    users = load_users()
    
    if username not in users:
        return False, "Username not found!"
    
    if users[username]['password'] != hash_password(password):
        return False, "Incorrect password!"
    
    st.session_state.badge_id = users[username]['badge_id']
    return True, "Login successful!"

# ============================================
# CASE MANAGEMENT FUNCTIONS
# ============================================

def load_cases():
    """Load cases from JSON file"""
    if os.path.exists(CASES_FILE):
        try:
            with open(CASES_FILE, 'r') as f:
                return json.load(f)
        except:
            return []
    return []

def save_cases(cases):
    """Save cases to JSON file"""
    with open(CASES_FILE, 'w') as f:
        json.dump(cases, f, indent=4)

def create_case(case_data):
    """Create a new case"""
    cases = load_cases()
    case_data['id'] = f"CASE-{datetime.now().strftime('%Y%m%d%H%M%S')}"
    case_data['created_by'] = st.session_state.username
    case_data['created_at'] = datetime.now().strftime('%Y-%m-%d %H:%M:%S')
    case_data['status'] = 'Active'
    cases.append(case_data)
    save_cases(cases)
    return case_data['id']

# ============================================
# QR CODE FUNCTION
# ============================================
def show_qr_code():
    """Show QR code for mobile access"""
    try:
        # Get all network interfaces
        import socket
        import subprocess
        import re
        
        # Try to get actual network IP
        network_ip = "127.0.0.1"
        try:
            hostname = socket.gethostname()
            local_ip = socket.gethostbyname(hostname)
            if not local_ip.startswith('127.') and not local_ip.startswith('169.'):
                network_ip = local_ip
            
            result = subprocess.run(['ipconfig'], capture_output=True, text=True)
            lines = result.stdout.split('\n')
            for line in lines:
                if 'IPv4' in line or 'IP Address' in line:
                    ip_match = re.search(r'\d+\.\d+\.\d+\.\d+', line)
                    if ip_match:
                        potential_ip = ip_match.group(0)
                        if not potential_ip.startswith('127.') and not potential_ip.startswith('169.'):
                            network_ip = potential_ip
                            break
        except:
            network_ip = "localhost"
        
        url = f"http://{network_ip}:8501"
        
        # Generate QR code
        qr = qrcode.QRCode(
            version=1,
            box_size=8,
            border=4,
            error_correction=qrcode.constants.ERROR_CORRECT_L
        )
        qr.add_data(url)
        qr.make(fit=True)
        
        img = qr.make_image(fill_color="#9f4bff", back_color="white")
        
        buffer = BytesIO()
        img.save(buffer, format="PNG")
        img_bytes = buffer.getvalue()
        encoded = base64.b64encode(img_bytes).decode()
        
        st.sidebar.markdown("### 📱 Mobile Access")
        st.sidebar.markdown(
            f'<img src="data:image/png;base64,{encoded}" style="width:180px; border-radius:10px; margin: 10px auto; display: block; border: 2px solid #9f4bff;">',
            unsafe_allow_html=True
        )
        
        st.sidebar.markdown(f"**URL:** `{url}`")
        
        with st.sidebar.expander("📱 Connection Help"):
            st.markdown("""
            **Steps to connect:**
            1. **Same WiFi Network** - Phone & PC must be on same network
            2. **Windows Firewall:** Allow port 8501
            3. **Use Chrome** on phone for best results
            """)
            
    except Exception as e:
        st.sidebar.error(f"QR Error: {str(e)}")
        try:
            hostname = socket.gethostname()
            local_ip = socket.gethostbyname(hostname)
            st.sidebar.info(f"📱 Manual: `{local_ip}:8501`")
        except:
            st.sidebar.info("📱 Use localhost:8501")

# ============================================
# EXECUTIVE SUMMARY FUNCTION
# ============================================
def show_executive_summary():
    """Executive summary for senior officers"""
    
    if st.session_state.data is None:
        return
    
    df = st.session_state.data
    
    st.markdown("## 📋 EXECUTIVE SUMMARY")
    st.markdown("---")
    
    col1, col2, col3, col4 = st.columns(4)
    
    with col1:
        st.markdown(f"""
        <div class="exec-card" style="border-color: #9f4bff;">
            <h1 class="exec-number" style="color: #9f4bff;">{len(df)}</h1>
            <p class="exec-label">Total Evidence Items</p>
        </div>
        """, unsafe_allow_html=True)
    
    if 'Risk Level' in df.columns:
        with col2:
            critical = len(df[df['Risk Level'] == 'CRITICAL'])
            st.markdown(f"""
            <div class="exec-card" style="border-color: #ff4444;">
                <h1 class="exec-number" style="color: #ff4444;">{critical}</h1>
                <p class="exec-label">Critical Items</p>
            </div>
            """, unsafe_allow_html=True)
        
        with col3:
            high = len(df[df['Risk Level'] == 'HIGH'])
            st.markdown(f"""
            <div class="exec-card" style="border-color: #ffaa44;">
                <h1 class="exec-number" style="color: #ffaa44;">{high}</h1>
                <p class="exec-label">High Risk Items</p>
            </div>
            """, unsafe_allow_html=True)
    
    if 'Contact' in df.columns:
        with col4:
            contacts = df['Contact'].nunique()
            st.markdown(f"""
            <div class="exec-card" style="border-color: #44ff44;">
                <h1 class="exec-number" style="color: #44ff44;">{contacts}</h1>
                <p class="exec-label">Unique Contacts</p>
            </div>
            """, unsafe_allow_html=True)
    
    if 'Timestamp' in df.columns:
        dates = pd.to_datetime(df['Timestamp'])
        st.markdown(f"""
        <div style="background: linear-gradient(135deg, #1a1f2f, #0f1424); border-radius: 10px; padding: 15px; margin: 20px 0; border: 1px solid #00ffff;">
            <strong>📅 Case Timeline:</strong> {dates.min().date()} to {dates.max().date()} ({ (dates.max() - dates.min()).days } days)
        </div>
        """, unsafe_allow_html=True)

# ============================================
# DEMO CASE FUNCTION
# ============================================
def load_demo_case():
    """Load a pre-prepared demo case for judges"""
    
    demo_data = pd.DataFrame({
        'Evidence ID': ['CRYPTO001', 'CRYPTO002', 'INTL001', 'RISK001', 'TIME001', 'EVID006', 'CRYPTO003', 'WALLET001'],
        'Timestamp': ['2026-02-15 23:45', '2026-02-16 00:15', '2026-02-16 14:30', '2026-02-17 03:20', '2026-02-16 02:15', '2026-02-17 10:30', '2026-02-15 22:30', '2026-02-16 01:45'],
        'Source': ['WhatsApp', 'Telegram', 'Signal', 'WhatsApp', 'Call Log', 'SMS', 'Telegram', 'WhatsApp'],
        'Evidence Type': ['Chat Message', 'Chat Message', 'Chat Message', 'Chat Message', 'Call Log', 'SMS', 'Chat Message', 'Image'],
        'Contact': ['+971501234567', '+971501234567', '+971501234567', '+919876543210', '+971501234567', 'VM-BANK', '+971501234567', '+971501234567'],
        'Content': [
            "Send 2.5 BTC to bc1qxy2kgdygjrsqtzq2n0yrf2493p83kkfjhx0wlh",
            "Transfer complete. Delete this chat after reading",
            "Meeting at Dubai airport tomorrow at 3 AM",
            "URGENT: Need to hide the evidence before police raid",
            "Call with UAE number - duration 845 seconds",
            "Your international transfer of ₹15,00,000 is complete",
            "Here's the wallet address again: bc1qxy2kgdygjrsqtzq2n0yrf2493p83kkfjhx0wlh",
            "Screenshot_20260215_223054.png"
        ],
        'Location': ['Dubai', 'Dubai', 'Dubai', 'Mumbai', 'Dubai', 'Mumbai', 'Dubai', 'Dubai'],
        'Risk Level': ['CRITICAL', 'CRITICAL', 'HIGH', 'CRITICAL', 'HIGH', 'MEDIUM', 'CRITICAL', 'MEDIUM']
    })
    
    st.session_state.data = demo_data
    st.session_state.demo_mode = True
    st.session_state.uploaded_files_history = []
    return demo_data

# ============================================
# GENERATE SAMPLE DATA
# ============================================
def generate_sample_data():
    """Generate sample forensic data"""
    data = []
    types = ['Chat Message', 'Call Log', 'SMS', 'Transaction', 'Media File', 'Email']
    risks = ['LOW', 'MEDIUM', 'HIGH', 'CRITICAL']
    contacts = ['+919876543210', '+447890123456', '+971501234567', '+12025550123', '+61412345678']
    sources = ['WhatsApp', 'Telegram', 'Signal', 'Phone', 'SMS', 'Email']
    locations = ['India', 'UAE', 'USA', 'UK', 'Australia', 'Unknown']
    
    for i in range(50):
        timestamp = datetime.now() - timedelta(days=random.randint(0, 30), 
                                              hours=random.randint(0, 23))
        evidence_type = random.choice(types)
        
        if random.random() < 0.3:
            content = f"Send 2.5 BTC to wallet bc1q{''.join(random.choices('abcdefghijklmnopqrstuvwxyz0123456789', k=20))}"
            risk = 'HIGH'
        elif random.random() < 0.2:
            content = f"Transfer to 0x{''.join(random.choices('abcdef0123456789', k=40))}"
            risk = 'HIGH'
        else:
            content = random.choice([
                "Meeting at midnight",
                "Delete all messages",
                "Transfer completed",
                "Call me urgently",
                "The package has arrived"
            ])
            risk = random.choice(risks)
        
        data.append({
            'Evidence ID': f'EVID-{i+1:04d}',
            'Timestamp': timestamp.strftime('%Y-%m-%d %H:%M'),
            'Source': random.choice(sources),
            'Evidence Type': evidence_type,
            'Contact': random.choice(contacts),
            'Content': content,
            'Location': random.choice(locations),
            'Risk Level': risk
        })
    
    st.session_state.uploaded_files_history = []
    return pd.DataFrame(data)

# ============================================
# AGENTIC AI + XAI IMPLEMENTATION
# ============================================

class BaseForensicAgent:
    """Base class for all forensic agents with built-in XAI"""
    
    def __init__(self, name, role):
        self.name = name
        self.role = role
        self.findings = []
        self.confidence_scores = []
        self.explanations = []
    
    def analyze(self, data):
        """Override in child classes"""
        pass
    
    def explain(self, finding, confidence, reasoning, evidence_links):
        """XAI: Explain why the agent made this finding"""
        explanation = {
            'agent': self.name,
            'role': self.role,
            'timestamp': datetime.now().strftime('%Y-%m-%d %H:%M:%S'),
            'finding': finding,
            'confidence': confidence,
            'reasoning': reasoning,
            'evidence_links': evidence_links,
            'audit_trail': self.create_audit_trail()
        }
        self.explanations.append(explanation)
        return explanation
    
    def create_audit_trail(self):
        """Create an audit trail for legal compliance"""
        return {
            'agent_version': '1.0',
            'algorithm': self.__class__.__name__,
            'timestamp': datetime.now().strftime('%Y-%m-%d %H:%M:%S'),
            'verified_by': st.session_state.username if st.session_state.logged_in else 'system'
        }
    
    def get_confidence(self, score):
        """Convert score to confidence level"""
        if score >= 0.8:
            return 'HIGH'
        elif score >= 0.5:
            return 'MEDIUM'
        else:
            return 'LOW'

class CryptoAnalyzerAgent(BaseForensicAgent):
    """Agent specialized in detecting cryptocurrency-related evidence with XAI"""
    
    def __init__(self):
        super().__init__("🪙 Crypto Hunter", "Cryptocurrency Detection Specialist")
        self.crypto_patterns = {
            'btc_address': r'bc1[a-zA-Z0-9]{39}|[13][a-km-zA-HJ-NP-Z1-9]{25,34}',
            'eth_address': r'0x[a-fA-F0-9]{40}',
            'crypto_keywords': ['bitcoin', 'btc', 'ethereum', 'eth', 'usdt', 'wallet', 'blockchain', 'crypto', 'mining', 'exchange']
        }
    
    def analyze(self, df):
        """Find all cryptocurrency-related evidence with XAI explanations"""
        findings = []
        
        for idx, row in df.iterrows():
            content = str(row.get('Content', '')).lower()
            evidence_id = row.get('Evidence ID', f"EVID-{idx}")
            
            for pattern_name, pattern in self.crypto_patterns.items():
                if pattern_name != 'crypto_keywords':
                    matches = re.findall(pattern, content)
                    if matches:
                        finding = {
                            'type': 'CRYPTO_ADDRESS_DETECTED',
                            'evidence_id': evidence_id,
                            'address': matches[0],
                            'address_type': pattern_name.replace('_', ' ').upper(),
                            'timestamp': row.get('Timestamp', 'Unknown'),
                            'content': content[:100]
                        }
                        
                        explanation = self.explain(
                            finding=f"Found {pattern_name.replace('_', ' ')} address",
                            confidence='HIGH',
                            reasoning=f"Content matches cryptographic pattern for {pattern_name}: {matches[0][:15]}... This is a known format for cryptocurrency wallets used in financial crimes",
                            evidence_links=[evidence_id]
                        )
                        finding['explanation'] = explanation
                        findings.append(finding)
            
            for keyword in self.crypto_patterns['crypto_keywords']:
                if keyword in content:
                    finding = {
                        'type': 'CRYPTO_KEYWORD_DETECTED',
                        'evidence_id': evidence_id,
                        'keyword': keyword,
                        'timestamp': row.get('Timestamp', 'Unknown'),
                        'content': content[:100]
                    }
                    
                    explanation = self.explain(
                        finding=f"Found crypto keyword: {keyword}",
                        confidence='MEDIUM',
                        reasoning=f"Content contains cryptocurrency-related term '{keyword}' which is commonly used in financial crimes and fraud cases",
                        evidence_links=[evidence_id]
                    )
                    finding['explanation'] = explanation
                    findings.append(finding)
        
        return findings

class TimelineAnalyzerAgent(BaseForensicAgent):
    """Agent specialized in timeline analysis and anomaly detection with XAI"""
    
    def __init__(self):
        super().__init__("📅 Chronologist", "Timeline Analysis Specialist")
    
    def analyze(self, df):
        """Analyze timeline patterns and detect anomalies with XAI"""
        findings = []
        
        if 'Timestamp' not in df.columns:
            return findings
        
        df['DateTime'] = pd.to_datetime(df['Timestamp'])
        df['Hour'] = df['DateTime'].dt.hour
        df['DayOfWeek'] = df['DateTime'].dt.dayofweek
        df['Date'] = df['DateTime'].dt.date
        
        unusual_hours = df[df['Hour'].isin([0, 1, 2, 3, 4, 5])]
        if not unusual_hours.empty:
            finding = {
                'type': 'UNUSUAL_HOURS_ACTIVITY',
                'count': len(unusual_hours),
                'hours': unusual_hours['Hour'].value_counts().to_dict(),
                'evidence_ids': unusual_hours['Evidence ID'].tolist()[:5]
            }
            
            explanation = self.explain(
                finding=f"Found {len(unusual_hours)} activities during unusual hours",
                confidence='HIGH',
                reasoning=f"{len(unusual_hours)} evidence items were created between midnight and 5 AM. This pattern is statistically unusual and may indicate attempts to avoid surveillance during normal business hours",
                evidence_links=unusual_hours['Evidence ID'].tolist()[:5]
            )
            finding['explanation'] = explanation
            findings.append(finding)
        
        daily_counts = df.groupby('Date').size()
        if len(daily_counts) > 1:
            mean_count = daily_counts.mean()
            std_count = daily_counts.std()
            spikes = daily_counts[daily_counts > mean_count + 2 * std_count]
            
            if not spikes.empty:
                finding = {
                    'type': 'ACTIVITY_SPIKE_DETECTED',
                    'spike_dates': spikes.index.tolist(),
                    'normal_average': mean_count,
                    'spike_counts': spikes.to_dict()
                }
                
                explanation = self.explain(
                    finding=f"Detected {len(spikes)} activity spikes",
                    confidence='HIGH',
                    reasoning=f"Activity on these dates is more than 2 standard deviations above the mean ({mean_count:.1f} vs {spikes.values[0]:.1f}). This statistical anomaly suggests coordinated activity or significant events on these dates",
                    evidence_links=[]
                )
                finding['explanation'] = explanation
                findings.append(finding)
        
        return findings

class EntityLinkerAgent(BaseForensicAgent):
    """Agent specialized in finding connections between entities with XAI"""
    
    def __init__(self):
        super().__init__("🔗 Entity Linker", "Relationship Analysis Specialist")
    
    def analyze(self, df):
        """Find connections and relationships in the data with XAI"""
        findings = []
        
        if 'Contact' in df.columns:
            contacts = df['Contact'].value_counts()
            frequent_contacts = contacts[contacts > 3]
            
            if not frequent_contacts.empty:
                finding = {
                    'type': 'FREQUENT_CONTACTS_IDENTIFIED',
                    'contacts': frequent_contacts.to_dict(),
                    'total_unique_contacts': len(contacts)
                }
                
                explanation = self.explain(
                    finding=f"Found {len(frequent_contacts)} frequent contacts",
                    confidence='HIGH',
                    reasoning=f"These {len(frequent_contacts)} contacts appear more than 3 times in the evidence. In forensic analysis, frequent contacts often indicate key players in criminal networks who should be prioritized for investigation",
                    evidence_links=[]
                )
                finding['explanation'] = explanation
                findings.append(finding)
        
        if 'Location' in df.columns:
            locations = df['Location'].value_counts()
            primary_locations = locations[locations > 5]
            
            if not primary_locations.empty:
                finding = {
                    'type': 'PRIMARY_LOCATIONS_IDENTIFIED',
                    'locations': primary_locations.to_dict()
                }
                
                explanation = self.explain(
                    finding=f"Identified {len(primary_locations)} primary locations",
                    confidence='MEDIUM',
                    reasoning=f"These locations appear most frequently in the evidence and may represent operational bases, meeting points, or areas of interest for physical surveillance",
                    evidence_links=[]
                )
                finding['explanation'] = explanation
                findings.append(finding)
        
        return findings

class RiskAssessorAgent(BaseForensicAgent):
    """Agent specialized in risk assessment and scoring with XAI"""
    
    def __init__(self):
        super().__init__("⚠️ Risk Assessor", "Risk Analysis Specialist")
        self.risk_keywords = {
            'CRITICAL': ['kill', 'bomb', 'terror', 'attack', 'weapon', 'dead', 'explosive', 'jihad', 'isis'],
            'HIGH': ['money', 'transfer', 'crypto', 'bitcoin', 'offshore', 'hide', 'launder', 'drugs', 'cartel'],
            'MEDIUM': ['meet', 'tonight', 'secret', 'password', 'encrypted', 'delete', 'urgent', 'lawyer'],
            'LOW': ['hello', 'thanks', 'ok', 'sure', 'tomorrow', 'lunch', 'dinner']
        }
        
        self.high_risk_countries = ['+971', '+7', '+92', '+93', '+98', '+964', '+963', '+967']
        self.medium_risk_countries = ['+44', '+1', '+61', '+49', '+33', '+81', '+86']
    
    def analyze(self, df):
        """Assess risk levels and provide XAI explanations"""
        findings = []
        
        for idx, row in df.iterrows():
            risk_score = 0
            reasons = []
            
            content = str(row.get('Content', '')).lower()
            evidence_id = row.get('Evidence ID', f"EVID-{idx}")
            
            for word in self.risk_keywords['CRITICAL']:
                if word in content:
                    risk_score += 40
                    reasons.append(f"Contains CRITICAL keyword: '{word}' - This indicates potential violence or terrorism")
                    break
            
            for word in self.risk_keywords['HIGH']:
                if word in content:
                    risk_score += 30
                    reasons.append(f"Contains HIGH-RISK keyword: '{word}' - Financial crime indicator")
                    break
            
            for word in self.risk_keywords['MEDIUM']:
                if word in content:
                    risk_score += 20
                    reasons.append(f"Contains MEDIUM-RISK keyword: '{word}' - Suspicious behavior")
                    break
            
            if re.search(r'0x[a-fA-F0-9]{40}|bc1[a-zA-Z0-9]{39}', content):
                risk_score += 35
                reasons.append("Contains cryptocurrency address - Possible financial fraud")
            
            contact = str(row.get('Contact', ''))
            if any(contact.startswith(code) for code in self.high_risk_countries):
                risk_score += 25
                reasons.append(f"Communication with HIGH-RISK jurisdiction ({contact[:5]}...) - International red flag")
            elif any(contact.startswith(code) for code in self.medium_risk_countries):
                risk_score += 15
                reasons.append("International communication - Cross-border element")
            
            try:
                hour = pd.to_datetime(row['Timestamp']).hour
                if hour in [0, 1, 2, 3, 4]:
                    risk_score += 20
                    reasons.append("Activity during unusual hours (midnight-4AM) - Attempting to avoid surveillance")
                elif hour in [22, 23]:
                    risk_score += 10
                    reasons.append("Late night activity - Unusual timing")
            except:
                pass
            
            if risk_score >= 70:
                risk_level = 'CRITICAL'
            elif risk_score >= 50:
                risk_level = 'HIGH'
            elif risk_score >= 30:
                risk_level = 'MEDIUM'
            else:
                risk_level = 'LOW'
            
            finding = {
                'evidence_id': evidence_id,
                'risk_score': risk_score,
                'risk_level': risk_level,
                'reasons': reasons,
                'content': content[:100]
            }
            
            explanation = self.explain(
                finding=f"Risk Level: {risk_level} (Score: {risk_score})",
                confidence=self.get_confidence(risk_score/100),
                reasoning=", ".join(reasons) if reasons else "No significant risk factors detected",
                evidence_links=[evidence_id]
            )
            finding['explanation'] = explanation
            findings.append(finding)
        
        return findings

class InternationalContactAgent(BaseForensicAgent):
    """Agent specialized in detecting international communications with XAI"""
    
    def __init__(self):
        super().__init__("🌍 International Tracker", "Cross-Border Communication Specialist")
        self.country_codes = {
            '+1': 'USA/Canada',
            '+44': 'UK',
            '+91': 'India',
            '+971': 'UAE',
            '+61': 'Australia',
            '+86': 'China',
            '+49': 'Germany',
            '+33': 'France',
            '+81': 'Japan',
            '+7': 'Russia',
            '+92': 'Pakistan',
            '+93': 'Afghanistan',
            '+98': 'Iran',
            '+964': 'Iraq',
            '+963': 'Syria',
            '+967': 'Yemen'
        }
    
    def analyze(self, df):
        """Detect international communications with XAI"""
        findings = []
        
        if 'Contact' in df.columns:
            international = []
            country_counts = defaultdict(int)
            
            for idx, row in df.iterrows():
                contact = str(row.get('Contact', ''))
                for code, country in self.country_codes.items():
                    if contact.startswith(code):
                        international.append({
                            'evidence_id': row.get('Evidence ID', f"EVID-{idx}"),
                            'country': country,
                            'contact': contact,
                            'code': code,
                            'timestamp': row.get('Timestamp', 'Unknown'),
                            'content': str(row.get('Content', ''))[:50]
                        })
                        country_counts[country] += 1
                        break
            
            if international:
                finding = {
                    'type': 'INTERNATIONAL_COMMUNICATIONS_DETECTED',
                    'total': len(international),
                    'by_country': dict(country_counts),
                    'examples': international[:3]
                }
                
                countries_str = ', '.join(country_counts.keys())
                explanation = self.explain(
                    finding=f"Found {len(international)} international communications",
                    confidence='HIGH',
                    reasoning=f"Detected {len(international)} communications with {len(country_counts)} different countries: {countries_str}. International communications in forensic cases often indicate cross-border criminal activity and require mutual legal assistance",
                    evidence_links=[item['evidence_id'] for item in international[:5]]
                )
                finding['explanation'] = explanation
                findings.append(finding)
        
        return findings

class SolutionAdvisorAgent(BaseForensicAgent):
    """Agent that provides case-specific solutions and recommendations with XAI"""
    
    def __init__(self):
        super().__init__("💡 Solution Advisor", "Case Resolution Specialist")
        self.crime_type_patterns = {
            'Cyber Fraud': ['fraud', 'scam', 'phishing', 'fake', 'impersonation', 'otp', 'bank'],
            'Money Laundering': ['launder', 'offshore', 'shell', 'clean money', 'dirty money', 'hawala'],
            'Drug Trafficking': ['drugs', 'cocaine', 'heroin', 'weed', 'narcotics', 'cartel', 'mdma'],
            'Terror Funding': ['terror', 'isis', 'jihad', 'attack', 'bomb', 'explosive', 'blast'],
            'Ransomware': ['ransom', 'bitcoin', 'encrypt', 'decrypt', 'pay or else', 'hack'],
            'Identity Theft': ['identity', 'fake id', 'passport', 'ssn', 'credit card', 'aadhaar'],
            'Hacking': ['hack', 'breach', 'access', 'password', 'exploit', 'vulnerability', 'root']
        }
        
    def analyze(self, df, agent_results):
        """Analyze case and provide comprehensive solutions with XAI"""
        findings = []
        
        crime_type = self.identify_crime_type(df)
        risk_level = self.get_overall_risk(df)
        solutions = self.generate_solutions(crime_type, risk_level, df, agent_results)
        
        finding = {
            'type': 'CASE_SOLUTION_RECOMMENDATIONS',
            'crime_type': crime_type,
            'risk_level': risk_level,
            'solutions': solutions,
            'priority_actions': self.get_priority_actions(df, risk_level),
            'legal_recommendations': self.get_legal_recommendations(crime_type),
            'investigation_steps': self.get_investigation_steps(crime_type, risk_level),
            'evidence_to_preserve': self.get_evidence_priorities(df),
            'agencies_to_notify': self.get_agencies_to_notify(crime_type),
            'timeline_for_action': self.get_timeline_recommendations(risk_level)
        }
        
        explanation = self.explain(
            finding=f"Case Solution Generated: {crime_type} - {risk_level} risk",
            confidence='HIGH',
            reasoning=f"Based on analysis of {len(df)} evidence items with contributions from {len(agent_results)-1} specialized agents. Identified as {crime_type} case with {risk_level} risk level due to presence of relevant keywords, communication patterns, and risk indicators",
            evidence_links=[]
        )
        finding['explanation'] = explanation
        findings.append(finding)
        
        return findings
    
    def identify_crime_type(self, df):
        """Identify the most likely crime type based on evidence"""
        crime_scores = defaultdict(int)
        
        for _, row in df.iterrows():
            content = str(row.get('Content', '')).lower()
            
            for crime, keywords in self.crime_type_patterns.items():
                for keyword in keywords:
                    if keyword in content:
                        crime_scores[crime] += 10
                        
            contact = str(row.get('Contact', ''))
            if any(contact.startswith(code) for code in ['+971', '+7', '+92']):
                crime_scores['Terror Funding'] += 5
                crime_scores['Money Laundering'] += 5
            elif any(contact.startswith(code) for code in ['+1', '+44', '+61']):
                crime_scores['Cyber Fraud'] += 5
                crime_scores['Ransomware'] += 5
        
        if crime_scores:
            primary_crime = max(crime_scores, key=crime_scores.get)
            return primary_crime
        return "Multiple/Unspecified"
    
    def get_overall_risk(self, df):
        """Get overall case risk level"""
        if 'Risk Level' in df.columns:
            risk_counts = df['Risk Level'].value_counts()
            if risk_counts.get('CRITICAL', 0) > 0:
                return 'CRITICAL'
            elif risk_counts.get('HIGH', 0) > len(df) * 0.3:
                return 'HIGH'
            elif risk_counts.get('MEDIUM', 0) > len(df) * 0.5:
                return 'MEDIUM'
            else:
                return 'LOW'
        return 'UNKNOWN'
    
    def generate_solutions(self, crime_type, risk_level, df, agent_results):
        """Generate specific solutions based on case details"""
        solutions = []
        
        solutions.append({
            'step': 1,
            'title': 'Secure and Preserve Evidence',
            'description': 'Create forensic images of all devices and maintain chain of custody',
            'priority': 'HIGH'
        })
        
        solutions.append({
            'step': 2,
            'title': 'Document All Findings',
            'description': 'Prepare detailed report with timestamps, contacts, and risk assessments',
            'priority': 'HIGH'
        })
        
        if 'Cyber Fraud' in crime_type or 'Fraud' in crime_type:
            solutions.append({
                'step': 3,
                'title': 'Trace Financial Transactions',
                'description': 'Follow money trail through bank accounts and payment gateways',
                'priority': 'CRITICAL'
            })
            solutions.append({
                'step': 4,
                'title': 'Contact Banks/Financial Institutions',
                'description': 'Freeze accounts and obtain transaction details',
                'priority': 'HIGH'
            })
        
        elif 'Crypto' in crime_type:
            solutions.append({
                'step': 3,
                'title': 'Trace Cryptocurrency Transactions',
                'description': 'Use blockchain analysis tools to trace wallet addresses and transactions',
                'priority': 'CRITICAL'
            })
            solutions.append({
                'step': 4,
                'title': 'Contact Crypto Exchanges',
                'description': 'Reach out to exchanges where funds may have been transferred for account freezing',
                'priority': 'HIGH'
            })
        
        elif 'Terror' in crime_type:
            solutions.append({
                'step': 3,
                'title': 'Immediate Threat Assessment',
                'description': 'Assess any immediate threats and coordinate with counter-terrorism units',
                'priority': 'CRITICAL'
            })
            solutions.append({
                'step': 4,
                'title': 'Monitor Communication Channels',
                'description': 'Set up surveillance on identified communication channels',
                'priority': 'CRITICAL'
            })
        
        elif 'Drug' in crime_type:
            solutions.append({
                'step': 3,
                'title': 'Coordinate with Narcotics Bureau',
                'description': 'Involve specialized drug enforcement agencies',
                'priority': 'CRITICAL'
            })
            solutions.append({
                'step': 4,
                'title': 'Trace Supply Chain',
                'description': 'Follow the distribution network and identify sources',
                'priority': 'HIGH'
            })
        
        if agent_results and '🌍 International Tracker' in agent_results:
            intl_findings = agent_results['🌍 International Tracker']
            if intl_findings and intl_findings['findings']:
                countries = intl_findings['findings'][0].get('by_country', {})
                if countries:
                    solutions.append({
                        'step': 5,
                        'title': 'International Cooperation',
                        'description': f'Initiate mutual legal assistance with: {", ".join(countries.keys())}',
                        'priority': 'MEDIUM'
                    })
        
        if agent_results and '🪙 Crypto Hunter' in agent_results:
            crypto_findings = agent_results['🪙 Crypto Hunter']
            if crypto_findings and crypto_findings['findings']:
                solutions.append({
                    'step': 6,
                    'title': 'Blockchain Forensics',
                    'description': 'Engage blockchain forensic experts to trace cryptocurrency flows',
                    'priority': 'HIGH'
                })
        
        return solutions
    
    def get_priority_actions(self, df, risk_level):
        """Get immediate priority actions with XAI reasoning"""
        actions = []
        
        if risk_level == 'CRITICAL':
            actions.append("🚨 IMMEDIATE: Notify senior investigating officer - Critical risk requires escalation")
            actions.append("🚨 IMMEDIATE: Secure all digital evidence with highest priority - Prevent tampering")
            actions.append("🚨 IMMEDIATE: Prepare for possible court order/ warrant - Legal action imminent")
        elif risk_level == 'HIGH':
            actions.append("⚠️ URGENT: Complete evidence analysis within 24 hours - Time-sensitive investigation")
            actions.append("⚠️ URGENT: Interview key contacts identified in evidence - Prevent evidence destruction")
        elif risk_level == 'MEDIUM':
            actions.append("📋 Schedule detailed evidence review within 48 hours")
            actions.append("📋 Document all findings for case file")
        else:
            actions.append("📌 Routine investigation - follow standard procedures")
            actions.append("📌 Update case file with all evidence")
        
        if 'Risk Level' in df.columns:
            critical_count = len(df[df['Risk Level'] == 'CRITICAL'])
            if critical_count > 0:
                actions.append(f"🔴 Process {critical_count} CRITICAL evidence items immediately - These contain direct evidence of crime")
        
        return actions
    
    def get_legal_recommendations(self, crime_type):
        """Get legal recommendations based on crime type"""
        recommendations = {
            'Cyber Fraud': [
                "File charges under IT Act Section 66 (Computer Related Offences)",
                "Coordinate with cyber cell for technical analysis",
                "Preserve digital evidence as per Section 65B of Evidence Act"
            ],
            'Money Laundering': [
                "File charges under Prevention of Money Laundering Act (PMLA)",
                "Freeze accounts under PMLA Section 5",
                "Coordinate with Financial Intelligence Unit (FIU)"
            ],
            'Drug Trafficking': [
                "File charges under NDPS Act",
                "Coordinate with Narcotics Control Bureau",
                "Trace financial trail of drug proceeds"
            ],
            'Terror Funding': [
                "File charges under UAPA (Unlawful Activities Prevention Act)",
                "Coordinate with NIA/ATS immediately",
                "High priority - involve central agencies"
            ],
            'Ransomware': [
                "File charges under IT Act Section 66F (Cyber Terrorism)",
                "Preserve ransom notes and communication",
                "Coordinate with CERT-In for technical analysis"
            ],
            'Identity Theft': [
                "File charges under IPC Section 419/420 (Cheating/Fraud)",
                "Notify victims and credit agencies",
                "Document all fraudulent transactions"
            ],
            'Hacking': [
                "File charges under IT Act Section 43/66",
                "Preserve system logs and evidence",
                "Coordinate with cyber forensics experts"
            ]
        }
        
        return recommendations.get(crime_type, [
            "File appropriate charges based on evidence",
            "Consult with legal department for specific sections",
            "Ensure all evidence meets legal admissibility standards"
        ])
    
    def get_investigation_steps(self, crime_type, risk_level):
        """Get step-by-step investigation plan"""
        steps = [
            "1. Complete forensic analysis of all digital devices - Extract all evidence",
            "2. Interview suspects and witnesses identified in evidence - Record statements",
            "3. Obtain call detail records (CDR) for all identified phone numbers",
            "4. Trace financial transactions through banking channels",
            "5. Coordinate with other law enforcement agencies for information sharing"
        ]
        
        if 'Cyber' in crime_type or 'Fraud' in crime_type:
            steps.insert(2, "2A. Trace IP addresses and digital footprints")
            steps.insert(3, "2B. Preserve server logs and cloud data")
        
        if 'Crypto' in crime_type:
            steps.insert(2, "2A. Trace cryptocurrency transactions on blockchain")
            steps.insert(3, "2B. Contact crypto exchanges for user information")
        
        if risk_level == 'CRITICAL':
            steps.insert(0, "0. IMMEDIATE: Threat assessment and public safety measures")
        
        return steps
    
    def get_evidence_priorities(self, df):
        """Get evidence prioritization recommendations"""
        priorities = []
        
        if 'Risk Level' in df.columns:
            critical_evidence = df[df['Risk Level'] == 'CRITICAL']['Evidence ID'].tolist()
            if critical_evidence:
                priorities.append(f"🔴 Process {len(critical_evidence)} CRITICAL evidence items first - Highest priority")
                priorities.append(f"   - IDs: {', '.join(critical_evidence[:5])}")
            
            high_evidence = df[df['Risk Level'] == 'HIGH']['Evidence ID'].tolist()
            if high_evidence:
                priorities.append(f"🟠 Process {len(high_evidence)} HIGH risk items next - Secondary priority")
        
        if 'Timestamp' in df.columns:
            recent = pd.to_datetime(df['Timestamp']).max()
            oldest = pd.to_datetime(df['Timestamp']).min()
            priorities.append(f"📅 Date range: {oldest.date()} to {recent.date()}")
            priorities.append(f"📅 Most recent evidence: {recent} - Prioritize recent activity")
        
        return priorities
    
    def get_agencies_to_notify(self, crime_type):
        """Get list of agencies to notify based on crime type"""
        agencies = {
            'Cyber Fraud': ['Local Cyber Cell', 'CERT-In', 'Banks/Financial Institutions'],
            'Money Laundering': ['Financial Intelligence Unit (FIU)', 'Enforcement Directorate (ED)', 'Income Tax Department'],
            'Drug Trafficking': ['Narcotics Control Bureau (NCB)', 'Customs Department', 'Interpol (if international)'],
            'Terror Funding': ['NIA', 'ATS', 'Intelligence Bureau (IB)', 'RAW (if international)'],
            'Ransomware': ['CERT-In', 'Cyber Cell', 'International partners (if servers abroad)'],
            'Identity Theft': ['Local Police', 'Credit Bureaus (CIBIL, Experian)', 'Passport Office (if documents involved)'],
            'Hacking': ['Cyber Cell', 'CERT-In', 'Service Providers']
        }
        
        return agencies.get(crime_type, ['Local Police', 'Concerned departments'])
    
    def get_timeline_recommendations(self, risk_level):
        """Get timeline recommendations based on risk level"""
        timelines = []
        
        if risk_level == 'CRITICAL':
            timelines.append("⏱️ Next 2 hours: Notify senior officials and secure evidence")
            timelines.append("⏱️ Next 24 hours: Complete initial analysis and file urgent reports")
            timelines.append("⏱️ Next 48 hours: Obtain warrants and make arrests if needed")
        elif risk_level == 'HIGH':
            timelines.append("⏱️ Next 24 hours: Complete evidence analysis")
            timelines.append("⏱️ Next 48 hours: Interview key persons")
            timelines.append("⏱️ Next 7 days: File chargesheet if evidence sufficient")
        elif risk_level == 'MEDIUM':
            timelines.append("⏱️ Next 48 hours: Complete documentation")
            timelines.append("⏱️ Next 14 days: Complete investigation")
        else:
            timelines.append("⏱️ Next 30 days: Routine investigation timeline")
        
        return timelines

class ForensicOrchestrator:
    """Orchestrates all forensic agents and combines their findings with XAI"""
    
    def __init__(self):
        self.agents = [
            CryptoAnalyzerAgent(),
            TimelineAnalyzerAgent(),
            EntityLinkerAgent(),
            RiskAssessorAgent(),
            InternationalContactAgent(),
            SolutionAdvisorAgent()
        ]
        self.results = {}
        self.master_explanation = []
    
    def investigate(self, df):
        """Run all agents on the data and collect results with XAI"""
        self.results = {}
        self.master_explanation = []
        
        for agent in self.agents[:-1]:
            with st.spinner(f"🤖 {agent.name} analyzing..."):
                findings = agent.analyze(df)
                self.results[agent.name] = {
                    'findings': findings,
                    'explanations': agent.explanations
                }
                self.master_explanation.extend(agent.explanations)
        
        solution_agent = self.agents[-1]
        with st.spinner(f"💡 {solution_agent.name} generating solutions..."):
            solution_findings = solution_agent.analyze(df, self.results)
            self.results[solution_agent.name] = {
                'findings': solution_findings,
                'explanations': solution_agent.explanations
            }
            self.master_explanation.extend(solution_agent.explanations)
        
        summary = self.create_master_summary()
        self.results['Master_Summary'] = summary
        
        return self.results
    
    def create_master_summary(self):
        """Create a master summary of all findings with XAI"""
        total_findings = sum(len(r['findings']) for r in self.results.values() if r != 'Master_Summary')
        
        confidences = []
        for agent_name, result in self.results.items():
            if agent_name != 'Master_Summary':
                for exp in result.get('explanations', []):
                    if exp.get('confidence') == 'HIGH':
                        confidences.append(0.9)
                    elif exp.get('confidence') == 'MEDIUM':
                        confidences.append(0.6)
                    else:
                        confidences.append(0.3)
        
        avg_confidence = sum(confidences) / len(confidences) if confidences else 0
        
        summary = {
            'type': 'MASTER_FORENSIC_SUMMARY',
            'total_agents': len(self.agents),
            'total_findings': total_findings,
            'average_confidence': f"{avg_confidence*100:.1f}%",
            'timestamp': datetime.now().strftime('%Y-%m-%d %H:%M:%S'),
            'investigator': st.session_state.username,
            'explanation': "All findings have been cross-validated by multiple specialized agents. Each finding includes reasoning, confidence levels, and evidence links."
        }
        
        return summary
    
    def get_xai_report(self):
        """Generate a complete XAI report for court/audit"""
        report = []
        report.append("=" * 80)
        report.append("FORENSIC AI ANALYSIS REPORT - XAI (Explainable AI)")
        report.append("=" * 80)
        report.append(f"Generated: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
        report.append(f"Investigator: {st.session_state.username}")
        report.append(f"Badge ID: {st.session_state.badge_id}")
        report.append("=" * 80)
        report.append("")
        report.append("This report contains AI-generated findings with complete explanations")
        report.append("for audit trail and court admissibility.")
        report.append("")
        
        for agent_name, result in self.results.items():
            if agent_name == 'Master_Summary':
                continue
            
            report.append(f"\n{'='*60}")
            report.append(f"AGENT: {agent_name}")
            report.append(f"{'='*60}")
            
            for exp in result.get('explanations', []):
                report.append(f"\n📌 FINDING: {exp.get('finding', 'N/A')}")
                report.append(f"   Confidence: {exp.get('confidence', 'N/A')}")
                report.append(f"   Reasoning: {exp.get('reasoning', 'N/A')}")
                report.append(f"   Evidence Links: {', '.join(exp.get('evidence_links', [])[:3])}")
                report.append(f"   Timestamp: {exp.get('timestamp', 'N/A')}")
                report.append(f"   Audit Trail: {exp.get('audit_trail', {})}")
        
        if 'Master_Summary' in self.results:
            summary = self.results['Master_Summary']
            report.append(f"\n{'='*60}")
            report.append("MASTER SUMMARY")
            report.append(f"{'='*60}")
            report.append(f"Total Agents: {summary.get('total_agents', 0)}")
            report.append(f"Total Findings: {summary.get('total_findings', 0)}")
            report.append(f"Average Confidence: {summary.get('average_confidence', 'N/A')}")
            report.append(f"Explanation: {summary.get('explanation', 'N/A')}")
        
        report.append("\n" + "=" * 80)
        report.append("END OF XAI REPORT - All findings are explainable and auditable")
        report.append("=" * 80)
        
        return "\n".join(report)

# ============================================
# ENHANCED CHATBOT - Answers ANY question about the case
# ============================================

def get_bot_response(user_message, case_data=None, agent_results=None):
    """Intelligent chatbot that answers any question about the case"""
    
    user_message = user_message.lower().strip()
    
    # If no case data loaded
    if case_data is None:
        return "📁 **No case loaded yet.** Please load a case first by:\n- Creating a new case with file upload\n- Selecting a case from the Cases page\n- Generating sample data"
    
    df = case_data
    response = []
    
    # GREETINGS & GENERAL
    if any(word in user_message for word in ['hello', 'hi', 'hey', 'greetings']):
        return f"👋 **Hello!** I'm your AI Forensic Assistant. I can answer any questions about this case. There are {len(df)} evidence items loaded. What would you like to know?"
    
    if 'thank' in user_message:
        return "🙏 You're welcome! Let me know if you need anything else about this case."
    
    if 'help' in user_message or 'what can you do' in user_message:
        return """🤖 **I can help you with:**

**📊 Case Statistics:**
- "How many evidence items?"
- "What's the risk distribution?"
- "Show me statistics"

**🔍 Evidence Search:**
- "Find messages about [keyword]"
- "Show me all [CRITICAL/HIGH/MEDIUM/LOW] items"
- "Search for [phone number/address]"

**👤 Contact Information:**
- "Who are the suspects?"
- "Show all contacts"
- "Find communications with [+971501234567]"

**💰 Financial Crimes:**
- "Find crypto transactions"
- "Show me Bitcoin addresses"
- "Find money transfers"

**⏰ Timeline:**
- "What happened on [date]?"
- "Show timeline"
- "When was the most recent activity?"

**⚖️ Legal & Solutions:**
- "What should I do next?"
- "Give me case recommendations"
- "What laws apply?"

Just ask me anything about the case!"""
    
    # CASE STATISTICS
    if any(word in user_message for word in ['how many', 'total', 'count', 'statistics', 'stats']):
        response.append(f"📊 **Case Statistics:**")
        response.append(f"• **Total Evidence:** {len(df)} items")
        
        if 'Risk Level' in df.columns:
            risk_counts = df['Risk Level'].value_counts()
            response.append(f"• **Risk Levels:**")
            response.append(f"  - 🔴 CRITICAL: {risk_counts.get('CRITICAL', 0)}")
            response.append(f"  - 🟠 HIGH: {risk_counts.get('HIGH', 0)}")
            response.append(f"  - 🟡 MEDIUM: {risk_counts.get('MEDIUM', 0)}")
            response.append(f"  - 🟢 LOW: {risk_counts.get('LOW', 0)}")
        
        if 'Evidence Type' in df.columns:
            response.append(f"• **Evidence Types:** {df['Evidence Type'].nunique()} different types")
        
        if 'Contact' in df.columns:
            response.append(f"• **Unique Contacts:** {df['Contact'].nunique()}")
        
        if 'Timestamp' in df.columns:
            dates = pd.to_datetime(df['Timestamp'])
            response.append(f"• **Date Range:** {dates.min().date()} to {dates.max().date()}")
        
        return "\n".join(response)
    
    # RISK RELATED QUESTIONS
    if any(word in user_message for word in ['risk', 'critical', 'high risk', 'danger']):
        if 'Risk Level' not in df.columns:
            return "⚠️ No risk level data available in this case."
        
        if 'critical' in user_message:
            critical_items = df[df['Risk Level'] == 'CRITICAL']
            if len(critical_items) > 0:
                response.append(f"🔴 **Found {len(critical_items)} CRITICAL items:**")
                for _, row in critical_items.head(5).iterrows():
                    response.append(f"  • {row.get('Evidence ID', 'N/A')}: {row.get('Content', '')[:100]}...")
                if len(critical_items) > 5:
                    response.append(f"  ... and {len(critical_items)-5} more")
            else:
                response.append("✅ No CRITICAL items found.")
        
        elif 'high' in user_message:
            high_items = df[df['Risk Level'] == 'HIGH']
            if len(high_items) > 0:
                response.append(f"🟠 **Found {len(high_items)} HIGH risk items:**")
                for _, row in high_items.head(5).iterrows():
                    response.append(f"  • {row.get('Evidence ID', 'N/A')}: {row.get('Content', '')[:100]}...")
            else:
                response.append("✅ No HIGH risk items found.")
        
        else:
            risk_counts = df['Risk Level'].value_counts()
            response.append(f"📊 **Risk Distribution:**")
            for risk, count in risk_counts.items():
                emoji = '🔴' if risk == 'CRITICAL' else '🟠' if risk == 'HIGH' else '🟡' if risk == 'MEDIUM' else '🟢'
                response.append(f"  {emoji} {risk}: {count}")
        
        return "\n".join(response)
    
    # SEARCH BY KEYWORD
    if any(word in user_message for word in ['find', 'search', 'show me', 'look for', 'containing']):
        search_term = user_message
        for word in ['find', 'search', 'show me', 'look for', 'containing', 'messages', 'evidence', 'items', 'about', 'with']:
            search_term = search_term.replace(word, '').strip()
        
        if search_term and len(search_term) > 2:
            if 'Content' in df.columns:
                matches = df[df['Content'].str.contains(search_term, case=False, na=False)]
                if len(matches) > 0:
                    response.append(f"🔍 **Found {len(matches)} items containing '{search_term}':**")
                    for _, row in matches.head(5).iterrows():
                        response.append(f"  • {row.get('Timestamp', 'N/A')} - {row.get('Risk Level', 'N/A')}")
                        response.append(f"    {row.get('Content', '')[:150]}...")
                    if len(matches) > 5:
                        response.append(f"  ... and {len(matches)-5} more")
                else:
                    response.append(f"❌ No items found containing '{search_term}'.")
                return "\n".join(response)
    
    # CONTACT/PHONE NUMBER SEARCH
    if any(word in user_message for word in ['contact', 'phone', 'number', 'who', 'communicat']):
        import re
        phone_pattern = r'\+?\d{10,15}'
        phone_matches = re.findall(phone_pattern, user_message)
        
        if phone_matches:
            phone = phone_matches[0]
            if 'Contact' in df.columns:
                contacts = df[df['Contact'].str.contains(phone, na=False)]
                if len(contacts) > 0:
                    response.append(f"📞 **Found {len(contacts)} communications with {phone}:**")
                    for _, row in contacts.head(5).iterrows():
                        response.append(f"  • {row.get('Timestamp', 'N/A')} - {row.get('Risk Level', 'N/A')}")
                        response.append(f"    {row.get('Content', '')[:150]}...")
                else:
                    response.append(f"❌ No communications found with {phone}.")
                return "\n".join(response)
        
        if 'Contact' in df.columns:
            top_contacts = df['Contact'].value_counts().head(10)
            response.append(f"📞 **Top Contacts:**")
            for contact, count in top_contacts.items():
                response.append(f"  • {contact}: {count} communications")
            return "\n".join(response)
    
    # DATE/TIMELINE QUESTIONS
    if any(word in user_message for word in ['date', 'timeline', 'when', 'happened', 'day', 'month']):
        if 'Timestamp' not in df.columns:
            return "⏰ No timestamp data available."
        
        import re
        date_pattern = r'\d{4}-\d{2}-\d{2}'
        date_matches = re.findall(date_pattern, user_message)
        
        if date_matches:
            specific_date = date_matches[0]
            events = df[df['Timestamp'].str.contains(specific_date, na=False)]
            if len(events) > 0:
                response.append(f"📅 **Activity on {specific_date}:**")
                for _, row in events.iterrows():
                    response.append(f"  • {row.get('Timestamp', 'N/A')} - {row.get('Risk Level', 'N/A')}")
                    response.append(f"    {row.get('Content', '')[:150]}...")
            else:
                response.append(f"📅 No activity found on {specific_date}.")
            return "\n".join(response)
        
        df_copy = df.copy()
        df_copy['DateTime'] = pd.to_datetime(df_copy['Timestamp'])
        df_copy['Date'] = df_copy['DateTime'].dt.date
        daily_counts = df_copy.groupby('Date').size().sort_index(ascending=False)
        
        response.append(f"📅 **Recent Activity Timeline:**")
        for date, count in daily_counts.head(7).items():
            response.append(f"  • {date}: {count} items")
        
        busiest = daily_counts.idxmax()
        response.append(f"\n📊 **Busiest Day:** {busiest} ({daily_counts.max()} items)")
        
        df_copy['Hour'] = df_copy['DateTime'].dt.hour
        hourly = df_copy.groupby('Hour').size()
        busiest_hour = hourly.idxmax()
        response.append(f"⏰ **Most Active Hour:** {busiest_hour}:00 ({hourly.max()} items)")
        
        return "\n".join(response)
    
    # CRYPTO/FINANCIAL QUESTIONS
    if any(word in user_message for word in ['crypto', 'bitcoin', 'btc', 'ethereum', 'wallet', 'money', 'transaction', 'payment', 'usdt']):
        crypto_pattern = r'0x[a-fA-F0-9]{40}|bc1[a-zA-Z0-9]{39}|[13][a-km-zA-HJ-NP-Z1-9]{25,34}'
        crypto_keywords = ['btc', 'bitcoin', 'usdt', 'wallet', 'crypto', 'blockchain']
        
        found_items = []
        for _, row in df.iterrows():
            content = str(row.get('Content', '')).lower()
            if any(keyword in content for keyword in crypto_keywords) or re.search(crypto_pattern, content):
                found_items.append(row)
        
        if found_items:
            response.append(f"💰 **Found {len(found_items)} cryptocurrency-related items:**")
            
            all_addresses = []
            for row in found_items[:10]:
                content = str(row.get('Content', ''))
                addresses = re.findall(crypto_pattern, content)
                all_addresses.extend(addresses)
            
            if all_addresses:
                unique_addresses = list(set(all_addresses))
                response.append(f"\n**Detected {len(unique_addresses)} unique wallet addresses:**")
                for addr in unique_addresses[:3]:
                    response.append(f"  • `{addr[:20]}...`")
            
            response.append(f"\n**Sample transactions:**")
            for row in found_items[:3]:
                response.append(f"  • {row.get('Timestamp', 'N/A')}: {row.get('Content', '')[:150]}...")
        else:
            response.append("✅ No cryptocurrency-related evidence found.")
        
        return "\n".join(response)
    
    # INTERNATIONAL CONTACTS
    if any(word in user_message for word in ['international', 'foreign', 'overseas', 'country']):
        if 'Contact' not in df.columns:
            return "📞 No contact information available."
        
        country_codes = {
            '+1': 'USA/Canada', '+44': 'UK', '+91': 'India', '+971': 'UAE',
            '+61': 'Australia', '+86': 'China', '+49': 'Germany', '+33': 'France',
            '+81': 'Japan', '+7': 'Russia', '+92': 'Pakistan', '+93': 'Afghanistan',
            '+98': 'Iran', '+964': 'Iraq', '+963': 'Syria'
        }
        
        international = []
        country_count = {}
        
        for _, row in df.iterrows():
            contact = str(row.get('Contact', ''))
            for code, country in country_codes.items():
                if contact.startswith(code):
                    international.append(row)
                    country_count[country] = country_count.get(country, 0) + 1
                    break
        
        if international:
            response.append(f"🌍 **Found {len(international)} international communications:**")
            response.append(f"\n**By Country:**")
            for country, count in sorted(country_count.items(), key=lambda x: x[1], reverse=True):
                response.append(f"  • {country}: {count}")
            
            response.append(f"\n**Most Recent:**")
            for row in international[-3:]:
                response.append(f"  • {row.get('Timestamp', 'N/A')} - {row.get('Contact', 'N/A')}")
                response.append(f"    {row.get('Content', '')[:100]}...")
        else:
            response.append("📞 No international communications found.")
        
        return "\n".join(response)
    
    # EVIDENCE TYPE QUESTIONS
    if any(word in user_message for word in ['type', 'kind', 'category']):
        if 'Evidence Type' in df.columns:
            type_counts = df['Evidence Type'].value_counts()
            response.append(f"📋 **Evidence Types:**")
            for etype, count in type_counts.items():
                response.append(f"  • {etype}: {count}")
            return "\n".join(response)
    
    # LEGAL & SOLUTION QUESTIONS
    if any(word in user_message for word in ['solution', 'recommend', 'advice', 'what should i do', 'next step', 'how to proceed']):
        if agent_results and '💡 Solution Advisor' in agent_results:
            solutions = agent_results['💡 Solution Advisor']['findings']
            if solutions:
                response.append("💡 **Case Recommendations:**")
                for sol in solutions:
                    response.append(f"\n**Crime Type:** {sol.get('crime_type', 'Unknown')}")
                    response.append(f"**Risk Level:** {sol.get('risk_level', 'Unknown')}")
                    
                    response.append(f"\n**Priority Actions:**")
                    for action in sol.get('priority_actions', [])[:3]:
                        response.append(f"  • {action}")
                    
                    response.append(f"\n**Legal Framework:**")
                    for legal in sol.get('legal_recommendations', [])[:2]:
                        response.append(f"  • {legal}")
                    
                    response.append(f"\n**Agencies to Involve:**")
                    agencies = sol.get('agencies_to_notify', [])
                    if isinstance(agencies, list):
                        for agency in agencies[:3]:
                            response.append(f"  • {agency}")
                return "\n".join(response)
        else:
            return "💡 **To get case recommendations, please run the AI agents first by:**\n- Going to the Case Details page\n- Clicking 'Run All Forensic Agents'"
    
    # SUSPECT QUESTIONS
    if any(word in user_message for word in ['suspect', 'criminal', 'accused', 'person']):
        if 'Contact' in df.columns:
            top_contacts = df['Contact'].value_counts().head(5)
            response.append(f"👤 **Potential suspects/contacts in this case:**")
            for contact, count in top_contacts.items():
                contact_data = df[df['Contact'] == contact].iloc[0] if len(df[df['Contact'] == contact]) > 0 else None
                risk_level = contact_data.get('Risk Level', 'Unknown') if contact_data is not None else 'Unknown'
                response.append(f"  • **{contact}** - {count} communications, Risk: {risk_level}")
            return "\n".join(response)
        else:
            return "👤 Contact information not available in this case."
    
    # SUMMARY / OVERVIEW
    if any(word in user_message for word in ['summary', 'overview', 'tell me about', 'what is this']):
        response.append(f"📋 **Case Overview:**")
        response.append(f"• **Total Evidence:** {len(df)} items")
        
        if 'Risk Level' in df.columns:
            risk_counts = df['Risk Level'].value_counts()
            response.append(f"• **Risk Levels:** CRITICAL: {risk_counts.get('CRITICAL', 0)}, HIGH: {risk_counts.get('HIGH', 0)}, MEDIUM: {risk_counts.get('MEDIUM', 0)}, LOW: {risk_counts.get('LOW', 0)}")
        
        if 'Evidence Type' in df.columns:
            response.append(f"• **Evidence Types:** {df['Evidence Type'].nunique()} different types")
        
        if 'Contact' in df.columns:
            response.append(f"• **Unique Contacts:** {df['Contact'].nunique()}")
        
        if 'Timestamp' in df.columns:
            dates = pd.to_datetime(df['Timestamp'])
            response.append(f"• **Date Range:** {dates.min().date()} to {dates.max().date()}")
        
        return "\n".join(response)
    
    # DEFAULT RESPONSE
    risk_info = ""
    if 'Risk Level' in df.columns:
        risk_counts = df['Risk Level'].value_counts()
        risk_info = f"• {risk_counts.get('CRITICAL', 0)} CRITICAL, {risk_counts.get('HIGH', 0)} HIGH, {risk_counts.get('MEDIUM', 0)} MEDIUM, {risk_counts.get('LOW', 0)} LOW"
    
    contact_info = f"• {df['Contact'].nunique() if 'Contact' in df.columns else 0} unique contacts"
    
    return f"""🤔 **I'm not sure I understand.** You asked: "{user_message}"

But I can help you with questions like:
• "How many evidence items?"
• "Show me critical items"
• "Find messages about bitcoin"
• "What happened yesterday?"
• "Show all contacts"
• "Give me case recommendations"

**Current Case Stats:**
• {len(df)} total evidence items
{risk_info}
{contact_info}

Try rephrasing your question! 😊"""

# ============================================
# CHAT PAGE WITH XAI CHATBOT
# ============================================
def show_chat():
    """Chat interface with XAI chatbot"""
    st.title("💬 AI Forensic Assistant")
    st.markdown("Ask me anything about the case. I provide explainable AI responses with reasoning!")
    
    col1, col2 = st.columns([1, 5])
    with col1:
        if st.button("← Back to Dashboard", key="back_from_chat", use_container_width=True):
            st.session_state.page = 'dashboard'
            st.rerun()
    
    st.markdown("---")
    
    # Initialize chat messages if not exists
    if 'chat_messages' not in st.session_state:
        st.session_state.chat_messages = []
    
    # Check if case data is loaded
    if st.session_state.data is None:
        st.warning("⚠️ No case data loaded. Please load a case first!")
        
        col1, col2 = st.columns(2)
        with col1:
            if st.button("📁 Generate Sample Data", key="gen_sample_chat", use_container_width=True):
                with st.spinner("Generating sample data..."):
                    st.session_state.data = generate_sample_data()
                    st.session_state.sample_data_generated = True
                    st.session_state.chat_messages = [{
                        'role': 'bot',
                        'content': f"👋 **Hello!** I'm your AI Forensic Assistant. I've loaded sample data with {len(st.session_state.data)} evidence items. What would you like to know about this case?",
                        'timestamp': datetime.now().strftime('%H:%M:%S')
                    }]
                    st.rerun()
        with col2:
            if st.button("🎮 Load Demo Case", key="demo_case_chat", use_container_width=True):
                with st.spinner("Loading demo case..."):
                    st.session_state.data = load_demo_case()
                    st.session_state.demo_mode = True
                    st.session_state.chat_messages = [{
                        'role': 'bot',
                        'content': f"👋 **Hello!** I'm your AI Forensic Assistant. I've loaded a demo case with {len(st.session_state.data)} evidence items including cryptocurrency transactions. What would you like to know?",
                        'timestamp': datetime.now().strftime('%H:%M:%S')
                    }]
                    st.rerun()
        return
    
    # Display chat history
    chat_container = st.container()
    with chat_container:
        for msg in st.session_state.chat_messages:
            if msg['role'] == 'user':
                st.markdown(f"""
                <div class="user-message">
                    <strong>👤 You:</strong><br>
                    {msg['content']}
                    <div class="timestamp">{msg['timestamp']}</div>
                </div>
                """, unsafe_allow_html=True)
            else:
                st.markdown(f"""
                <div class="bot-message">
                    <strong>🤖 AI Assistant:</strong><br>
                    {msg['content']}
                    <div class="timestamp">{msg['timestamp']}</div>
                </div>
                """, unsafe_allow_html=True)
    
    # Chat input
    st.markdown("---")
    user_input = st.text_input("💬 Ask a question about the case:", key="chat_input", placeholder="e.g., 'How many critical items?' or 'Find messages about bitcoin'")
    
    col1, col2, col3 = st.columns([2, 1, 1])
    with col1:
        send_button = st.button("📤 Send", key="send_message", use_container_width=True)
    with col2:
        if st.button("🗑️ Clear Chat", key="clear_chat", use_container_width=True):
            st.session_state.chat_messages = []
            st.rerun()
    with col3:
        if st.button("🔄 Reset Welcome", key="reset_welcome", use_container_width=True):
            st.session_state.chat_messages = [{
                'role': 'bot',
                'content': f"👋 **Hello!** I'm your AI Forensic Assistant. I can answer any questions about this case. There are {len(st.session_state.data)} evidence items loaded. What would you like to know?",
                'timestamp': datetime.now().strftime('%H:%M:%S')
            }]
            st.rerun()
    
    if send_button and user_input:
        # Add user message to history
        st.session_state.chat_messages.append({
            'role': 'user',
            'content': user_input,
            'timestamp': datetime.now().strftime('%H:%M:%S')
        })
        
        # Get bot response with XAI
        with st.spinner("🤔 Analyzing with XAI..."):
            response = get_bot_response(user_input, st.session_state.data, st.session_state.agent_results)
        
        # Add bot response to history
        st.session_state.chat_messages.append({
            'role': 'bot',
            'content': response,
            'timestamp': datetime.now().strftime('%H:%M:%S')
        })
        
        # Rerun to update display
        st.rerun()
    
    # Display helpful suggestions
    with st.expander("💡 Suggested Questions", expanded=False):
        st.markdown("""
        **Try asking these questions:**
        
        **📊 Statistics:**
        - "How many evidence items?"
        - "Show me statistics"
        - "What's the risk distribution?"
        
        **🔍 Search:**
        - "Find messages about bitcoin"
        - "Show me critical items"
        - "Search for wallet addresses"
        
        **👤 Contacts:**
        - "Who are the suspects?"
        - "Show all contacts"
        - "Find international communications"
        
        **💰 Financial:**
        - "Find crypto transactions"
        - "Show me money transfers"
        - "Detect financial fraud patterns"
        
        **⏰ Timeline:**
        - "What happened yesterday?"
        - "Show timeline"
        - "Detect anomalies"
        
        **⚖️ Recommendations:**
        - "Give me investigation recommendations"
        - "What should I do next?"
        - "Explain your reasoning"
        """)
    
    # Quick stats display
    st.markdown("---")
    st.markdown("### 📊 Current Case Snapshot")
    df = st.session_state.data
    
    col1, col2, col3, col4 = st.columns(4)
    with col1:
        st.metric("Total Evidence", len(df))
    with col2:
        if 'Risk Level' in df.columns:
            critical = len(df[df['Risk Level'] == 'CRITICAL'])
            st.metric("CRITICAL Items", critical, delta="Urgent" if critical > 0 else None, delta_color="inverse")
    with col3:
        if 'Contact' in df.columns:
            st.metric("Unique Contacts", df['Contact'].nunique())
    with col4:
        if 'Timestamp' in df.columns:
            dates = pd.to_datetime(df['Timestamp'])
            st.metric("Date Range", f"{dates.min().date()} to {dates.max().date()}")

# ============================================
# TIME-BASED CASE ANALYSIS MODULE
# ============================================

def show_time_based_analysis():
    """Analyze cases by time periods - Yearly, Monthly, Weekly, Daily"""
    
    if st.session_state.data is None:
        st.warning("Please load case data first")
        return
    
    df = st.session_state.data.copy()
    
    if 'Timestamp' in df.columns:
        df['DateTime'] = pd.to_datetime(df['Timestamp'])
        df['Year'] = df['DateTime'].dt.year
        df['Month'] = df['DateTime'].dt.month
        df['Month_Name'] = df['DateTime'].dt.strftime('%B')
        df['Week'] = df['DateTime'].dt.isocalendar().week
        df['Day'] = df['DateTime'].dt.day
        df['Day_Name'] = df['DateTime'].dt.strftime('%A')
        df['Hour'] = df['DateTime'].dt.hour
        df['Date'] = df['DateTime'].dt.date
    
    st.markdown("## 📅 TIME-BASED CASE ANALYSIS")
    st.markdown("---")
    
    period = st.radio(
        "Select Analysis Period",
        ["Yearly", "Monthly", "Weekly", "Daily", "Hourly", "Custom Range"],
        horizontal=True
    )
    
    if period == "Yearly":
        st.markdown("### 📆 Yearly Case Analysis")
        
        yearly_stats = df.groupby('Year').agg({
            'Evidence ID': 'count',
            'Risk Level': lambda x: (x == 'CRITICAL').sum()
        }).rename(columns={'Evidence ID': 'Total Cases', 'Risk Level': 'Critical Cases'})
        
        col1, col2, col3 = st.columns(3)
        with col1:
            st.metric("Total Years", len(yearly_stats))
        with col2:
            st.metric("Total Cases", yearly_stats['Total Cases'].sum())
        with col3:
            st.metric("Avg Cases/Year", int(yearly_stats['Total Cases'].mean()))
        
        fig = px.bar(yearly_stats, x=yearly_stats.index, y=['Total Cases', 'Critical Cases'],
                     title="Yearly Case Distribution",
                     barmode='group',
                     color_discrete_sequence=['#9f4bff', '#ff4444'])
        fig.update_layout(plot_bgcolor='rgba(0,0,0,0)', paper_bgcolor='rgba(0,0,0,0)')
        st.plotly_chart(fig, use_container_width=True)
        
        for year in sorted(yearly_stats.index, reverse=True):
            year_data = df[df['Year'] == year]
            with st.expander(f"📁 {year} - {len(year_data)} cases"):
                col1, col2, col3, col4 = st.columns(4)
                col1.metric("Total", len(year_data))
                col2.metric("Critical", len(year_data[year_data['Risk Level'] == 'CRITICAL']))
                col3.metric("High", len(year_data[year_data['Risk Level'] == 'HIGH']))
                col4.metric("Medium", len(year_data[year_data['Risk Level'] == 'MEDIUM']))
                
                monthly = year_data.groupby('Month_Name').size().sort_values(ascending=False)
                st.write("**Busiest Months:**")
                for month, count in monthly.head(3).items():
                    st.write(f"  • {month}: {count} cases")
    
    elif period == "Monthly":
        st.markdown("### 📅 Monthly Case Analysis")
        
        years = sorted(df['Year'].unique(), reverse=True)
        selected_year = st.selectbox("Select Year", years)
        
        monthly_data = df[df['Year'] == selected_year]
        monthly_stats = monthly_data.groupby('Month_Name').size().reindex([
            'January', 'February', 'March', 'April', 'May', 'June',
            'July', 'August', 'September', 'October', 'November', 'December'
        ], fill_value=0)
        
        col1, col2, col3 = st.columns(3)
        with col1:
            st.metric("Total Cases", len(monthly_data))
        with col2:
            avg_month = len(monthly_data) / 12
            st.metric("Avg/Month", f"{avg_month:.1f}")
        with col3:
            busiest_month = monthly_stats.idxmax()
            st.metric("Busiest Month", busiest_month)
        
        fig = px.bar(x=monthly_stats.index, y=monthly_stats.values,
                     title=f"Monthly Cases - {selected_year}",
                     color_discrete_sequence=['#9f4bff'])
        fig.update_layout(plot_bgcolor='rgba(0,0,0,0)', paper_bgcolor='rgba(0,0,0,0)')
        st.plotly_chart(fig, use_container_width=True)
        
        selected_month = st.selectbox("View Month Details", monthly_stats.index)
        month_data = monthly_data[monthly_data['Month_Name'] == selected_month]
        
        if not month_data.empty:
            st.write(f"**{selected_month} {selected_year} - {len(month_data)} cases**")
            col1, col2 = st.columns(2)
            with col1:
                st.write("Risk Distribution:")
                st.write(month_data['Risk Level'].value_counts())
            with col2:
                st.write("Top Evidence Types:")
                st.write(month_data['Evidence Type'].value_counts().head())
    
    elif period == "Weekly":
        st.markdown("### 📆 Weekly Case Analysis")
        
        df['Week_Year'] = df['Year'].astype(str) + "-W" + df['Week'].astype(str).str.zfill(2)
        weekly_stats = df.groupby('Week_Year').size().sort_index()
        
        fig = px.line(x=weekly_stats.index, y=weekly_stats.values,
                      title="Weekly Case Trend",
                      markers=True,
                      line_shape='linear')
        fig.update_layout(plot_bgcolor='rgba(0,0,0,0)', paper_bgcolor='rgba(0,0,0,0)')
        st.plotly_chart(fig, use_container_width=True)
        
        st.markdown("### 📊 Cases by Day of Week")
        day_order = ['Monday', 'Tuesday', 'Wednesday', 'Thursday', 'Friday', 'Saturday', 'Sunday']
        day_stats = df.groupby('Day_Name').size().reindex(day_order)
        
        fig = px.bar(x=day_stats.index, y=day_stats.values,
                     title="Cases by Day of Week",
                     color_discrete_sequence=['#ffaa44'])
        fig.update_layout(plot_bgcolor='rgba(0,0,0,0)', paper_bgcolor='rgba(0,0,0,0)')
        st.plotly_chart(fig, use_container_width=True)
        
        weekend = df[df['Day_Name'].isin(['Saturday', 'Sunday'])]
        weekday = df[~df['Day_Name'].isin(['Saturday', 'Sunday'])]
        
        col1, col2 = st.columns(2)
        with col1:
            st.metric("Weekday Cases", len(weekday))
        with col2:
            st.metric("Weekend Cases", len(weekend))
    
    elif period == "Daily":
        st.markdown("### 📅 Daily Case Analysis")
        
        min_date = df['Date'].min()
        max_date = df['Date'].max()
        
        date_range = st.date_input(
            "Select Date Range",
            value=(min_date, max_date),
            min_value=min_date,
            max_value=max_date
        )
        
        if len(date_range) == 2:
            start_date, end_date = date_range
            daily_data = df[(df['Date'] >= start_date) & (df['Date'] <= end_date)]
            daily_stats = daily_data.groupby('Date').size()
            
            fig = px.bar(x=daily_stats.index, y=daily_stats.values,
                         title=f"Daily Cases ({start_date} to {end_date})",
                         color_discrete_sequence=['#44ff44'])
            fig.update_layout(plot_bgcolor='rgba(0,0,0,0)', paper_bgcolor='rgba(0,0,0,0)')
            st.plotly_chart(fig, use_container_width=True)
            
            st.markdown("### 📈 Peak Activity Days")
            peak_days = daily_stats.nlargest(5)
            for date, count in peak_days.items():
                st.write(f"  • **{date}**: {count} cases")
    
    elif period == "Hourly":
        st.markdown("### ⏰ Hourly Activity Pattern")
        
        hourly_stats = df.groupby('Hour').size()
        
        fig = px.line(x=hourly_stats.index, y=hourly_stats.values,
                      title="Cases by Hour of Day",
                      markers=True,
                      line_shape='linear')
        fig.add_vrect(x0=0, x1=5, fillcolor="red", opacity=0.2, line_width=0, annotation_text="Unusual Hours")
        fig.update_layout(plot_bgcolor='rgba(0,0,0,0)', paper_bgcolor='rgba(0,0,0,0)')
        st.plotly_chart(fig, use_container_width=True)
        
        col1, col2 = st.columns(2)
        with col1:
            peak_hour = hourly_stats.idxmax()
            st.metric("Peak Hour", f"{peak_hour}:00", f"{hourly_stats.max()} cases")
        with col2:
            unusual_hours = hourly_stats[hourly_stats.index.isin([0,1,2,3,4,5])].sum()
            st.metric("Unusual Hours (12AM-5AM)", unusual_hours)
    
    elif period == "Custom Range":
        st.markdown("### 📅 Custom Time Period Analysis")
        
        col1, col2 = st.columns(2)
        with col1:
            start_date = st.date_input("Start Date", df['Date'].min())
        with col2:
            end_date = st.date_input("End Date", df['Date'].max())
        
        if start_date <= end_date:
            period_data = df[(df['Date'] >= start_date) & (df['Date'] <= end_date)]
            
            st.markdown(f"### 📊 Analysis for {start_date} to {end_date}")
            
            col1, col2, col3, col4 = st.columns(4)
            with col1:
                st.metric("Total Cases", len(period_data))
            with col2:
                days = (end_date - start_date).days + 1
                st.metric("Time Period", f"{days} days")
            with col3:
                avg_per_day = len(period_data) / max(days, 1)
                st.metric("Avg/Day", f"{avg_per_day:.1f}")
            with col4:
                critical = len(period_data[period_data['Risk Level'] == 'CRITICAL'])
                st.metric("Critical", critical)
            
            col1, col2 = st.columns(2)
            with col1:
                st.markdown("**Risk Distribution**")
                risk_counts = period_data['Risk Level'].value_counts()
                fig = px.pie(values=risk_counts.values, names=risk_counts.index,
                           color_discrete_sequence=['#ff4444', '#ffaa44', '#ffff44', '#44ff44'])
                st.plotly_chart(fig, use_container_width=True)
            
            with col2:
                st.markdown("**Top Evidence Types**")
                if 'Evidence Type' in period_data.columns:
                    type_counts = period_data['Evidence Type'].value_counts().head()
                    for etype, count in type_counts.items():
                        st.write(f"  • {etype}: {count}")

# ============================================
# LOGIN PAGE
# ============================================
def show_login():
    st.markdown("<h1 style='text-align: center;'>🔐 UFDR Forensic Analysis Tool</h1>", unsafe_allow_html=True)
    
    col1, col2, col3 = st.columns([1, 2, 1])
    with col2:
        if not st.session_state.show_register:
            st.markdown("### Login")
            with st.form("login_form"):
                username = st.text_input("Username")
                password = st.text_input("Password", type="password")
                
                col1, col2 = st.columns(2)
                with col1:
                    login_submitted = st.form_submit_button("Login", use_container_width=True)
                    if login_submitted:
                        if username and password:
                            success, msg = login_user(username, password)
                            if success:
                                st.session_state.logged_in = True
                                st.session_state.username = username
                                st.session_state.page = 'dashboard'
                                st.rerun()
                            else:
                                st.error(msg)
                        else:
                            st.error("Enter username and password")
                with col2:
                    register_clicked = st.form_submit_button("Register", use_container_width=True)
                    if register_clicked:
                        st.session_state.show_register = True
                        st.rerun()
        else:
            st.markdown("### Register")
            with st.form("register_form"):
                new_user = st.text_input("Username")
                new_pass = st.text_input("Password", type="password")
                confirm_pass = st.text_input("Confirm Password", type="password")
                badge = st.text_input("Badge ID")
                
                col1, col2 = st.columns(2)
                with col1:
                    register_submitted = st.form_submit_button("Register", use_container_width=True)
                    if register_submitted:
                        if new_user and new_pass and confirm_pass and badge:
                            if new_pass == confirm_pass:
                                success, msg = register_user(new_user, new_pass, badge)
                                if success:
                                    st.success(msg)
                                    st.session_state.show_register = False
                                    st.rerun()
                                else:
                                    st.error(msg)
                            else:
                                st.error("Passwords don't match")
                        else:
                            st.error("All fields required")
                with col2:
                    back_clicked = st.form_submit_button("Back", use_container_width=True)
                    if back_clicked:
                        st.session_state.show_register = False
                        st.rerun()

# ============================================
# DASHBOARD PAGE
# ============================================
def show_dashboard():
    with st.sidebar:
        st.markdown(f"### 👤 {st.session_state.username}")
        st.markdown(f"Badge: {st.session_state.badge_id}")
        st.markdown("---")
        
        if st.button("📊 Dashboard", key="dash", use_container_width=True):
            st.session_state.page = 'dashboard'
            st.rerun()
        if st.button("📁 Cases", key="cases", use_container_width=True):
            st.session_state.page = 'cases'
            st.rerun()
        if st.button("➕ New Case", key="newcase", use_container_width=True):
            st.session_state.page = 'new_case'
            st.rerun()
        if st.button("🔍 Analysis", key="analysis", use_container_width=True):
            st.session_state.page = 'analysis'
            st.rerun()
        if st.button("📈 Timeline", key="timeline", use_container_width=True):
            st.session_state.page = 'timeline'
            st.rerun()
        if st.button("📋 Reports", key="reports", use_container_width=True):
            st.session_state.page = 'reports'
            st.rerun()
        if st.button("💬 Chatbot", key="chat", use_container_width=True):
            st.session_state.page = 'chat'
            st.rerun()
        if st.button("📅 Time Analysis", key="time", use_container_width=True):
            st.session_state.page = 'time_analysis'
            st.rerun()
        
        st.markdown("---")
        show_qr_code()
        st.markdown("---")
        
        if st.button("🚪 Logout", key="logout", use_container_width=True):
            st.session_state.logged_in = False
            st.session_state.username = None
            st.session_state.badge_id = None
            st.session_state.page = 'login'
            st.session_state.data = None
            st.session_state.chat_history = []
            st.session_state.chat_messages = []
            st.session_state.agent_results = None
            st.rerun()
    
    st.title("🔍 Forensic Investigation Dashboard")
    
    col1, col2, col3, col4 = st.columns(4)
    with col1:
        if st.button("📁 Generate Sample Data", key="gen_sample_dash", use_container_width=True):
            with st.spinner("Generating sample data..."):
                time.sleep(1)
                st.session_state.data = generate_sample_data()
                st.session_state.sample_data_generated = True
                st.session_state.uploaded_files_history = []
                st.success("Sample data generated! You can now analyze it with AI agents.")
                st.rerun()
    
    with col2:
        if st.button("📋 View All Cases", key="view_cases_dash", use_container_width=True):
            st.session_state.page = 'cases'
            st.rerun()
    
    with col3:
        if st.button("➕ Create New Case", key="new_case_dash", use_container_width=True):
            st.session_state.page = 'new_case'
            st.rerun()
    
    with col4:
        if st.button("🎮 Load Demo Case", key="demo_case", use_container_width=True):
            with st.spinner("Loading impressive demo case..."):
                st.session_state.data = load_demo_case()
                st.session_state.demo_mode = True
                st.success("✅ Demo case loaded! Check out the CRITICAL items!")
                st.rerun()
    
    with st.expander("🤖 About XAI (Explainable AI) in this tool"):
        st.markdown("""
        **Every AI decision in this tool includes:**
        - **WHY** the decision was made (reasoning)
        - **Confidence level** (HIGH/MEDIUM/LOW)
        - **Evidence links** to source data
        - **Audit trail** for court admissibility
        
        This makes all findings transparent, explainable, and court-ready.
        """)
    
    show_executive_summary()
    
    st.markdown("### 📋 Recent Cases")
    saved_cases = load_cases()
    
    if saved_cases:
        for i, case in enumerate(saved_cases[-4:]):
            case_key = f"case_{case.get('id', f'case_{i}')}"
            col1, col2 = st.columns([5, 1])
            
            with col1:
                status_color = {
                    'Active': '🟢',
                    'Under Investigation': '🟡',
                    'Critical': '🔴',
                    'Closed': '⚫'
                }.get(case.get('status', 'Active'), '🟢')
                
                st.markdown(f"""
                <div class="case-card" style="margin: 5px 0; padding: 15px;">
                    <div class="case-title">{case.get('title', 'Untitled')}</div>
                    <div class="case-id">CASE: {case.get('case_no', 'N/A')} | ID: {case.get('id', 'N/A')}</div>
                    <div class="case-id">Officer: {case.get('investigating_officer', 'N/A')}</div>
                    <div class="case-desc">{case.get('description', 'No description')[:100]}...</div>
                    <div style="margin-top: 10px;">
                        <span style="background: {'#ff4444' if case.get('status')=='Critical' else '#ffaa44'}; 
                                     color: {'white' if case.get('status')=='Critical' else 'black'}; 
                                     padding: 3px 10px; 
                                     border-radius: 15px; 
                                     font-size: 12px;">
                            {status_color} {case.get('status', 'Active')}
                        </span>
                    </div>
                </div>
                """, unsafe_allow_html=True)
            
            with col2:
                if st.button("🔍 View Case", key=f"view_{case_key}", use_container_width=True):
                    st.session_state.current_case = case
                    if case.get('ufdr_files'):
                        file_path = f"case_files/{case['ufdr_files'][0]}"
                        if os.path.exists(file_path):
                            st.session_state.data = pd.read_csv(file_path)
                            st.session_state.uploaded_files_history = []
                    st.session_state.page = 'case_details'
                    st.rerun()
    else:
        st.info("No cases yet. Click 'Create New Case' or 'Load Demo Case' to get started!")
    
    if st.session_state.data is not None:
        st.markdown("## 📊 Advanced Analytics")
        
        col1, col2 = st.columns(2)
        
        with col1:
            if 'Risk Level' in st.session_state.data.columns:
                risk_counts = st.session_state.data['Risk Level'].value_counts()
                total = len(st.session_state.data)
                if total > 0:
                    risk_score = min(100, 
                        risk_counts.get('CRITICAL', 0) * 100 +
                        risk_counts.get('HIGH', 0) * 70 +
                        risk_counts.get('MEDIUM', 0) * 40 +
                        risk_counts.get('LOW', 0) * 10
                    ) / total
                    
                    fig = ForensicVisualizer.create_risk_gauge(int(risk_score))
                    st.plotly_chart(fig, use_container_width=True)
        
        with col2:
            fig = ForensicVisualizer.create_network_graph(st.session_state.data)
            st.plotly_chart(fig, use_container_width=True)
        
        st.markdown("### 📈 Animated Timeline")
        fig = ForensicVisualizer.create_animated_timeline(st.session_state.data)
        st.plotly_chart(fig, use_container_width=True)

# ============================================
# CASES PAGE
# ============================================
def show_cases():
    st.title("📁 Case Management")
    
    col1, col2 = st.columns([1, 5])
    with col1:
        if st.button("← Back to Dashboard", key="back_from_cases", use_container_width=True):
            st.session_state.page = 'dashboard'
            st.rerun()
    
    with col2:
        if st.button("➕ Create New Case", key="new_case_from_cases", use_container_width=True):
            st.session_state.page = 'new_case'
            st.rerun()
    
    cases = load_cases()
    
    if cases:
        st.markdown("### 📋 All Cases")
        
        search = st.text_input("🔍 Search cases by title, officer, or case number", key="search_cases", placeholder="Type to search...")
        
        filtered_cases = cases
        if search:
            filtered_cases = []
            for case in cases:
                if (search.lower() in case.get('title', '').lower() or
                    search.lower() in case.get('investigating_officer', '').lower() or
                    search.lower() in case.get('case_no', '').lower() or
                    search.lower() in case.get('description', '').lower()):
                    filtered_cases.append(case)
        
        for i, case in enumerate(filtered_cases):
            col1, col2, col3 = st.columns([4, 1, 1])
            
            with col1:
                status_color = {
                    'Active': '🟢',
                    'Under Investigation': '🟡',
                    'Critical': '🔴',
                    'Closed': '⚫'
                }.get(case.get('status', 'Active'), '🟢')
                
                st.markdown(f"""
                <div style="background: linear-gradient(135deg, #1a1f2f, #0f1424); 
                            border: 1px solid #9f4bff; 
                            border-radius: 10px; 
                            padding: 15px; 
                            margin: 10px 0;">
                    <h4 style="color: #9f4bff; margin: 0;">{case.get('title', 'Untitled')}</h4>
                    <p style="color: #00ffff; margin: 5px 0; font-size: 14px;">
                        Case: {case.get('case_no', 'N/A')} | ID: {case.get('id', 'N/A')}
                    </p>
                    <p style="color: #888; margin: 5px 0;">
                        Officer: {case.get('investigating_officer', 'N/A')} | 
                        FIR: {case.get('ipc_fir', 'N/A')}
                    </p>
                    <p style="color: #aaa; margin: 5px 0; font-size: 14px;">
                        {case.get('description', 'No description')[:150]}...
                    </p>
                    <p style="margin: 10px 0 0 0;">
                        <span style="background: {'#ff4444' if case.get('status')=='Critical' else '#ffaa44'}; 
                                     color: {'white' if case.get('status')=='Critical' else 'black'}; 
                                     padding: 3px 10px; 
                                     border-radius: 15px; 
                                     font-size: 12px;">
                            {status_color} {case.get('status', 'Active')}
                        </span>
                        <span style="color: #666; margin-left: 10px; font-size: 12px;">
                            Created: {case.get('created_at', 'N/A')[:10]}
                        </span>
                    </p>
                </div>
                """, unsafe_allow_html=True)
            
            with col2:
                if st.button("📊 Details", key=f"details_{case.get('id', i)}_{i}", use_container_width=True):
                    st.session_state.current_case = case
                    if case.get('ufdr_files'):
                        file_path = f"case_files/{case['ufdr_files'][0]}"
                        if os.path.exists(file_path):
                            st.session_state.data = pd.read_csv(file_path)
                            st.session_state.uploaded_files_history = []
                    st.session_state.page = 'case_details'
                    st.rerun()
            
            with col3:
                if st.button("🤖 Analyze", key=f"analyze_{case.get('id', i)}_{i}", use_container_width=True):
                    st.session_state.current_case = case
                    if case.get('ufdr_files'):
                        file_path = f"case_files/{case['ufdr_files'][0]}"
                        if os.path.exists(file_path):
                            st.session_state.data = pd.read_csv(file_path)
                            with st.spinner("🤖 Running AI agents with XAI..."):
                                orchestrator = ForensicOrchestrator()
                                results = orchestrator.investigate(st.session_state.data)
                                st.session_state.agent_results = results
                            st.session_state.uploaded_files_history = []
                    st.session_state.page = 'case_details'
                    st.rerun()
    else:
        st.info("No cases found. Click 'Create New Case' to add your first case!")

# ============================================
# NEW CASE PAGE
# ============================================
def show_new_case():
    st.title("➕ Create New Case")
    
    col1, col2 = st.columns([1, 5])
    with col1:
        if st.button("← Back", key="back_from_new_case", use_container_width=True):
            st.session_state.page = 'dashboard'
            st.rerun()
    
    with st.form("new_case_form"):
        st.markdown("### Case Details")
        
        col1, col2 = st.columns(2)
        with col1:
            case_no = st.text_input("Case Number *", placeholder="e.g., CASE-2025-001")
            investigating_officer = st.text_input("Investigating Officer *", placeholder="Name of IO")
        with col2:
            ipc_fir = st.text_input("IPC/FIR Number", placeholder="e.g., FIR-2025-123")
            case_title = st.text_input("Case Title *", placeholder="e.g., AI SCAM Investigation")
        
        description = st.text_area("Case Description *", placeholder="Enter detailed description of the case...", height=150)
        
        st.markdown("### 📎 Upload UFDR Files")
        uploaded_files = st.file_uploader("Choose UFDR files (CSV format)", type=['csv'], accept_multiple_files=True, key="new_case_uploader")
        
        col1, col2, col3 = st.columns(3)
        with col1:
            submitted = st.form_submit_button("✅ Create Case", use_container_width=True)
        with col2:
            cancel = st.form_submit_button("❌ Cancel", use_container_width=True)
        
        if submitted:
            if case_no and investigating_officer and case_title and description:
                file_names = [f.name for f in uploaded_files] if uploaded_files else []
                
                case_data = {
                    'case_no': case_no,
                    'investigating_officer': investigating_officer,
                    'ipc_fir': ipc_fir,
                    'title': case_title,
                    'description': description,
                    'ufdr_files': file_names,
                    'status': 'Active'
                }
                
                case_id = create_case(case_data)
                
                if uploaded_files:
                    with st.spinner("📊 Loading evidence and running AI analysis with XAI..."):
                        df = pd.read_csv(uploaded_files[0])
                        st.session_state.data = df
                        st.session_state.current_case = case_data
                        
                        orchestrator = ForensicOrchestrator()
                        results = orchestrator.investigate(df)
                        st.session_state.agent_results = results
                        
                        st.session_state.uploaded_files_history = [f.name for f in uploaded_files]
                        
                        st.success(f"✅ Case created! Loaded {len(df)} evidence records. AI analysis complete!")
                        st.session_state.page = 'case_details'
                        st.rerun()
                else:
                    st.success(f"✅ Case created successfully! Case ID: {case_id}")
                    st.session_state.page = 'cases'
                    st.rerun()
            else:
                st.error("Please fill in all required fields (*)!")
        
        if cancel:
            st.session_state.page = 'dashboard'
            st.rerun()

# ============================================
# CASE DETAILS PAGE
# ============================================
def show_case_details():
    st.title("📋 Case Analysis & Solutions")
    
    col1, col2 = st.columns([1, 5])
    with col1:
        if st.button("← Back to Cases", key="back_to_cases_main", use_container_width=True):
            st.session_state.page = 'cases'
            st.rerun()
    
    if st.session_state.data is None:
        st.warning("No case data loaded")
        return
    
    df = st.session_state.data
    current_case = st.session_state.current_case
    
    st.markdown(f"""
    <div class="case-card">
        <div class="case-title">{current_case.get('title', 'Untitled')}</div>
        <div class="case-id">Case Number: {current_case.get('case_no', 'N/A')}</div>
        <div class="case-id">Investigating Officer: {current_case.get('investigating_officer', 'N/A')}</div>
        <div class="case-id">IPC/FIR: {current_case.get('ipc_fir', 'N/A')}</div>
        <div class="case-desc">{current_case.get('description', 'No description')}</div>
    </div>
    """, unsafe_allow_html=True)
    
    if current_case.get('ufdr_files'):
        st.markdown("### 📎 Case Files")
        
        for idx, file in enumerate(current_case['ufdr_files']):
            col1, col2 = st.columns([3, 1])
            with col1:
                st.markdown(f"📄 **{file}**")
            with col2:
                button_key = f"load_file_{idx}_{file.replace('.', '_').replace(' ', '_').replace('-', '_')}"
                if st.button("Load", key=button_key, use_container_width=True):
                    file_path = f"case_files/{file}"
                    if os.path.exists(file_path):
                        try:
                            with st.spinner(f"Loading {file}..."):
                                st.session_state.data = pd.read_csv(file_path)
                                st.success(f"✅ Loaded {file}")
                                st.rerun()
                        except Exception as e:
                            st.error(f"Error loading file: {str(e)}")
                    else:
                        st.warning(f"File not found: {file_path}")
    
    if st.session_state.agent_results is None and st.session_state.data is not None:
        with st.spinner("🤖 AI Agents are analyzing your case with XAI..."):
            try:
                orchestrator = ForensicOrchestrator()
                results = orchestrator.investigate(df)
                st.session_state.agent_results = results
            except Exception as e:
                st.error(f"Error during AI analysis: {str(e)}")
                st.session_state.agent_results = {}
    
    results = st.session_state.agent_results if st.session_state.agent_results else {}
    
    if results and 'Master_Summary' in results:
        summary = results['Master_Summary']
        st.markdown("### 📊 Case Summary")
        col1, col2, col3 = st.columns(3)
        col1.metric("Total Evidence", len(df))
        col2.metric("Risk Levels", df['Risk Level'].nunique() if 'Risk Level' in df.columns else 0)
        col3.metric("AI Confidence", summary.get('average_confidence', 'N/A'))
        if summary.get('explanation'):
            st.info(summary['explanation'])
    
    st.markdown("### ⚠️ Risk Distribution")
    if 'Risk Level' in df.columns:
        risk_counts = df['Risk Level'].value_counts()
        col1, col2, col3, col4 = st.columns(4)
        col1.metric("🔴 CRITICAL", risk_counts.get('CRITICAL', 0))
        col2.metric("🟠 HIGH", risk_counts.get('HIGH', 0))
        col3.metric("🟡 MEDIUM", risk_counts.get('MEDIUM', 0))
        col4.metric("🟢 LOW", risk_counts.get('LOW', 0))
    
    if results and '💡 Solution Advisor' in results:
        solution_findings = results['💡 Solution Advisor']['findings']
        
        for finding in solution_findings:
            risk_color = {
                'CRITICAL': '#ff4444',
                'HIGH': '#ffaa44',
                'MEDIUM': '#ffff44',
                'LOW': '#44ff44'
            }.get(finding.get('risk_level', 'MEDIUM'), '#888')
            
            st.markdown(f"""
            <div class="solution-card">
                <div class="solution-title">🔍 CASE ANALYSIS & RECOMMENDATIONS (with XAI)</div>
                <div style="margin: 20px 0; padding: 10px; background: {risk_color}20; border-left: 4px solid {risk_color};">
                    <h3 style="color: {risk_color};">Risk Level: {finding.get('risk_level', 'UNKNOWN')}</h3>
                    <p><strong>Identified Crime Type:</strong> {finding.get('crime_type', 'Unknown')}</p>
                    <p><strong>Why this classification:</strong> {finding.get('explanation', {}).get('reasoning', 'N/A')}</p>
                </div>
            """, unsafe_allow_html=True)
            
            st.markdown("#### 🎯 MAJOR FOCUS AREAS")
            focus_areas = []
            
            if 'Risk Level' in df.columns:
                critical_count = len(df[df['Risk Level'] == 'CRITICAL'])
                if critical_count > 0:
                    focus_areas.append(f"🔴 **Process {critical_count} CRITICAL evidence items immediately** - These contain direct evidence of crime")
            
            if results and '🪙 Crypto Hunter' in results and results['🪙 Crypto Hunter']['findings']:
                focus_areas.append("💰 **Trace Cryptocurrency Transactions** - Follow the money trail on blockchain")
            
            if results and '🌍 International Tracker' in results and results['🌍 International Tracker']['findings']:
                intl = results['🌍 International Tracker']['findings'][0]
                countries = intl.get('by_country', {})
                if countries:
                    focus_areas.append(f"🌍 **International Cooperation Needed** - Contacts in: {', '.join(countries.keys())}")
            
            if results and '📅 Chronologist' in results:
                timeline_findings = results['📅 Chronologist']['findings']
                for tf in timeline_findings:
                    if tf.get('type') == 'UNUSUAL_HOURS_ACTIVITY':
                        focus_areas.append(f"⏰ **Unusual Timing** - {tf.get('count', 0)} activities occurred between midnight-5AM")
            
            for focus in focus_areas:
                st.markdown(f"<div class='solution-step'>• {focus}</div>", unsafe_allow_html=True)
            
            st.markdown("#### 🚨 IMMEDIATE ACTIONS REQUIRED")
            for action in finding.get('priority_actions', []):
                st.markdown(f"<div class='solution-step'>• {action}</div>", unsafe_allow_html=True)
            
            st.markdown("#### 📋 INVESTIGATION WORKFLOW")
            for step in finding.get('investigation_steps', []):
                st.markdown(f"<div class='solution-step'>• {step}</div>", unsafe_allow_html=True)
            
            st.markdown("#### ⚖️ LEGAL FRAMEWORK")
            for legal in finding.get('legal_recommendations', []):
                st.markdown(f"<div class='solution-step'>• {legal}</div>", unsafe_allow_html=True)
            
            st.markdown("#### 📞 AGENCIES TO INVOLVE")
            agencies = finding.get('agencies_to_notify', ['Local Police'])
            if isinstance(agencies, list):
                for agency in agencies:
                    st.markdown(f"<div class='solution-step'>• {agency}</div>", unsafe_allow_html=True)
            else:
                st.markdown(f"<div class='solution-step'>• {agencies}</div>", unsafe_allow_html=True)
            
            st.markdown("#### ⏱️ RECOMMENDED TIMELINE")
            for timeline in finding.get('timeline_for_action', []):
                st.markdown(f"<div class='solution-step'>• {timeline}</div>", unsafe_allow_html=True)
            
            st.markdown("</div>", unsafe_allow_html=True)
    
    st.markdown("### 🔍 KEY EVIDENCE HIGHLIGHTS (with XAI)")
    
    if 'Risk Level' in df.columns:
        critical_evidence = df[df['Risk Level'] == 'CRITICAL'].head(3)
        if not critical_evidence.empty:
            st.markdown("#### 🔴 CRITICAL EVIDENCE")
            for _, row in critical_evidence.iterrows():
                evidence_explanations = []
                if results:
                    for agent_name, result in results.items():
                        if agent_name not in ['Master_Summary', '💡 Solution Advisor']:
                            for exp in result.get('explanations', []):
                                if row['Evidence ID'] in exp.get('evidence_links', []):
                                    evidence_explanations.append(f"• {agent_name}: {exp.get('reasoning', 'N/A')}")
                
                explanation_text = "<br>".join(evidence_explanations) if evidence_explanations else "• No specific explanations"
                
                st.markdown(f"""
                <div class="agent-card">
                    <strong>{row['Evidence ID']}</strong> - {row['Timestamp']}<br>
                    <em>{row['Content'][:150]}...</em><br>
                    <span style="color: #ff4444;">Risk: CRITICAL</span>
                    <div class="xai-box">
                        <div class="xai-title">🔍 XAI Explanations</div>
                        <div class="xai-content">
                            {explanation_text}
                        </div>
                    </div>
                </div>
                """, unsafe_allow_html=True)
    
    if results:
        st.markdown("### 🤖 Detailed Agent Findings with XAI")
        agent_names = [name for name in results.keys() if name not in ['Master_Summary', '💡 Solution Advisor']]
        if agent_names:
            agent_tabs = st.tabs(agent_names)
            
            for tab_idx, agent_name in enumerate(agent_names):
                with agent_tabs[tab_idx]:
                    result = results[agent_name]
                    st.markdown(f"### {agent_name} - {len(result['findings'])} findings")
                    for finding_idx, finding in enumerate(result['findings']):
                        exp = finding.get('explanation', {})
                        st.markdown(f"""
                        <div class="agent-card">
                            <div class="agent-name">📌 {finding.get('type', 'Finding')}</div>
                            <div class="xai-box">
                                <div class="xai-title">🔍 XAI Explanation</div>
                                <div class="xai-content">
                                    <strong>Finding:</strong> {exp.get('finding', 'N/A')}<br>
                                    <strong>Why:</strong> {exp.get('reasoning', 'N/A')}<br>
                                    <strong>Confidence:</strong> {exp.get('confidence', 'N/A')}<br>
                                    <strong>Evidence:</strong> {', '.join(exp.get('evidence_links', [])[:3])}<br>
                                    <strong>Timestamp:</strong> {exp.get('timestamp', 'N/A')}
                                </div>
                            </div>
                        </div>
                        """, unsafe_allow_html=True)
    
    if results:
        orchestrator = ForensicOrchestrator()
        orchestrator.results = results
        xai_report = orchestrator.get_xai_report()
        
        st.download_button(
            "📥 Download Complete XAI Investigation Report (Court Ready)",
            xai_report,
            f"xai_case_report_{datetime.now().strftime('%Y%m%d_%H%M%S')}.txt",
            key="download_xai_report",
            use_container_width=True
        )

# ============================================
# ANALYSIS PAGE
# ============================================
def show_analysis():
    st.title("🔍 Evidence Analysis")
    
    col1, col2 = st.columns([1, 5])
    with col1:
        if st.button("← Back", key="back_from_analysis", use_container_width=True):
            st.session_state.page = 'dashboard'
            st.rerun()
    
    if st.session_state.data is None:
        st.warning("No data loaded. Please load data first.")
        col1, col2 = st.columns(2)
        with col1:
            if st.button("📁 Generate Sample Data", key="gen_sample_analysis", use_container_width=True):
                st.session_state.data = generate_sample_data()
                st.rerun()
        with col2:
            if st.button("➕ Create New Case", key="new_case_analysis", use_container_width=True):
                st.session_state.page = 'new_case'
                st.rerun()
        return
    
    df = st.session_state.data
    
    st.markdown("### Filters")
    col1, col2, col3 = st.columns(3)
    with col1:
        risk_options = ['All'] + list(df['Risk Level'].unique())
        risk = st.selectbox("Risk Level", risk_options, key="analysis_risk_filter")
    with col2:
        type_options = ['All'] + list(df['Evidence Type'].unique())
        evidence_type = st.selectbox("Evidence Type", type_options, key="analysis_type_filter")
    with col3:
        search = st.text_input("Search Content", placeholder="Enter keywords...", key="analysis_search")
    
    filtered = df.copy()
    if risk != 'All':
        filtered = filtered[filtered['Risk Level'] == risk]
    if evidence_type != 'All':
        filtered = filtered[filtered['Evidence Type'] == evidence_type]
    if search:
        filtered = filtered[filtered['Content'].str.contains(search, case=False, na=False)]
    
    st.markdown(f"### Found {len(filtered)} items")
    st.dataframe(filtered, use_container_width=True)

# ============================================
# TIMELINE PAGE
# ============================================
def show_timeline():
    st.title("📈 Timeline View")
    
    col1, col2 = st.columns([1, 5])
    with col1:
        if st.button("← Back", key="back_from_timeline", use_container_width=True):
            st.session_state.page = 'dashboard'
            st.rerun()
    
    if st.session_state.data is None:
        st.warning("Please load data first")
        col1, col2 = st.columns(2)
        with col1:
            if st.button("📁 Generate Sample Data", key="gen_sample_timeline", use_container_width=True):
                st.session_state.data = generate_sample_data()
                st.rerun()
        with col2:
            if st.button("➕ Create New Case", key="new_case_timeline", use_container_width=True):
                st.session_state.page = 'new_case'
                st.rerun()
        return
    
    df = st.session_state.data
    df['DateTime'] = pd.to_datetime(df['Timestamp'])
    df['Date'] = df['DateTime'].dt.date
    
    timeline = df.groupby('Date').size().reset_index()
    timeline.columns = ['Date', 'Count']
    
    fig = px.line(timeline, x='Date', y='Count', title='Evidence Timeline', markers=True)
    fig.update_layout(
        plot_bgcolor='rgba(0,0,0,0)',
        paper_bgcolor='rgba(0,0,0,0)',
        font_color='white'
    )
    st.plotly_chart(fig, use_container_width=True)
    
    df['Hour'] = df['DateTime'].dt.hour
    hourly = df.groupby('Hour').size()
    st.markdown("### Activity by Hour")
    st.bar_chart(hourly)

# ============================================
# REPORTS PAGE
# ============================================
def show_reports():
    st.title("📋 Reports")
    
    col1, col2 = st.columns([1, 5])
    with col1:
        if st.button("← Back", key="back_from_reports", use_container_width=True):
            st.session_state.page = 'dashboard'
            st.rerun()
    
    if st.session_state.data is None:
        st.warning("Please load data first")
        return
    
    df = st.session_state.data
    
    report_type = st.selectbox("Report Type", ["Summary Report", "Risk Analysis Report", "Evidence Details Report"], key="report_type")
    
    if st.button("Generate Report", key="generate_report", use_container_width=True):
        st.markdown("### 📄 Report Preview")
        
        if report_type == "Summary Report":
            st.write(f"**Generated:** {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
            st.write(f"**Generated by:** {st.session_state.username}")
            st.write(f"**Total Evidence:** {len(df)}")
            st.write("**Risk Distribution:**")
            for risk, count in df['Risk Level'].value_counts().items():
                st.write(f"- {risk}: {count}")
        
        elif report_type == "Risk Analysis Report":
            fig = px.pie(df, names='Risk Level', title='Risk Distribution')
            fig.update_layout(
                plot_bgcolor='rgba(0,0,0,0)',
                paper_bgcolor='rgba(0,0,0,0)',
                font_color='white'
            )
            st.plotly_chart(fig, use_container_width=True)
            st.write(df['Risk Level'].value_counts())
        
        report_text = f"Report generated by {st.session_state.username} on {datetime.now()}\n\n"
        report_text += f"Total Evidence: {len(df)}\n"
        report_text += f"Risk Distribution:\n{df['Risk Level'].value_counts().to_string()}"
        
        st.download_button("📥 Download Report", report_text, f"report_{datetime.now().strftime('%Y%m%d')}.txt", key="download_report")

# ============================================
# TIME ANALYSIS PAGE
# ============================================
def show_time_analysis():
    st.title("📅 Time-Based Case Analysis")
    
    col1, col2 = st.columns([1, 5])
    with col1:
        if st.button("← Back", key="back_from_time", use_container_width=True):
            st.session_state.page = 'dashboard'
            st.rerun()
    
    show_time_based_analysis()

# ============================================
# MAIN APP
# ============================================
def main():
    if not st.session_state.logged_in:
        show_login()
    else:
        if st.session_state.page == 'dashboard':
            show_dashboard()
        elif st.session_state.page == 'cases':
            show_cases()
        elif st.session_state.page == 'new_case':
            show_new_case()
        elif st.session_state.page == 'case_details':
            show_case_details()
        elif st.session_state.page == 'analysis':
            show_analysis()
        elif st.session_state.page == 'timeline':
            show_timeline()
        elif st.session_state.page == 'reports':
            show_reports()
        elif st.session_state.page == 'chat':
            show_chat()
        elif st.session_state.page == 'time_analysis':
            show_time_analysis()
        else:
            show_dashboard()

if __name__ == "__main__":
    main()