import re
import numpy as np
import pandas as pd
import plotly.express as px
import streamlit as st

st.set_page_config(page_title="Airbnb Market Insights", page_icon="⌂", layout="wide")

# Bright, high-contrast palette
BG = "#F3F6FF"
CARD = "#FFFFFF"
INK = "#172554"
MUTED = "#52627A"
ACCENT = "#2563EB"       # vivid blue
ACCENT_2 = "#F97316"     # orange
ACCENT_3 = "#8B5CF6"     # violet
ACCENT_4 = "#14B8A6"     # teal
GRID = "#E2E8F0"
CHART_COLORS = [ACCENT, ACCENT_2, ACCENT_3, ACCENT_4, "#EC4899", "#EAB308"]

st.markdown(f"""
<style>
  .stApp, [data-testid="stAppViewContainer"] {{
      background: {BG} !important; color: {INK} !important;
  }}
  .block-container {{ padding-top: 1.7rem; max-width: 1550px; }}
  [data-testid="stSidebar"] {{ background: #EAF0FF !important; border-right: 1px solid #D7E2FF; }}
  .stApp p, .stApp span, .stApp label, .stApp li,
  .stApp [data-testid="stCaptionContainer"],
  .stApp [data-testid="stMarkdownContainer"] {{ color: {INK}; }}
  h1, h2, h3, h4 {{ color: {INK} !important; }}
  [data-testid="stCaptionContainer"] {{ color: {MUTED} !important; }}
  div[data-testid="stMetric"] {{
      background: linear-gradient(135deg, #FFFFFF 0%, #EEF4FF 100%) !important;
      border: 1px solid #D6E2FF; border-top: 4px solid {ACCENT};
      padding: 16px 18px; border-radius: 15px;
      box-shadow: 0 5px 18px rgba(37, 99, 235, .07);
  }}
  div[data-testid="stMetricLabel"], div[data-testid="stMetricLabel"] *,
  div[data-testid="stMetricValue"], div[data-testid="stMetricValue"] *,
  div[data-testid="stMetricDelta"] {{ color: {INK} !important; opacity: 1 !important; }}
  div[data-testid="stMetricLabel"] {{ color: {MUTED} !important; }}
  button[data-baseweb="tab"] p, button[data-baseweb="tab"] span {{
      color: {INK} !important; opacity: 1 !important; font-weight: 600;
  }}
  button[data-baseweb="tab"][aria-selected="true"] p {{ color: {ACCENT} !important; }}
  [data-testid="stSidebar"] label, [data-testid="stSidebar"] p,
  [data-testid="stSidebar"] span {{ color: {INK} !important; }}
  [data-testid="stSidebar"] input {{ color: {INK} !important; }}
  .stButton button, .stDownloadButton button {{
      background: linear-gradient(90deg, {ACCENT}, {ACCENT_3}) !important;
      color: white !important; border: 0 !important; border-radius: 10px !important;
      font-weight: 650; padding: .55rem 1rem;
  }}
  .stButton button:hover, .stDownloadButton button:hover {{
      filter: brightness(1.08); box-shadow: 0 4px 14px rgba(37,99,235,.22);
  }}
  [data-testid="stDataFrame"] {{ color: {INK} !important; }}
  .upload-panel {{ background: white; padding: 1.2rem; border: 1px solid #D6E2FF;
      border-radius: 14px; box-shadow: 0 5px 18px rgba(37,99,235,.06); }}
</style>
""", unsafe_allow_html=True)

ALIASES = {
    "id": ["id", "listing_id"],
    "name": ["NAME", "name", "listing_name"],
    "host": ["Host_name", "host name", "host_name"],
    "borough": ["Neighbourhood_group", "neighbourhood group", "neighbourhood_group"],
    "neighbourhood": ["Neighbourhood", "neighbourhood"],
    "room": ["Room_type", "room type", "room_type"],
    "price": ["price"],
    "reviews": ["Number_of_reviews", "number of reviews", "number_of_reviews"],
    "rating": ["Review_rate_number", "review rate number", "review_rate_number"],
    "availability": ["Availability_365", "availability 365", "availability_365"],
    "min_nights": ["Minimum_nights", "minimum nights", "minimum_nights"],
    "verified": ["Host_identity_verified", "host_identity_verified"],
    "host_listings": ["Calculated_host_listings_count", "calculated host listings count"],
    "last_review": ["Last_review", "last review", "last_review"],
}

def find_col(df, key):
    for candidate in ALIASES[key]:
        if candidate in df.columns:
            return candidate
    return None

def clean_data(raw):
    df = raw.copy()
    # Normalize common column labels while retaining original fields.
    for key, candidates in ALIASES.items():
        col = find_col(df, key)
        if col and col != key:
            df = df.rename(columns={col: key})
    for col in ["price"]:
        if col in df:
            df[col] = pd.to_numeric(df[col].astype(str).str.replace(r"[$,]", "", regex=True), errors="coerce")
    for col in ["reviews", "rating", "availability", "min_nights", "host_listings"]:
        if col in df:
            df[col] = pd.to_numeric(df[col], errors="coerce")
    for col in ["borough", "neighbourhood", "room", "host", "verified"]:
        if col in df:
            df[col] = df[col].astype("string").str.strip()
    if "borough" in df:
        df["borough"] = df["borough"].replace({"brookln": "Brooklyn", "manhatan": "Manhattan"})
    if "id" in df:
        df = df.drop_duplicates(subset="id", keep="first")
    return df

def money(x):
    return "—" if pd.isna(x) else f"${x:,.0f}"

def style_fig(fig, height=340):
    fig.update_layout(
        height=height, paper_bgcolor=CARD, plot_bgcolor=CARD,
        font=dict(family="Inter, Arial, sans-serif", color=INK, size=12),
        margin=dict(l=18, r=18, t=48, b=18),
        title_font=dict(size=16, color=INK),
        legend_title_text="", legend=dict(font=dict(color=INK)),
        hoverlabel=dict(bgcolor="#172554", font_color="white", bordercolor="#172554"),
    )
    fig.update_xaxes(showgrid=True, gridcolor=GRID, zeroline=False,
                     title_font_color=MUTED, tickfont_color=INK)
    fig.update_yaxes(showgrid=True, gridcolor=GRID, zeroline=False,
                     title_font_color=MUTED, tickfont_color=INK)
    return fig

st.title("Airbnb Market Insights")
st.markdown('<p class="subtle">Explore listing supply, pricing, availability and guest feedback.</p>', unsafe_allow_html=True)

# Upload-first flow: the dashboard is intentionally hidden until a data file is supplied.
if "data" not in st.session_state:
    st.session_state.data = None

if st.session_state.data is None:
    st.markdown('<div class="upload-panel">', unsafe_allow_html=True)
    st.subheader("Start by uploading your Airbnb data")
    st.write("Upload a CSV file to load the dashboard. Your file is processed in this Streamlit session.")
    uploaded = st.file_uploader("Choose Airbnb CSV", type=["csv"], help="Use the Airbnb_Open_Data.csv file used in your analysis.")
    st.caption("Supported format: .csv · For large datasets, keep the raw CSV outside GitHub and upload it here.")
    if uploaded is not None:
        try:
            raw = pd.read_csv(uploaded, low_memory=False)
            if raw.empty:
                st.error("The CSV has no rows. Please choose a populated dataset.")
            else:
                st.session_state.data = clean_data(raw)
                st.rerun()
        except Exception as exc:
            st.error(f"Could not read this CSV: {exc}")
    st.markdown('</div>', unsafe_allow_html=True)
    st.stop()

df = st.session_state.data.copy()
st.sidebar.header("Dashboard controls")
if st.sidebar.button("Upload a different file", use_container_width=True):
    st.session_state.data = None
    st.rerun()

borough_col = "borough" if "borough" in df else None
room_col = "room" if "room" in df else None
boroughs = sorted(df[borough_col].dropna().astype(str).unique()) if borough_col else []
rooms = sorted(df[room_col].dropna().astype(str).unique()) if room_col else []
selected_boroughs = st.sidebar.multiselect("Neighbourhood group", boroughs, default=boroughs)
selected_rooms = st.sidebar.multiselect("Room type", rooms, default=rooms)

filtered = df.copy()
if borough_col:
    filtered = filtered[filtered[borough_col].astype(str).isin(selected_boroughs)]
if room_col:
    filtered = filtered[filtered[room_col].astype(str).isin(selected_rooms)]

price_col = "price" if "price" in filtered else None
if price_col and filtered[price_col].notna().any():
    pmin, pmax = float(filtered[price_col].min()), float(filtered[price_col].max())
    if pmin < pmax:
        lo, hi = st.sidebar.slider("Nightly price range ($)", min_value=float(np.floor(pmin)),
                                   max_value=float(np.ceil(pmax)), value=(float(np.floor(pmin)), float(np.ceil(pmax))))
        filtered = filtered[filtered[price_col].between(lo, hi)]

st.sidebar.caption(f"{len(filtered):,} of {len(df):,} rows shown")

# KPIs
k1, k2, k3, k4 = st.columns(4)
k1.metric("Listings", f"{len(filtered):,}")
host_col = "host" if "host" in filtered else None
k2.metric("Hosts", f"{filtered[host_col].nunique(dropna=True):,}" if host_col else "—")
k3.metric("Average nightly price", money(filtered[price_col].mean()) if price_col else "—")
reviews_col = "reviews" if "reviews" in filtered else None
k4.metric("Total reviews", f"{filtered[reviews_col].sum():,.0f}" if reviews_col else "—")

tab_overview, tab_price, tab_guest, tab_data = st.tabs(["Overview", "Pricing & availability", "Guest & host insights", "Data explorer"])

with tab_overview:
    left, right = st.columns(2)
    if borough_col:
        counts = filtered[borough_col].value_counts().rename_axis("Neighbourhood group").reset_index(name="Listings")
        fig = px.bar(counts, x="Neighbourhood group", y="Listings", color_discrete_sequence=CHART_COLORS, title="Listings by neighbourhood group")
        left.plotly_chart(style_fig(fig), use_container_width=True)
    else:
        left.info("No neighbourhood-group column found in this file.")
    if room_col:
        room_counts = filtered[room_col].value_counts().rename_axis("Room type").reset_index(name="Listings")
        fig = px.pie(room_counts, names="Room type", values="Listings", hole=.58,
                     color_discrete_sequence=CHART_COLORS, title="Room-type mix")
        fig.update_traces(textposition="inside", textinfo="percent+label")
        right.plotly_chart(style_fig(fig), use_container_width=True)
    else:
        right.info("No room-type column found in this file.")
    if "neighbourhood" in filtered and price_col:
        top = filtered.groupby("neighbourhood", dropna=True)[price_col].mean().nlargest(10).sort_values().reset_index()
        fig = px.bar(top, x=price_col, y="neighbourhood", orientation="h",
                     color_discrete_sequence=[ACCENT_3], title="10 highest average-priced neighbourhoods")
        st.plotly_chart(style_fig(fig, 390), use_container_width=True)

with tab_price:
    left, right = st.columns(2)
    if borough_col and price_col:
        agg = filtered.groupby(borough_col)[price_col].mean().sort_values(ascending=False).reset_index()
        fig = px.bar(agg, x=borough_col, y=price_col, color_discrete_sequence=[ACCENT], title="Average nightly price by neighbourhood group")
        left.plotly_chart(style_fig(fig), use_container_width=True)
    if "availability" in filtered and borough_col:
        agg = filtered.groupby(borough_col)["availability"].mean().reset_index()
        fig = px.bar(agg, x=borough_col, y="availability", color_discrete_sequence=[ACCENT_2], title="Average days available (out of 365)")
        right.plotly_chart(style_fig(fig), use_container_width=True)
    if price_col:
        valid = filtered[price_col].dropna()
        if len(valid):
            q1, q3 = valid.quantile([.25, .75])
            iqr = q3 - q1
            upper = q3 + 1.5 * iqr
            normal = filtered[filtered[price_col].between(max(0, q1 - 1.5 * iqr), upper)]
            fig = px.histogram(normal, x=price_col, nbins=40, color_discrete_sequence=[ACCENT],
                               title="Nightly price distribution (IQR outliers excluded)")
            st.plotly_chart(style_fig(fig), use_container_width=True)
            st.caption(f"Histogram excludes prices outside the IQR bounds ({money(max(0, q1-1.5*iqr))}–{money(upper)}); headline metrics above use the selected rows.")

with tab_guest:
    left, right = st.columns(2)
    if "rating" in filtered and room_col:
        agg = filtered.groupby(room_col)["rating"].mean().reset_index()
        fig = px.bar(agg, x=room_col, y="rating", color_discrete_sequence=[ACCENT], title="Average review rating by room type")
        left.plotly_chart(style_fig(fig), use_container_width=True)
    if reviews_col and room_col:
        agg = filtered.groupby(room_col)[reviews_col].mean().reset_index()
        fig = px.bar(agg, x=room_col, y=reviews_col, color_discrete_sequence=[ACCENT_2], title="Average reviews per listing by room type")
        right.plotly_chart(style_fig(fig), use_container_width=True)
    if "verified" in filtered and price_col:
        agg = filtered.groupby("verified")[price_col].mean().reset_index()
        fig = px.bar(agg, x="verified", y=price_col, color_discrete_sequence=[ACCENT], title="Average price by host verification")
        st.plotly_chart(style_fig(fig), use_container_width=True)

with tab_data:
    st.subheader("Filtered listing records")
    st.dataframe(filtered, use_container_width=True, hide_index=True)
    csv = filtered.to_csv(index=False).encode("utf-8")
    st.download_button("Download filtered data as CSV", csv, "airbnb_filtered.csv", "text/csv")
    st.caption("The dashboard detects common column-name variations and skips charts when a required field is missing.")

st.divider()
st.caption("Airbnb Market Insights · Exploratory analysis, not official Airbnb pricing or booking data.")
