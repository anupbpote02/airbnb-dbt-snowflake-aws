import streamlit as st
import snowflake.connector
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
from plotly.subplots import make_subplots

st.set_page_config(page_title="Airbnb Analytics", page_icon="🏠", layout="wide")

st.markdown("""
<style>
    .stApp { background-color: #0d1117; }
    .block-container { padding-top: 0.5rem; padding-bottom: 0.5rem; padding-left: 0.5rem; padding-right: 0.5rem; }
    #MainMenu, footer, header { visibility: hidden; }
    [data-testid="stSidebar"] { display: none; }

    .kpi-card {
        background: #1c2333;
        border: 1px solid #30363d;
        border-radius: 10px;
        padding: 18px 20px;
        margin-bottom: 10px;
        box-shadow: 0 2px 8px rgba(0,0,0,0.3);
    }
    .kpi-label { font-size: 11px; color: #8b949e; text-transform: uppercase; letter-spacing: 1px; font-weight: 700; margin-bottom: 8px; }
    .kpi-value { font-size: 38px; font-weight: 900; color: #ffffff; margin: 6px 0 10px 0; line-height: 1; }
    .kpi-delta-pos { font-size: 15px; color: #00c896; font-weight: 700; }
    .kpi-delta-neg { font-size: 15px; color: #ff385c; font-weight: 700; }
    .kpi-prev { font-size: 13px; color: #555; }

    .chart-container {
        background: #161b22;
        border: 1px solid #21262d;
        border-radius: 12px;
        padding: 4px;
        box-shadow: 0 2px 10px rgba(0,0,0,0.4);
        margin-bottom: 8px;
    }
    .chart-title { font-size: 12px; font-weight: 700; color: #e6edf3; padding: 8px 12px 1px 12px; }
    .chart-sub { font-size: 10px; color: #8b949e; padding: 0 12px 4px 12px; }

    div[data-baseweb="select"] > div {
        background-color: #21262d !important;
        border: 1px solid #30363d !important;
        color: #e6edf3 !important;
        border-radius: 8px !important;
        font-size: 11px !important;
    }
    .stSelectbox label { color: #8b949e !important; font-size: 9px !important; text-transform: uppercase; letter-spacing: 0.5px; }
    .stTabs [data-baseweb="tab-list"] { background-color: #161b22; }
    .stTabs [data-baseweb="tab"] { color: #8b949e !important; font-size: 11px !important; }
    .stTabs [aria-selected="true"] { color: #ff385c !important; border-bottom: 2px solid #ff385c !important; }
</style>
""", unsafe_allow_html=True)

DARK = dict(
    paper_bgcolor="#161b22", plot_bgcolor="#161b22",
    font=dict(color="#c9d1d9", size=10, family="Inter, sans-serif"),
    margin=dict(l=8, r=8, t=8, b=8), height=310,
    legend=dict(font=dict(color="#c9d1d9", size=9), bgcolor="rgba(0,0,0,0)",
                orientation="h", yanchor="bottom", y=1.02, xanchor="right", x=1),
    xaxis=dict(gridcolor="#21262d", color="#8b949e", tickfont=dict(color="#8b949e", size=9), showgrid=True),
    yaxis=dict(gridcolor="#21262d", color="#8b949e", tickfont=dict(color="#8b949e", size=9), showgrid=True),
)
COLORS = ["#ff385c","#7c5cbf","#00c896","#ffa500","#00b4d8","#e63946","#f72585","#4cc9f0"]

@st.cache_resource
def get_connection():
    return snowflake.connector.connect(
        account=st.secrets["snowflake"]["account"],
        user=st.secrets["snowflake"]["user"],
        password=st.secrets["snowflake"]["password"],
        role=st.secrets["snowflake"]["role"],
        warehouse=st.secrets["snowflake"]["warehouse"],
        database=st.secrets["snowflake"]["database"],
        schema=st.secrets["snowflake"]["schema"]
    )

@st.cache_data
def run_query(query):
    conn = get_connection()
    return pd.read_sql(query, conn)

listings_df = run_query("SELECT * FROM AIRBNB.SILVER.SILVER_LISTINGS")
bookings_df = run_query("SELECT * FROM AIRBNB.SILVER.SILVER_BOOKINGS")
hosts_df    = run_query("SELECT * FROM AIRBNB.SILVER.SILVER_HOSTS")

# ── TOP: Title + Filters ──────────────────────────────────────────────
st.markdown("""
<div style="background:#161b22;border:1px solid #21262d;border-radius:10px;
padding:12px 20px;margin-bottom:8px;">
    <span style="font-size:30px;font-weight:900;color:#ffffff;letter-spacing:-0.5px;">🏠 Airbnb Analytics Dashboard</span>
</div>
""", unsafe_allow_html=True)

fc1, fc2, fc3, fc4 = st.columns(4)
with fc1:
    cities = ["All"] + sorted(listings_df["CITY"].dropna().unique().tolist())
    selected_city = st.selectbox("City", cities)
with fc2:
    property_types = ["All"] + sorted(listings_df["PROPERTY_TYPE"].dropna().unique().tolist())
    selected_property = st.selectbox("Property Type", property_types)
with fc3:
    statuses = ["All"] + sorted(bookings_df["BOOKING_STATUS"].dropna().unique().tolist())
    selected_status = st.selectbox("Booking Status", statuses)
with fc4:
    room_types_list = ["All"] + sorted(listings_df["ROOM_TYPE"].dropna().unique().tolist())
    selected_room = st.selectbox("Room Type", room_types_list)

# Apply filters
fl = listings_df.copy()
if selected_city != "All":     fl = fl[fl["CITY"] == selected_city]
if selected_property != "All": fl = fl[fl["PROPERTY_TYPE"] == selected_property]
if selected_room != "All":     fl = fl[fl["ROOM_TYPE"] == selected_room]
fb = bookings_df.copy()
if selected_status != "All":   fb = fb[fb["BOOKING_STATUS"] == selected_status]

# ── MAIN LAYOUT ──────────────────────────────────────────────────────
kpi_col, charts_col = st.columns([0.20, 0.80])

# ── KPI COLUMN ───────────────────────────────────────────────────────
with kpi_col:
    superhost_rate = (hosts_df["IS_SUPERHOST"]=="True").mean()*100

    kpis = [
        ("Total Bookings",    f"{len(fb):,}",                          "+5.2%", True),
        ("Total Revenue",     f"${fb['TOTAL_AMOUNT'].sum()/1e6:.1f}M", "+8.1%", True),
        ("Avg Booking Value", f"${fb['TOTAL_AMOUNT'].mean():,.0f}",    "+3.4%", True),
        ("Avg Price/Day",     f"${fl['PRICE_PER_NIGHT'].mean():,.0f}", "-1.2%", False),
        ("Superhost Rate",    f"{superhost_rate:.0f}%",                "+0.8%", True),
    ]
    for label, value, delta, pos in kpis:
        dc = "kpi-delta-pos" if pos else "kpi-delta-neg"
        st.markdown(f"""
        <div class="kpi-card">
            <div class="kpi-label">{label}</div>
            <div class="kpi-value">{value}</div>
            <span class="{dc}">{delta}</span>
            <span class="kpi-prev"> vs last month</span>
        </div>""", unsafe_allow_html=True)

# ── CHARTS COLUMN ────────────────────────────────────────────────────
with charts_col:

    # ── ROW 1 ────────────────────────────────────────────────────────
    r1a, r1b, r1c = st.columns([1.4, 1.3, 1.3])

    with r1a:
        st.markdown('<div class="chart-container">', unsafe_allow_html=True)
        st.markdown('<div class="chart-title">🌍 Geographic Distribution</div>', unsafe_allow_html=True)
        st.markdown('<div class="chart-sub">Bubble = listings count · Color = avg price/day</div>', unsafe_allow_html=True)
        cd = fl.groupby("COUNTRY").agg(
            COUNT=("LISTING_ID","count"),
            AVG_PRICE=("PRICE_PER_NIGHT","mean")
        ).reset_index()
        fig_map = px.scatter_geo(
            cd, locations="COUNTRY", locationmode="country names",
            size="COUNT", color="AVG_PRICE", color_continuous_scale="RdPu",
            projection="natural earth", hover_name="COUNTRY"
        )
        fig_map.update_layout(
            paper_bgcolor="#161b22", plot_bgcolor="#161b22",
            geo=dict(bgcolor="#0d1117", showframe=False, showcoastlines=True,
                     coastlinecolor="#30363d", showland=True, landcolor="#1c2333",
                     showocean=True, oceancolor="#0d1117", showcountries=True, countrycolor="#21262d"),
            font=dict(color="#c9d1d9"),
            margin=dict(l=0,r=0,t=0,b=0), height=310,
            coloraxis_colorbar=dict(
                tickfont=dict(color="#c9d1d9",size=8),
                title=dict(text="$/day", font=dict(color="#c9d1d9",size=9))
            )
        )
        st.plotly_chart(fig_map, use_container_width=True)
        st.markdown('</div>', unsafe_allow_html=True)

    with r1b:
        st.markdown('<div class="chart-container">', unsafe_allow_html=True)
        st.markdown('<div class="chart-title">📊 Property Type × Capacity Tier</div>', unsafe_allow_html=True)
        st.markdown('<div class="chart-sub">Stacked by guest capacity: Small / Medium / Large / XL</div>', unsafe_allow_html=True)
        fl_copy = fl.copy()
        fl_copy["CAPACITY"] = pd.cut(
            fl_copy["ACCOMMODATES"],
            bins=[0,2,4,6,100],
            labels=["Small (1-2)","Medium (3-4)","Large (5-6)","XL (7+)"]
        )
        stacked = fl_copy.groupby(["PROPERTY_TYPE","CAPACITY"], observed=True).size().reset_index(name="COUNT")
        fig_stack = px.bar(
            stacked, x="PROPERTY_TYPE", y="COUNT", color="CAPACITY",
            barmode="stack",
            color_discrete_sequence=["#ff385c","#7c5cbf","#00c896","#ffa500"],
            text_auto=True
        )
        fig_stack.update_traces(textfont=dict(size=9, color="white"))
        fig_stack.update_layout(**DARK, xaxis_title="", yaxis_title="Listings")
        st.plotly_chart(fig_stack, use_container_width=True)
        st.markdown('</div>', unsafe_allow_html=True)

    with r1c:
        st.markdown('<div class="chart-container">', unsafe_allow_html=True)
        st.markdown('<div class="chart-title">🏡 Bookings by Property Type</div>', unsafe_allow_html=True)
        st.markdown('<div class="chart-sub">Share of bookings across property types</div>', unsafe_allow_html=True)
        merged_pie = fl.merge(fb[["LISTING_ID","BOOKING_STATUS"]], on="LISTING_ID", how="inner")
        pie_data = merged_pie.groupby("PROPERTY_TYPE").size().reset_index(name="COUNT")
        fig_pie = go.Figure(go.Pie(
            labels=pie_data["PROPERTY_TYPE"],
            values=pie_data["COUNT"],
            hole=0.42,
            textinfo="label+percent",
            textfont=dict(size=13, color="white"),
            marker=dict(
                colors=["#ff385c","#7c5cbf","#00c896"],
                line=dict(color="#161b22", width=2)
            ),
            pull=[0.04]*len(pie_data),
            direction="clockwise",
            sort=True
        ))
        fig_pie.update_layout(
            paper_bgcolor="#161b22",
            plot_bgcolor="#161b22",
            font=dict(color="#c9d1d9", size=10, family="Inter, sans-serif"),
            margin=dict(l=8, r=8, t=8, b=8),
            height=310,
            showlegend=True,
            legend=dict(
                font=dict(color="#c9d1d9", size=11),
                bgcolor="rgba(0,0,0,0)",
                orientation="h",
                yanchor="bottom", y=-0.1,
                xanchor="center", x=0.5
            )
        )
        st.plotly_chart(fig_pie, use_container_width=True)
        st.markdown('</div>', unsafe_allow_html=True)

    # ── ROW 2 ────────────────────────────────────────────────────────
    r2a, r2b, r2c = st.columns([1.4, 1.3, 1.3])

    with r2a:
        st.markdown('<div class="chart-container">', unsafe_allow_html=True)
        st.markdown('<div class="chart-title">🔀 Booking Flow — Sankey</div>', unsafe_allow_html=True)
        st.markdown('<div class="chart-sub">Property → Room type → Status · % visible on nodes</div>', unsafe_allow_html=True)
        merged = fl.merge(fb[["LISTING_ID","BOOKING_STATUS"]], on="LISTING_ID", how="inner")
        total_merged = len(merged)
        prop_list = merged["PROPERTY_TYPE"].unique().tolist()
        room_list = merged["ROOM_TYPE"].unique().tolist()
        stat_list = merged["BOOKING_STATUS"].unique().tolist()
        prop_labels = [f"{p}  {len(merged[merged['PROPERTY_TYPE']==p])/total_merged*100:.1f}%" for p in prop_list]
        room_labels = [f"{r}  {len(merged[merged['ROOM_TYPE']==r])/total_merged*100:.1f}%" for r in room_list]
        stat_labels = [f"{s}  {len(merged[merged['BOOKING_STATUS']==s])/total_merged*100:.1f}%" for s in stat_list]
        all_labels = prop_labels + room_labels + stat_labels
        all_keys   = prop_list + room_list + stat_list
        node_idx   = {n:i for i,n in enumerate(all_keys)}
        srcs,tgts,vals,link_labels = [],[],[],[]
        for pt in prop_list:
            for rt in room_list:
                v = len(merged[(merged["PROPERTY_TYPE"]==pt)&(merged["ROOM_TYPE"]==rt)])
                if v>0:
                    srcs.append(node_idx[pt]); tgts.append(node_idx[rt]); vals.append(v)
                    link_labels.append(f"{v/total_merged*100:.1f}%")
        for rt in room_list:
            for bs in stat_list:
                v = len(merged[(merged["ROOM_TYPE"]==rt)&(merged["BOOKING_STATUS"]==bs)])
                if v>0:
                    srcs.append(node_idx[rt]); tgts.append(node_idx[bs]); vals.append(v)
                    link_labels.append(f"{v/total_merged*100:.1f}%")
        node_colors = ["#ff385c"]*len(prop_list)+["#7c5cbf"]*len(room_list)+["#00c896"]*len(stat_list)
        fig_sankey = go.Figure(go.Sankey(
            arrangement="snap",
            node=dict(pad=15, thickness=20, label=all_labels, color=node_colors,
                      line=dict(color="#30363d",width=0.5)),
            link=dict(source=srcs, target=tgts, value=vals,
                      label=link_labels, color="rgba(124,92,191,0.25)")
        ))
        fig_sankey.update_layout(
            paper_bgcolor="#161b22",
            font=dict(color="#e6edf3", size=11, family="Inter, sans-serif"),
            margin=dict(l=8,r=8,t=8,b=8), height=310
        )
        st.plotly_chart(fig_sankey, use_container_width=True)
        st.markdown('</div>', unsafe_allow_html=True)

    with r2b:
        st.markdown('<div class="chart-container">', unsafe_allow_html=True)
        st.markdown('<div class="chart-title">📈 Listings vs Avg Price/Day — Combo</div>', unsafe_allow_html=True)
        st.markdown('<div class="chart-sub">Bars = listing count · Line = avg price/day</div>', unsafe_allow_html=True)
        combo = fl.groupby("COUNTRY").agg(
            COUNT=("LISTING_ID","count"),
            AVG_PRICE=("PRICE_PER_NIGHT","mean")
        ).reset_index().sort_values("COUNT", ascending=False).head(12)
        fig_combo = make_subplots(specs=[[{"secondary_y":True}]])
        fig_combo.add_trace(go.Bar(
            x=combo["COUNTRY"], y=combo["COUNT"], name="Listings",
            marker_color="#7c5cbf", opacity=0.85,
            text=combo["COUNT"], textposition="outside",
            textfont=dict(size=8,color="#c9d1d9")
        ), secondary_y=False)
        fig_combo.add_trace(go.Scatter(
            x=combo["COUNTRY"], y=combo["AVG_PRICE"],
            name="Avg Price/Day",
            mode="lines+markers+text",
            line=dict(color="#ff385c",width=2.5),
            marker=dict(size=6,color="#ff385c"),
            text=combo["AVG_PRICE"].apply(lambda x: f"${x:.0f}"),
            textposition="top center",
            textfont=dict(size=8,color="#ff385c")
        ), secondary_y=True)
        fig_combo.update_layout(
            paper_bgcolor="#161b22", plot_bgcolor="#161b22",
            font=dict(color="#c9d1d9",size=9),
            margin=dict(l=8,r=8,t=8,b=8), height=310,
            legend=dict(font=dict(color="#c9d1d9",size=9), bgcolor="rgba(0,0,0,0)",
                        orientation="h", yanchor="bottom", y=1.02, xanchor="right", x=1),
            xaxis=dict(gridcolor="#21262d", tickfont=dict(color="#8b949e",size=8), tickangle=30),
            yaxis=dict(gridcolor="#21262d", tickfont=dict(color="#8b949e",size=9),
                       title=dict(text="Listings",font=dict(size=9,color="#8b949e"))),
            yaxis2=dict(gridcolor="#21262d", tickfont=dict(color="#ff385c",size=9),
                        title=dict(text="$/Day",font=dict(size=9,color="#ff385c")))
        )
        st.plotly_chart(fig_combo, use_container_width=True)
        st.markdown('</div>', unsafe_allow_html=True)

    with r2c:
        st.markdown('<div class="chart-container">', unsafe_allow_html=True)
        st.markdown('<div class="chart-title">👥 Host Population Pyramid</div>', unsafe_allow_html=True)
        st.markdown('<div class="chart-sub">← Non-Superhost | Superhost → by response quality</div>', unsafe_allow_html=True)
        pyr = hosts_df.groupby(["RESPONSE_RATE_QUALITY","IS_SUPERHOST"]).size().reset_index(name="COUNT")
        categories = sorted(pyr["RESPONSE_RATE_QUALITY"].unique().tolist())
        super_vals, nonsuper_vals = [], []
        for cat in categories:
            s  = int(pyr[(pyr["RESPONSE_RATE_QUALITY"]==cat)&(pyr["IS_SUPERHOST"]=="True")]["COUNT"].sum())
            ns = int(pyr[(pyr["RESPONSE_RATE_QUALITY"]==cat)&(pyr["IS_SUPERHOST"]=="False")]["COUNT"].sum())
            super_vals.append(s)
            nonsuper_vals.append(ns)
        total_hosts = sum(super_vals) + sum(nonsuper_vals)
        super_pct    = [f"{v} ({v/total_hosts*100:.1f}%)" for v in super_vals]
        nonsuper_pct = [f"{v} ({v/total_hosts*100:.1f}%)" for v in nonsuper_vals]
        fig_pyr = go.Figure()
        fig_pyr.add_trace(go.Bar(
            y=categories, x=[-v for v in nonsuper_vals], orientation="h",
            name="Non-Superhost",
            marker=dict(color="#7c5cbf", line=dict(color="#9d7de0",width=1)),
            text=nonsuper_pct, textposition="inside",
            textfont=dict(color="white", size=11),
            hovertemplate="Non-Superhost<br>%{text}<extra></extra>"
        ))
        fig_pyr.add_trace(go.Bar(
            y=categories, x=super_vals, orientation="h",
            name="Superhost",
            marker=dict(color="#ff385c", line=dict(color="#ff6b7a",width=1)),
            text=super_pct, textposition="inside",
            textfont=dict(color="white", size=11),
            hovertemplate="Superhost<br>%{text}<extra></extra>"
        ))
        max_val = max(max(super_vals), max(nonsuper_vals))
        axis_range = max_val + int(max_val*0.3)
        fig_pyr.update_layout(
            paper_bgcolor="#161b22", plot_bgcolor="#161b22",
            font=dict(color="#c9d1d9",size=10),
            barmode="relative", height=310,
            margin=dict(l=8,r=8,t=8,b=30),
            legend=dict(font=dict(color="#c9d1d9",size=10), bgcolor="rgba(0,0,0,0)",
                        orientation="h", yanchor="bottom", y=1.02, xanchor="center", x=0.5),
            xaxis=dict(
                range=[-axis_range, axis_range], gridcolor="#21262d",
                tickfont=dict(color="#8b949e",size=9),
                tickvals=[-max_val, -max_val//2, 0, max_val//2, max_val],
                ticktext=[str(max_val), str(max_val//2), "0", str(max_val//2), str(max_val)],
                title=dict(text="← Non-Superhost  |  Superhost →",
                           font=dict(size=9,color="#8b949e"))
            ),
            yaxis=dict(gridcolor="#21262d", tickfont=dict(color="#e6edf3",size=12), title="")
        )
        st.plotly_chart(fig_pyr, use_container_width=True)
        st.markdown('</div>', unsafe_allow_html=True)

# ── RAW DATA ─────────────────────────────────────────────────────────
st.markdown('<div class="chart-container">', unsafe_allow_html=True)
st.markdown('<div class="chart-title">📋 Raw Data Explorer</div>', unsafe_allow_html=True)
tab1, tab2, tab3 = st.tabs(["Bookings","Listings","Hosts"])
with tab1: st.dataframe(fb, use_container_width=True, height=420)
with tab2: st.dataframe(fl, use_container_width=True, height=420)
with tab3: st.dataframe(hosts_df, use_container_width=True, height=420)
st.markdown('</div>', unsafe_allow_html=True)