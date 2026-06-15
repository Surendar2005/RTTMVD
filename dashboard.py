import streamlit as st
import pandas as pd
import os
import config
import plotly.express as px

# Page Config must be the first Streamlit command
st.set_page_config(page_title="RTTMVD Dashboard", layout="wide", page_icon="🚦", initial_sidebar_state="expanded")

# --- Custom CSS for Premium Aesthetics ---
st.markdown("""
<style>
    /* Main background */
    .stApp {
        background-color: #0b0f19;
        color: #FAFAFA;
    }
    
    /* Headers */
    h1, h2, h3, h4, h5, h6 {
        color: #FFFFFF !important;
        font-family: 'Inter', sans-serif;
    }
    
    /* Gradient Title */
    .title-text {
        background: linear-gradient(135deg, #00F2FE 0%, #4FACFE 100%);
        -webkit-background-clip: text;
        -webkit-text-fill-color: transparent;
        font-size: 3.5rem;
        font-weight: 800;
        margin-bottom: 0px;
        text-shadow: 0 0 20px rgba(79, 172, 254, 0.3);
    }
    
    /* Glassmorphism Cards */
    div[data-testid="metric-container"] {
        background: rgba(20, 24, 39, 0.7);
        backdrop-filter: blur(10px);
        -webkit-backdrop-filter: blur(10px);
        border-radius: 16px;
        padding: 24px;
        box-shadow: 0 8px 32px 0 rgba(0, 0, 0, 0.3);
        border: 1px solid rgba(255, 255, 255, 0.05);
        border-left: 5px solid #00F2FE;
        transition: transform 0.3s ease, box-shadow 0.3s ease;
    }
    
    div[data-testid="metric-container"]:hover {
        transform: translateY(-5px);
        box-shadow: 0 12px 40px 0 rgba(0, 242, 254, 0.2);
    }
    
    /* Sidebar */
    [data-testid="stSidebar"] {
        background: rgba(13, 17, 26, 0.95);
        backdrop-filter: blur(10px);
        border-right: 1px solid rgba(255, 255, 255, 0.05);
    }
    
    /* Tables */
    .stDataFrame {
        border-radius: 12px;
        overflow: hidden;
        border: 1px solid rgba(255,255,255,0.1);
    }
    
    /* Tabs */
    .stTabs [data-baseweb="tab-list"] {
        gap: 16px;
    }
    .stTabs [data-baseweb="tab"] {
        height: 54px;
        white-space: pre-wrap;
        background: rgba(20, 24, 39, 0.6);
        border-radius: 12px;
        padding: 10px 24px;
        color: white;
        border: 1px solid rgba(255,255,255,0.05);
        transition: all 0.3s ease;
    }
    .stTabs [data-baseweb="tab"]:hover {
        background: rgba(20, 24, 39, 0.9);
        border-color: #00F2FE;
    }
    .stTabs [aria-selected="true"] {
        background: linear-gradient(135deg, #00F2FE 0%, #4FACFE 100%);
        color: #0b0f19 !important;
        font-weight: 600;
    }
    
    /* Custom Slider Colors */
    .stSlider [data-baseweb="slider"] {
        margin-top: -10px;
    }
</style>
""", unsafe_allow_html=True)

st.markdown('<h1 class="title-text">🚦 RTTMVD Live Dashboard</h1>', unsafe_allow_html=True)
st.markdown("Real-Time Traffic Monitoring and Violation Detection System.")
st.divider()

# Load Data
@st.cache_data(ttl=2) # Cache data for 2 seconds for smooth auto-refresh
def load_data():
    if not os.path.exists(config.VIOLATIONS_CSV):
        return pd.DataFrame()
    try:
        df = pd.read_csv(config.VIOLATIONS_CSV)
        if 'Timestamp' in df.columns:
            df['DateTime'] = pd.to_datetime(df['Timestamp'], format="%Y%m%d-%H%M%S", errors='coerce')
        return df
    except Exception as e:
        st.error(f"Error loading data: {e}")
        return pd.DataFrame()

df = load_data()

# Auto-refresh logic in Sidebar
st.sidebar.title("Controls")
if st.sidebar.button("🔄 Refresh Data", use_container_width=True):
    st.cache_data.clear()
    st.rerun()

st.sidebar.markdown("---")

# ---- LIVE CONFIGURATOR ----
st.sidebar.subheader("📐 Live Line Configurator")
st.sidebar.markdown("Adjust the virtual lines. Changes apply instantly in the video window!")

import json
settings_file = config.SETTINGS_FILE
current_settings = config.get_dynamic_settings()

new_speed_1 = st.sidebar.slider("Speed Line 1 (Y-Axis)", 0, config.DISPLAY_HEIGHT, current_settings.get("speed_line_1_y", 400))
new_speed_2 = st.sidebar.slider("Speed Line 2 (Y-Axis)", 0, config.DISPLAY_HEIGHT, current_settings.get("speed_line_2_y", 600))
new_stop = st.sidebar.slider("Stop Line (Y-Axis)", 0, config.DISPLAY_HEIGHT, current_settings.get("stop_line_y", 500))

if (new_speed_1 != current_settings.get("speed_line_1_y") or
    new_speed_2 != current_settings.get("speed_line_2_y") or
    new_stop != current_settings.get("stop_line_y")):
    
    updated_settings = {
        "speed_line_1_y": new_speed_1,
        "speed_line_2_y": new_speed_2,
        "stop_line_y": new_stop
    }
    with open(settings_file, 'w') as f:
        json.dump(updated_settings, f, indent=4)

st.sidebar.markdown("---")

if df.empty:
    st.info("No violations detected yet. Please ensure the system is running and generating output.")
else:
    # Sidebar Filters
    st.sidebar.subheader("Filters")
    v_types = df['ViolationType'].unique().tolist()
    selected_v_types = st.sidebar.multiselect("Violation Types", v_types, default=v_types)
    
    id_map = {2: 'Car', 3: 'Motorcycle', 5: 'Bus', 7: 'Truck', 0: 'Person'}
    df['VehicleType'] = df['ClassID'].map(id_map).fillna('Unknown')
    
    v_classes = df['VehicleType'].unique().tolist()
    selected_classes = st.sidebar.multiselect("Vehicle Types", v_classes, default=v_classes)
    
    # Filter Data
    filtered_df = df[
        (df['ViolationType'].isin(selected_v_types)) & 
        (df['VehicleType'].isin(selected_classes))
    ]
    
    # Top Metrics Row
    m1, m2, m3, m4, m5 = st.columns(5)
    with m1:
        st.metric(label="Total Violations", value=len(filtered_df))
    with m2:
        red_light = len(filtered_df[filtered_df['ViolationType'] == 'RED_LIGHT_VIOLATION'])
        st.metric(label="Red Light Violations", value=red_light)
    with m3:
        triple_riding = len(filtered_df[filtered_df['ViolationType'] == 'TRIPLE_RIDING'])
        st.metric(label="Triple Riding", value=triple_riding)
    with m4:
        wrong_way = len(filtered_df[filtered_df['ViolationType'] == 'WRONG_WAY'])
        st.metric(label="Wrong Way", value=wrong_way)
    with m5:
        avg_speed = pd.to_numeric(filtered_df['Speed_kmh'], errors='coerce').mean()
        val = f"{avg_speed:.1f} km/h" if not pd.isna(avg_speed) else "N/A"
        st.metric(label="Avg Speed", value=val)

    st.markdown("---")
    
    # Charts Section
    tab1, tab2, tab3 = st.tabs(["📊 Analytics", "📋 Data Log", "📸 Snapshots"])
    
    with tab1:
        c1, c2 = st.columns(2)
        with c1:
            st.subheader("Violation Distribution")
            v_counts = filtered_df['ViolationType'].value_counts().reset_index()
            v_counts.columns = ['Type', 'Count']
            if not v_counts.empty:
                fig = px.pie(v_counts, values='Count', names='Type', 
                             hole=0.4, color_discrete_sequence=px.colors.sequential.Plasma)
                fig.update_layout(plot_bgcolor="rgba(0,0,0,0)", paper_bgcolor="rgba(0,0,0,0)", font_color="white", margin=dict(t=0, b=0, l=0, r=0))
                st.plotly_chart(fig, use_container_width=True)
            else:
                st.write("No data available.")
            
        with c2:
            st.subheader("Vehicle Types Involved")
            vt_counts = filtered_df['VehicleType'].value_counts().reset_index()
            vt_counts.columns = ['Vehicle', 'Count']
            if not vt_counts.empty:
                fig2 = px.bar(vt_counts, x='Vehicle', y='Count', color='Vehicle', 
                              color_discrete_sequence=px.colors.qualitative.Pastel)
                fig2.update_layout(plot_bgcolor="rgba(0,0,0,0)", paper_bgcolor="rgba(0,0,0,0)", font_color="white", margin=dict(t=0, b=0, l=0, r=0))
                st.plotly_chart(fig2, use_container_width=True)
            else:
                st.write("No data available.")
                
    with tab2:
        st.subheader("Detailed Violation Logs")
        search_plate = st.text_input("🔍 Search by License Plate or ID")
        display_df = filtered_df.copy()
        
        if search_plate:
            display_df = display_df[
                display_df['LicensePlate'].astype(str).str.contains(search_plate, case=False, na=False) |
                display_df['TrackID'].astype(str).str.contains(search_plate, case=False, na=False)
            ]
        
        cols_to_show = [c for c in display_df.columns if c not in ['SnapshotPath', 'DateTime']]
        st.dataframe(display_df[cols_to_show], height=400)

    with tab3:
        st.subheader("📸 Violation Snapshots")
        if not display_df.empty:
            cols = st.columns(3) 
            for i, (_, row) in enumerate(display_df.iterrows()):
                with cols[i % 3]:
                    img_path = row['SnapshotPath']
                    # Card container
                    st.markdown(f'''
                        <div style="background-color: #1E2130; padding: 10px; border-radius: 10px; margin-bottom: 10px;">
                            <p style="margin:0; color:#FFA500; font-weight:bold;">ID: {row['TrackID']} | {row['VehicleType']}</p>
                            <p style="margin:0; font-size:0.9em;">{row['ViolationType']} - Plate: {row['LicensePlate']}</p>
                        </div>
                    ''', unsafe_allow_html=True)
                    if pd.notna(img_path) and os.path.exists(str(img_path)):
                        st.image(str(img_path), use_container_width=True)
                    else:
                        st.warning(f"Image missing: {os.path.basename(str(img_path)) if pd.notna(img_path) else 'N/A'}")
        else:
            st.write("No images match current filters.")
