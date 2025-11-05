# app.py
import streamlit as st
import pandas as pd
import plotly.express as px
import numpy as np
from typing import List

st.set_page_config(page_title="Netflix Content Explorer", layout="wide")

@st.cache_data
def load_data(path="netflix_titles.csv"):
    df = pd.read_csv(path)
    # Basic clean
    df = df.drop_duplicates()
    # Normalize columns
    if "date_added" in df.columns:
        df["date_added"] = pd.to_datetime(df["date_added"], errors="coerce")
    if "country" in df.columns:
        df["country"] = df["country"].fillna("Unknown")
    # Split genres (listed_in)
    if "listed_in" in df.columns:
        df["genres_list"] = df["listed_in"].fillna("Unknown").apply(lambda x: [g.strip() for g in x.split(",")])
    else:
        df["genres_list"] = df.apply(lambda _: ["Unknown"], axis=1)
    # Extract year (release_year exists; ensure numeric)
    if "release_year" in df.columns:
        df["release_year"] = pd.to_numeric(df["release_year"], errors="coerce").fillna(0).astype(int)
    return df

df = load_data()

# --- Sidebar filters ---
st.sidebar.header("Filters")
types = sorted(df["type"].dropna().unique()) if "type" in df.columns else ["Movie","TV Show"]
selected_types = st.sidebar.multiselect("Type", options=types, default=types)

years = sorted(df["release_year"].unique())
min_year, max_year = int(min(years)), int(max(years))
year_range = st.sidebar.slider("Release year range", min_value=min_year, max_value=max_year, value=(min_year, max_year))

# Countries - show top countries first
country_counts = df["country"].value_counts()
top_countries = list(country_counts.head(50).index)  # limit for UI
selected_countries = st.sidebar.multiselect("Country (top 50 shown)", options=top_countries, default=[])

# Genre multi-select - aggregate unique
all_genres = sorted({g for sub in df["genres_list"].tolist() for g in sub})
selected_genres = st.sidebar.multiselect("Genre", options=all_genres, default=[])

search_title = st.sidebar.text_input("Search title contains")

# Apply filters
def apply_filters(data: pd.DataFrame,
                  types: List[str],
                  year_min: int, year_max: int,
                  countries: List[str],
                  genres: List[str],
                  title_search: str):
    d = data.copy()
    if types:
        d = d[d["type"].isin(types)]
    d = d[(d["release_year"] >= year_min) & (d["release_year"] <= year_max)]
    if countries:
        d = d[d["country"].isin(countries)]
    if genres:
        # keep rows that contain any of selected genres
        d = d[d["genres_list"].apply(lambda gs: any(g in gs for g in genres))]
    if title_search:
        d = d[d["title"].str.contains(title_search, case=False, na=False)]
    return d

filtered = apply_filters(df, selected_types, year_range[0], year_range[1], selected_countries, selected_genres, search_title)

# --- Main layout ---
st.title("🎬 Netflix Content Explorer")
st.markdown("Interactive dashboard to explore Netflix titles. Filters on left. Data source: Kaggle dataset.")

# KPIs
col1, col2, col3, col4 = st.columns(4)
col1.metric("Total Titles", f"{len(filtered):,}")
col2.metric("Unique Countries", f"{filtered['country'].nunique():,}")
col3.metric("Movies", f"{len(filtered[filtered['type']=='Movie']):,}")
col4.metric("TV Shows", f"{len(filtered[filtered['type']=='TV Show']):,}")

# Top genres bar
st.subheader("Top Genres")
# explode genres for counting
genres_exploded = filtered.explode("genres_list")
genre_counts = genres_exploded["genres_list"].value_counts().reset_index()
genre_counts.columns = ["genre", "count"]
fig_genre = px.bar(genre_counts.head(15), x="genre", y="count", title="Top Genres (filtered)", labels={"count":"Number of Titles","genre":"Genre"})
st.plotly_chart(fig_genre, use_container_width=True)

# Releases by year
st.subheader("Number of Titles by Release Year")
year_counts = filtered["release_year"].value_counts().sort_index().reset_index()
year_counts.columns = ["year","count"]
fig_year = px.line(year_counts, x="year", y="count", title="Titles by Release Year", labels={"year":"Year","count":"Number of Titles"})
st.plotly_chart(fig_year, use_container_width=True)

# Top countries
st.subheader("Top Countries (by number of titles)")
country_counts_filtered = filtered["country"].value_counts().reset_index()
country_counts_filtered.columns = ["country","count"]
fig_country = px.bar(country_counts_filtered.head(15), x="country", y="count", title="Top Countries", labels={"count":"Number of Titles"})
st.plotly_chart(fig_country, use_container_width=True)

# Table preview + details expansion
with st.expander("Show data table (first 200 rows)"):
    st.dataframe(filtered.head(200))

# Optional: Show sample titles by selected genre
if selected_genres:
    st.subheader(f"Sample titles for genre(s): {', '.join(selected_genres)}")
    sample = filtered[filtered["genres_list"].apply(lambda gs: any(g in gs for g in selected_genres))][["title","type","country","release_year","listed_in","rating"]].drop_duplicates().head(15)
    st.table(sample.fillna("-"))

# Footer / notes
st.markdown("---")
st.markdown("Made with ❤️ using Streamlit, Pandas & Plotly. Dataset: Netflix titles from Kaggle.")
