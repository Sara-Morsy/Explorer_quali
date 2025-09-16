import streamlit as st
import pandas as pd
import numpy as np
import io

st.set_page_config(
    page_title="CSV Viewer",
    page_icon="📄",
    layout="wide",
)

# ---------- Data ----------
@st.cache_data(show_spinner=False)
def load_data(path: str) -> pd.DataFrame:
    df = pd.read_csv(path)
    df.columns = [str(c).strip() for c in df.columns]
    return df

DATA_PATH = "data/extract_wide_columns_per_value.csv"
df = load_data(DATA_PATH)

st.title("CSV Viewer")
st.caption(f"{len(df):,} rows · {len(df.columns):,} columns")

# ---------- Sidebar controls ----------
st.sidebar.header("Filters")

# Global text search (all columns)
q = st.sidebar.text_input("Search (all columns)").strip().lower()

# Auto-build per-column filters
with st.sidebar.expander("Column filters", expanded=False):
    filters = {}
    for col in df.columns:
        s = df[col]
        if pd.api.types.is_numeric_dtype(s):
            # handle numeric columns (guard against all-NaN)
            if s.notna().any():
                lo, hi = float(np.nanmin(s.values)), float(np.nanmax(s.values))
                v = st.slider(col, min_value=lo, max_value=hi, value=(lo, hi))
                filters[col] = v
        else:
            uniq = s.dropna().astype(str).unique().tolist() if s.notna().any() else []
            uniq_disp = uniq[:300]  # cap widget options for speed
            picked = st.multiselect(col, uniq_disp, default=[])
            text = st.text_input(f"{col} contains…", key=f"txt_{col}").strip()
            filters[col] = (picked, text)

# ---------- Apply filters ----------
fdf = df.copy()

# global search
if q:
    mask = pd.Series(False, index=fdf.index)
    for c in fdf.columns:
        mask |= fdf[c].astype(str).str.lower().str.contains(q, na=False)
    fdf = fdf[mask]

# per-column filters
for col, spec in filters.items():
    s = fdf[col]
    if isinstance(spec, tuple):
        picked, text = spec
        if picked:
            fdf = fdf[s.astype(str).isin(picked)]
        if text:
            fdf = fdf[s.astype(str).str.contains(text, case=False, na=False)]
    else:
        lo, hi = spec
        fdf = fdf[s.between(lo, hi)]

# ---------- Main area ----------
left, right = st.columns([3, 1])

with left:
    st.subheader("Results")
    st.caption(f"{len(fdf):,} shown / {len(df):,} total")

    st.dataframe(fdf, use_container_width=True, hide_index=True)

    # Download filtered CSV
    csv_bytes = fdf.to_csv(index=False).encode("utf-8")
    st.download_button(
        "Download filtered CSV",
        data=csv_bytes,
        file_name="filtered.csv",
        mime="text/csv",
        use_container_width=True,
    )

with right:
    st.subheader("Details")
    # Choose an identifier column, default to first
    id_col = st.selectbox("Identifier column", df.columns, index=0)
    # Limit options for responsiveness
    options = fdf[id_col].astype(str).unique().tolist()[:1000]
    picked = st.selectbox("Pick a row", ["(none)"] + options)
    if picked != "(none)":
        st.dataframe(
            fdf[fdf[id_col].astype(str) == picked].reset_index(drop=True),
            use_container_width=True,
            hide_index=True,
        )

