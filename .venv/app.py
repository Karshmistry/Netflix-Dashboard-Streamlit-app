# app.py
import streamlit as st
import pandas as pd
import plotly.express as px
import numpy as np
from wordcloud import WordCloud
import matplotlib.pyplot as plt
from typing import List

# ----------------------------
# 🏠 PAGE SETUP
# ----------------------------
st.set_page_config(page_title="Netflix Content Explorer", layout="wide")

st.markdown("""
    <style>
    .main { background-color: #111; color: #f4f4f4; }
    h1, h2, h3, h4 { color: #E50914 !important; }
    .stMetric label { color: #E50914 !important; }
    </style>
""", unsafe_allow_html=True)

# ----------------------------
# 📂 LOAD DATA
# ----------------------------
@st.cache_data
def load_data(path="netflix_titles.csv"):
    df = pd.read_csv(path)
    df = df.drop_duplicates()
    if "date_added" in df.columns:
        df["date_added"] = pd.to_datetime(df["date_added"], errors="coerce")
    df["country"] = df["country"].fillna("Unknown")
    df["listed_in"] = df["listed_in"].fillna("Unknown")
    df["genres_list"] = df["listed_in"].apply(lambda x: [g.strip() for g in x.split(",")])
    df["release_year"] = pd.to_numeric(df["release_year"], errors="coerce").fillna(0).astype(int)
    return df

df = load_data()

# ----------------------------
# 🎛 SIDEBAR FILTERS
# ----------------------------
st.sidebar.header("🎬 Filters")

types = sorted(df["type"].dropna().unique())
selected_types = st.sidebar.multiselect("Type", options=types, default=types)

years = sorted(df["release_year"].unique())
min_year, max_year = int(min(years)), int(max(years))
year_range = st.sidebar.slider("Release year range", min_value=min_year, max_value=max_year, value=(min_year, max_year))

country_counts = df["country"].value_counts()
top_countries = list(country_counts.head(50).index)
selected_countries = st.sidebar.multiselect("Country (Top 50)", options=top_countries, default=[])

all_genres = sorted({g for sub in df["genres_list"].tolist() for g in sub})
selected_genres = st.sidebar.multiselect("Genre", options=all_genres, default=[])

search_title = st.sidebar.text_input("🔍 Search title contains")

# ----------------------------
# 🧮 FILTER FUNCTION
# ----------------------------
def apply_filters(data: pd.DataFrame, types, year_min, year_max, countries, genres, title_search):
    d = data.copy()
    if types:
        d = d[d["type"].isin(types)]
    d = d[(d["release_year"] >= year_min) & (d["release_year"] <= year_max)]
    if countries:
        d = d[d["country"].isin(countries)]
    if genres:
        d = d[d["genres_list"].apply(lambda gs: any(g in gs for g in genres))]
    if title_search:
        d = d[d["title"].str.contains(title_search, case=False, na=False)]
    return d

filtered = apply_filters(df, selected_types, year_range[0], year_range[1], selected_countries, selected_genres, search_title)

# ----------------------------
# 🏁 DASHBOARD TITLE
# ----------------------------
st.title("🎥 Netflix Content Explorer")
st.markdown("Interactive dashboard to explore Netflix titles. Filters on left. Data source: Kaggle Netflix dataset.")

# ----------------------------
# 📊 KPIs
# ----------------------------
col1, col2, col3, col4 = st.columns(4)
col1.metric("Total Titles", f"{len(filtered):,}")
col2.metric("Unique Countries", f"{filtered['country'].nunique():,}")
col3.metric("Movies", f"{len(filtered[filtered['type']=='Movie']):,}")
col4.metric("TV Shows", f"{len(filtered[filtered['type']=='TV Show']):,}")

# ----------------------------
# 🎭 TOP GENRES
# ----------------------------
st.subheader("Top Genres")
genres_exploded = filtered.explode("genres_list")
genre_counts = genres_exploded["genres_list"].value_counts().reset_index()
genre_counts.columns = ["genre", "count"]
fig_genre = px.bar(genre_counts.head(15), x="genre", y="count", title="Top Genres (Filtered)",
                   labels={"count":"Number of Titles","genre":"Genre"},
                   color_discrete_sequence=["#E50914"])
st.plotly_chart(fig_genre, use_container_width=True)

# ----------------------------
# 📈 TITLES BY YEAR
# ----------------------------
st.subheader("Number of Titles by Release Year")
year_counts = filtered["release_year"].value_counts().sort_index().reset_index()
year_counts.columns = ["year","count"]
fig_year = px.line(year_counts, x="year", y="count", title="Titles Released per Year",
                   labels={"year":"Year","count":"Titles"}, markers=True,
                   color_discrete_sequence=["#E50914"])
st.plotly_chart(fig_year, use_container_width=True)

# ----------------------------
# 🌍 WORLD MAP (NEW)
# ----------------------------
st.subheader("🌍 Netflix Content Spread Across the World")
country_data = filtered["country"].value_counts().reset_index()
country_data.columns = ["country", "count"]
fig_map = px.choropleth(country_data,
                        locations="country",
                        locationmode="country names",
                        color="count",
                        color_continuous_scale="Reds",
                        title="Content Count by Country")
st.plotly_chart(fig_map, use_container_width=True)

# ----------------------------
# ⭐ RATINGS DISTRIBUTION (NEW)
# ----------------------------
if "rating" in filtered.columns:
    st.subheader("⭐ Ratings Distribution")
    rating_counts = filtered["rating"].value_counts().reset_index()
    rating_counts.columns = ["rating", "count"]
    fig_rating = px.pie(rating_counts, names="rating", values="count", title="Content Ratings Share",
                        color_discrete_sequence=px.colors.sequential.Reds)
    st.plotly_chart(fig_rating, use_container_width=True)

# ----------------------------
# 🎬 TOP DIRECTORS
# ----------------------------
st.subheader("Top Directors (by count)")
if "director" in filtered.columns:
    directors = filtered["director"].dropna().value_counts().head(10).reset_index()
    directors.columns = ["director","count"]
    fig_director = px.bar(directors, x="director", y="count",
                          color_discrete_sequence=["#E50914"],
                          title="Top Directors by Number of Titles")
    st.plotly_chart(fig_director, use_container_width=True)

# ----------------------------
# ☁️ WORDCLOUD
# ----------------------------
st.subheader("Most Frequent Words in Titles")
if not filtered.empty:
    text = " ".join(filtered["title"].dropna().tolist())
    wc = WordCloud(width=800, height=400, background_color="black", colormap="Reds").generate(text)
    fig, ax = plt.subplots(figsize=(10,5))
    ax.imshow(wc, interpolation="bilinear")
    ax.axis("off")
    st.pyplot(fig)

# ----------------------------
# 📋 TABLE
# ----------------------------
with st.expander("📄 Show Data Table (First 200 Rows)"):
    st.dataframe(filtered.head(200))

# ----------------------------
# ❤️ FOOTER
# ----------------------------
st.markdown("---")
st.markdown("Built with ❤️ using **Streamlit**, **Plotly**, **Pandas**, and **WordCloud**.  \
Data Source: [Netflix Titles (Kaggle)](https://www.kaggle.com/datasets/shivamb/netflix-shows)")
