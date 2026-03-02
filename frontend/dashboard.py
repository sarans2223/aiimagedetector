#!/usr/bin/env python3
"""
🛡️ GuardianEye Live Surveillance Dashboard
Real-time monitoring of face detection and access logs
"""

import streamlit as st
import firebase_admin
from firebase_admin import credentials, firestore
from datetime import datetime
import pandas as pd
import os
from pathlib import Path
import time

# ═════════════════════════════════════════════════════════════════════════════
# PAGE CONFIG & THEME
# ═════════════════════════════════════════════════════════════════════════════

st.set_page_config(
    page_title="GuardianEye Live Surveillance",
    page_icon="🛡️",
    layout="wide",
    initial_sidebar_state="expanded"
)

# Dark theme via CSS
st.markdown(
    """
    <style>
        body {
            background-color: #0e1117;
            color: #c9d1d9;
        }
        .stApp {
            background-color: #0e1117;
        }
        .css-1dp5vpe {
            background-color: #161b22;
        }
        [data-testid="stMetricValue"] {
            font-size: 2rem;
        }
    </style>
    """,
    unsafe_allow_html=True
)

# ═════════════════════════════════════════════════════════════════════════════
# FIREBASE INITIALIZATION
# ═════════════════════════════════════════════════════════════════════════════

@st.cache_resource
def initialize_firebase():
    """Initialize Firebase Admin SDK (cached)."""
    try:
        # Path to service account key in backend folder
        backend_dir = Path(__file__).parent.parent / "backend"
        json_path = backend_dir / "serviceAccountKey.json.json"
        
        if not json_path.exists():
            st.error(f"❌ Service account key not found at: {json_path}")
            st.stop()
        
        if not firebase_admin._apps:
            cred = credentials.Certificate(str(json_path))
            firebase_admin.initialize_app(cred)
        
        return firestore.client()
    except Exception as e:
        st.error(f"❌ Firebase initialization failed: {e}")
        st.stop()

db = initialize_firebase()

# ═════════════════════════════════════════════════════════════════════════════
# HEADER & METRICS
# ═════════════════════════════════════════════════════════════════════════════

st.title("🛡️ GuardianEye Live Surveillance")
st.markdown("---")

col1, col2, col3 = st.columns(3)

with col1:
    st.metric("🔴 System Status", "RUNNING", "↑ Active")

with col2:
    st.metric("📡 Last Update", datetime.now().strftime("%H:%M:%S"), "Live")

with col3:
    st.metric("📊 Refresh Rate", "2s", "Auto")

st.markdown("---")

# ═════════════════════════════════════════════════════════════════════════════
# FETCH & DISPLAY LOGS
# ═════════════════════════════════════════════════════════════════════════════

def fetch_logs(limit=20):
    """Fetch latest logs from Firestore."""
    try:
        docs = (
            db.collection("logs")
            .order_by("time", direction=firestore.Query.DESCENDING)
            .limit(limit)
            .stream()
        )
        
        logs = []
        for doc in docs:
            log_data = doc.to_dict()
            logs.append({
                "id": doc.id,
                "Person": log_data.get("person", "N/A"),
                "Status": log_data.get("status", "N/A"),
                "Time": log_data.get("time", "N/A"),
                "Confidence": f"{log_data.get('confidence', 0):.2f}" if log_data.get('confidence') else "N/A",
            })
        
        return pd.DataFrame(logs) if logs else pd.DataFrame()
    except Exception as e:
        st.error(f"❌ Error fetching logs: {e}")
        return pd.DataFrame()

# ═════════════════════════════════════════════════════════════════════════════
# AUTO-REFRESH LOGIC
# ═════════════════════════════════════════════════════════════════════════════

placeholder = st.empty()
refresh_interval = 2  # seconds

# Initialize session state for auto-refresh
if "last_refresh" not in st.session_state:
    st.session_state.last_refresh = time.time()

# Display logs
with st.container():
    st.subheader("📋 Live Logs")
    
    df = fetch_logs(limit=25)
    
    if not df.empty:
        # Apply color styling
        def highlight_status(val):
            if "Authorized" in str(val) or "KNOWN" in str(val):
                return "background-color: #238636; color: #ffffff; font-weight: bold"
            elif "Alert" in str(val) or "Unknown" in str(val) or "INTRUDER" in str(val):
                return "background-color: #da3633; color: #ffffff; font-weight: bold"
            else:
                return ""
        
        styled_df = df.style.applymap(
            lambda val: highlight_status(val) if isinstance(val, str) else "",
            subset=["Status"]
        )
        
        st.dataframe(
            styled_df,
            use_container_width=True,
            height=400,
            hide_index=True
        )
        
        st.success(f"✅ Showing {len(df)} latest logs")
    else:
        st.warning("⚠️ No logs found. Waiting for detections...")

# ═════════════════════════════════════════════════════════════════════════════
# STATISTICS
# ═════════════════════════════════════════════════════════════════════════════

st.markdown("---")
st.subheader("📊 Statistics")

col_left, col_right = st.columns(2)

with col_left:
    if not df.empty:
        authorized = len(df[df["Status"].str.contains("Authorized|KNOWN", na=False)])
        st.metric("✅ Authorized Access", authorized)
    else:
        st.metric("✅ Authorized Access", 0)

with col_right:
    if not df.empty:
        intruders = len(df[df["Status"].str.contains("Alert|INTRUDER|Unknown", na=False)])
        st.metric("🚨 Alerts Triggered", intruders)
    else:
        st.metric("🚨 Alerts Triggered", 0)

# ═════════════════════════════════════════════════════════════════════════════
# AUTO-REFRESH WITH RERUN
# ═════════════════════════════════════════════════════════════════════════════

st.markdown("---")

# Create a placeholder for the refresh countdown
refresh_placeholder = st.empty()

# Auto-rerun every 2 seconds
time.sleep(refresh_interval)
st.rerun()
