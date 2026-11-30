"""
Movie Trends: an interactive class presentation of our EDA findings.

Run from the repo folder, after the pipeline has built and cleaned data/movies.db:
    pip install -r requirements.txt
    streamlit run src/app.py

Each "reel" is one slide: a headline finding, an interactive chart, and a takeaway.
Use the sidebar or the Prev / Next buttons to move through the talk. Turn on
"Presenter notes" in the sidebar to see talking points under each slide.
The analysis behind every slide is in movie_trends_eda.ipynb.

Adding a plot script and its slide
----------------------------------
1. Pull the latest main first (git pull origin main), and again just before opening your
   PR, so you build on the newest app.py.
2. Put the chart functions in src/plot_<topic>.py. Each function takes a DataFrame from
   load_clean_data.py and returns a Plotly figure, with no Streamlit code.
   plot_critics_audiences.py is the example to follow.
3. Add one import line under the "plot scripts" marker below.
4. Write a slide function under the "slides" marker, using header(), show() and
   takeaway(), with data from eda_frames(). critics_awards() is the example.
5. Add one entry to SLIDES (the "slide order" marker) where your slide should appear in
   the talk. Don't renumber anything: reel numbers update themselves.
6. Run streamlit run src/app.py and click through every slide.
7. Add your script to the "Repo layout" tree in README.md, above app.py.
"""

import sqlite3
from pathlib import Path

import numpy as np
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
import streamlit as st

import sys
sys.path.append(str(Path(__file__).resolve().parent))        # src/ holds the loader and chart modules
from load_clean_data import load_movies, load_movie_genres   # noqa: E402

# ---- plot scripts: one import line per script
import plot_critics_audiences as pca                         # noqa: E402  (S1-S3, S8)
import plot_box_office as pbo                                # noqa: E402  (Money slide)
import plot_genres_content as pgc                            # noqa: E402  (S4-S7)

st.set_page_config(page_title="What Makes a Movie Trend?", page_icon="🎬", layout="wide")

DB_PATH = Path(__file__).resolve().parent.parent / "data" / "movies.db"   # repo/data/movies.db

# ---------------------------------------------------------------- movie theater theme
GOLD = "#E8B931"
RED = "#C1121F"
CREAM = "#F4EBD0"
DIM = "rgba(244,235,208,0.22)"

st.markdown(f"""
<style>
@import url('https://fonts.googleapis.com/css2?family=Limelight&family=Bebas+Neue&family=Inter:wght@400;600&display=swap');

.stApp {{
    background: radial-gradient(ellipse at top, #2a0a0d 0%, #0d0b0e 55%, #050405 100%);
    color: {CREAM}; font-family: 'Inter', sans-serif;
}}
header[data-testid="stHeader"] {{ background: transparent; }}

section[data-testid="stSidebar"] {{
    background: repeating-linear-gradient(90deg, #4a0710 0px, #6b0b17 14px, #4a0710 28px);
    border-right: 3px solid {GOLD};
}}
section[data-testid="stSidebar"] * {{ color: {CREAM} !important; }}
section[data-testid="stSidebar"] h1 {{
    font-family: 'Bebas Neue', sans-serif; letter-spacing: 3px; color: {GOLD} !important;
}}

.marquee {{
    text-align: center; padding: 14px 10px 10px; margin: 0 0 14px;
    border: 6px dotted {GOLD}; border-radius: 14px;
    background: #140708; box-shadow: 0 0 24px rgba(232,185,49,0.35), inset 0 0 18px rgba(193,18,31,0.4);
}}
.marquee h1 {{
    font-family: 'Limelight', serif; font-size: 2.6rem; margin: 0; color: {GOLD}; padding: 0;
    text-shadow: 0 0 8px rgba(232,185,49,0.8), 0 0 22px rgba(193,18,31,0.6);
}}
.marquee p {{
    font-family: 'Bebas Neue', sans-serif; letter-spacing: 6px; font-size: 1.1rem; margin: 4px 0 0; color: {CREAM};
}}

/* slide header: small kicker, big headline, one-line subtitle */
.kicker {{ font-family: 'Bebas Neue', sans-serif; letter-spacing: 4px; color: {RED}; font-size: 1.1rem;
          margin-bottom: -6px; filter: brightness(1.6); }}
.headline {{ font-family: 'Bebas Neue', sans-serif; letter-spacing: 1.5px; color: {GOLD};
            font-size: 2.7rem; line-height: 1.05; margin: 0 0 6px; }}
.subhead {{ color: {CREAM}; opacity: 0.85; font-size: 1.05rem; margin-bottom: 14px; }}

/* takeaway "ticket" under each chart */
.takeaway {{
    background: rgba(232,185,49,0.10); border: 2px dashed {GOLD}; border-radius: 10px;
    padding: 12px 16px; margin: 10px 0 6px; font-size: 1.05rem; color: {CREAM};
}}
.takeaway b {{ color: {GOLD}; }}

/* cards for the opening and closing slides */
.card {{
    background: rgba(20,7,8,0.75); border: 1px solid {GOLD}; border-radius: 12px;
    padding: 16px 18px; height: 100%; color: {CREAM};
}}
.card h4 {{ font-family: 'Bebas Neue', sans-serif; letter-spacing: 2px; color: {GOLD}; margin: 0 0 6px;
           font-size: 1.5rem; padding: 0; }}

h2, h3, [data-testid="stHeading"] * {{ font-family: 'Bebas Neue', sans-serif !important; letter-spacing: 2px; color: {GOLD} !important; }}
p, label, span, li, .stCaption, [data-testid="stCaptionContainer"] {{ color: {CREAM}; }}

[data-testid="stMetric"] {{
    background: {CREAM}; border-radius: 10px; padding: 12px 16px;
    border-left: 8px dashed {RED}; box-shadow: 0 4px 14px rgba(0,0,0,0.5);
}}
[data-testid="stMetric"] * {{ color: #2a0a0d !important; }}
[data-testid="stMetricValue"] {{ font-family: 'Bebas Neue', sans-serif; font-size: 2.2rem !important; }}

button[data-baseweb="tab"] p {{ font-family: 'Bebas Neue', sans-serif; letter-spacing: 1.5px; font-size: 1.2rem; }}
button[data-baseweb="tab"][aria-selected="true"] p {{ color: {GOLD}; }}
div[data-baseweb="select"] > div {{ background: #1c1012; border-color: {GOLD}; }}
[data-testid="stDataFrame"] {{ border: 1px solid {GOLD}; border-radius: 8px; }}
.stSlider [role="slider"] {{ background: {GOLD}; }}
.stButton > button {{ background: #1c1012; border: 2px solid {GOLD}; }}
.stButton > button:hover {{ background: {GOLD}; }}
.stButton > button:hover p {{ color: #140708; }}
</style>
""", unsafe_allow_html=True)

px.defaults.template = "plotly_dark"
px.defaults.color_discrete_sequence = [GOLD, RED, CREAM]


def style(fig, height=None):
    """Dark, transparent chart background with marquee-gold titles."""
    top, bottom = fig.layout.margin.t or 0, fig.layout.margin.b or 0   # room a chart made for buttons / slider
    fig.update_layout(
        paper_bgcolor="rgba(0,0,0,0)", plot_bgcolor="rgba(20,7,8,0.6)",
        font=dict(family="Inter, sans-serif", color=CREAM),
        title_font=dict(family="Bebas Neue, sans-serif", size=24, color=GOLD),
        legend=dict(font=dict(color=CREAM)), margin=dict(t=60, l=10, r=10, b=10),
    )
    if height:
        fig.update_layout(height=height)
    if "<br>" in (fig.layout.title.text or ""):               # title + subtitle needs more room above the chart
        top = max(top, 100)
    fig.update_layout(margin=dict(t=max(60, top), b=max(10, bottom)))
    for s in fig.layout.sliders:                              # slider labels readable on the dark background
        s.font.color = CREAM
        s.currentvalue.font.color = CREAM
    grid =dict(gridcolor="rgba(244,235,208,0.12)", zerolinecolor="rgba(244,235,208,0.25)",
                title_font=dict(color=CREAM), tickfont=dict(color=CREAM))
    fig.update_xaxes(**grid)
    fig.update_yaxes(**grid)
    return fig


# Fixed colors in plot scripts drawn for a white background -> theme colors (keys lower case)
DARK_SWAP = {"#636efa": GOLD, "black": CREAM, "#b0b7c3": DIM, "#ef553b": RED,
             "#1f77b4": GOLD}                              # plot_genres_content MAIN_COLOR


def dark_colors(fig):
    """Recolors a white-background chart for the dark theme: swaps DARK_SWAP colors on traces
    and labels, makes white label boxes dark, and uses dark hover boxes."""
    def swap(c):
        return DARK_SWAP.get(c.lower(), c) if isinstance(c, str) else c

    fig.update_layout(template="plotly_dark")
    for t in fig.data:
        if "marker" in t:
            t.marker.color = swap(t.marker.color)
        if "line" in t:
            t.line.color = swap(t.line.color)
    for a in fig.layout.annotations:
        a.font.color = swap(a.font.color)
        if a.bgcolor == "white":
            a.bgcolor = "#140708"
    return fig


def show(fig, height=None, dark=False, key=None):
    """Draws a chart in the theme. dark=True also recolors charts made for a white background.
    key: a unique name, needed when a slide can draw two identical charts (e.g. two "too few films" messages)."""
    if dark:
        dark_colors(fig)
    st.plotly_chart(style(fig, height), theme=None, width="stretch", key=key)


def header(kicker, headline, sub=None):
    """Slide title. On every slide after the opening, 'Reel N · ' is added to the kicker,
    where N is the slide's position in SLIDES, so reel numbers never need editing by hand."""
    i = NAMES.index(st.session_state.slide)
    if i > 0:
        kicker = f"Reel {i} · {kicker}"
    st.markdown(f'<div class="kicker">{kicker}</div><div class="headline">{headline}</div>'
                + (f'<div class="subhead">{sub}</div>' if sub else ""), unsafe_allow_html=True)


def takeaway(html):
    st.markdown(f'<div class="takeaway">🎟️ {html}</div>', unsafe_allow_html=True)


def card(title, body):
    return f'<div class="card"><h4>{title}</h4>{body}</div>'


def money(x):
    if pd.isna(x):
        return "n/a"
    return f"${x/1e9:,.2f}B" if x >= 1e9 else f"${x/1e6:,.1f}M"


# ---------------------------------------------------------------- data
@st.cache_data
def run_query(sql, params=()):
    conn = sqlite3.connect(DB_PATH)
    df = pd.read_sql_query(sql, conn, params=params)
    conn.close()
    return df


if not DB_PATH.exists():
    st.error("data/movies.db not found. Run the pipeline first (see README), then reload this page.")
    st.stop()

needed = {"movies_clean", "movie_genres_clean", "daily_snapshots_clean"}
have = set(run_query("SELECT name FROM sqlite_master WHERE type='table'")["name"])
if not needed <= have:
    st.error(f"Missing clean tables: {', '.join(sorted(needed - have))}. Run `python src/clean_snapshots.py` "
             "and `python src/clean_movies.py`, then reload this page.")
    st.stop()


@st.cache_data
def load_data():
    movies = run_query("SELECT * FROM movies_clean")
    movies["genre_list"] = movies["genres"].fillna("").str.split(", ")
    movies["label"] = movies["title"] + " (" + movies["year"].fillna(0).astype(int).astype(str).replace("0", "?") + ")"
    genres = run_query("SELECT * FROM movie_genres_clean")
    snaps = run_query("SELECT * FROM daily_snapshots_clean")
    snaps["age_days"] = (pd.to_datetime(snaps["snapshot_date"]) - pd.to_datetime(snaps["release_date"])).dt.days
    snaps["age_group"] = pd.cut(snaps["age_days"], [-100_000, -1, 30, 90, 365, 100_000],
                                labels=["Not out yet", "< 1 month", "1–3 months", "3–12 months", "1 year +"])
    return movies, genres, snaps


movies, genres, snaps = load_data()
hist = movies[(movies["in_history"] == 1) & (movies["is_short"] == 0)].copy()      # the even 1980-2025 sample
trending_movies = movies[movies["was_trending"] == 1]
trend = snaps[snaps["list_type"] == "trending"]
ALL_GENRES = sorted(genres["genre_name"].unique())

SNAP_DAYS = sorted(snaps["snapshot_date"].unique())


# ================================================================ slides
# ---- slides: one function per slide (see critics_awards() for one built on a plot script)
def opening():
    header("MLDS 400 · Topics in Data Engineering · Final project", "What makes a movie trend?",
           "We pulled 45 years of popular movies and a week of TMDb's daily trending lists into one pipeline. "
           "Here's what the data says.")
    c = st.columns(4)
    c[0].metric("Movies in the database", f"{len(movies):,}")
    c[1].metric("Years of history", f"{int(hist['year'].min())}–{int(hist['year'].max())}")
    c[2].metric("Daily snapshots", len(SNAP_DAYS))
    c[3].metric("Movies that trended", f"{len(trending_movies):,}")
    st.write("")
    a, b, d = st.columns(3)
    a.markdown(card("The question", "<p>What puts a movie on TMDb's trending list, and how do today's trending "
                    "movies compare with the most popular films of the last 45 years?</p>"), unsafe_allow_html=True)
    b.markdown(card("The data", "<p><b>TMDb</b>: trending &amp; now-playing lists, 125 most-voted films per year "
                    "(1980–2025), budgets, revenue, genres.<br><b>OMDb</b>: IMDb ratings, Metascore, awards.</p>"),
               unsafe_allow_html=True)
    d.markdown(card("The pipeline", "<p>Airflow DAG: check keys → build database → clean snapshots → "
                    "clean movies → quality checks → log run. Everything lands in SQLite.</p>"),
               unsafe_allow_html=True)


def the_data():
    header("The data", "Two datasets, one database",
           "An even history sample for long-term trends, and daily lists for what's hot right now. "
           "They barely overlap.")
    c = st.columns(4)
    c[0].metric("History sample (1980–2025)", f"{len(hist):,}", help="125 most-voted TMDb movies per year, features only")
    c[1].metric("Movies on daily lists", f"{int(movies['on_daily_lists'].sum()):,}")
    c[2].metric("In both", int(((movies["on_daily_lists"] == 1) & (movies["in_history"] == 1)).sum()))
    c[3].metric("Have Metascore", f"{hist['metascore'].notna().mean():.0%}",
                help="Share of the history sample with a critic score")

    pop = st.radio("Show completeness for", ["History sample", "Trending movies"], horizontal=True)
    df = hist if pop == "History sample" else trending_movies
    fields = {"Runtime": "runtime_min", "IMDb rating": "imdb_rating", "MPAA rating": "rated",
              "Metascore": "metascore", "Revenue": "revenue_usd", "Budget": "budget_usd",
              "ROI": "roi"}
    comp = pd.DataFrame({"field": list(fields), "pct": [df[c].notna().mean() * 100 for c in fields.values()]})
    comp = comp.sort_values("pct")
    comp["color"] = np.where(comp["pct"] < 50, "Under half", "Half or more")
    fig = px.bar(comp, x="pct", y="field", orientation="h", color="color", text=comp["pct"].round(0).astype(int).astype(str) + "%",
                 color_discrete_map={"Under half": RED, "Half or more": GOLD},
                 title=f"How complete is each field? ({pop.lower()}, n = {len(df):,})",
                 labels={"pct": "% of movies with a value", "field": "", "color": ""})
    fig.update_xaxes(range=[0, 105])
    show(fig, 420)
    takeaway(f"Every critic comparison uses <b>Metascore</b> ({hist['metascore'].notna().mean():.0%} of the history sample). "
             "Trending movies are mostly 2026 releases, too new for ratings or box office, so we study them "
             "with TMDb's own fields: rank, popularity, release date and genre.")


def over_time():
    header("45 years of popular movies", "Longer, pricier, and rated exactly the same",
           "Median per release year, history sample. Pick a measure and a genre.")
    metrics = {
        "Runtime (minutes)": ("runtime_min", "median"),
        "Budget ($M, nominal)": ("budget_usd", "median"),
        "Worldwide revenue ($M, nominal)": ("revenue_usd", "median"),
        "ROI (revenue / budget)": ("roi", "median"),
        "IMDb rating": ("imdb_rating", "median"),
        "Metascore": ("metascore", "median"),
        "% not in English": ("original_language", "non_en"),
        "% with US-only 'worldwide' revenue": ("revenue_is_us_only", "share"),
    }
    notes = {
        "Runtime (minutes)": "Median runtime grew about <b>10 minutes</b> since the 1980s.",
        "Budget ($M, nominal)": "Median budgets roughly <b>quadrupled</b> from the 1980s to the 2020s (not inflation-adjusted).",
        "Worldwide revenue ($M, nominal)": "Revenue climbed for 30 years, then <b>collapsed in 2020</b> and has only partly recovered. "
                                          "Pre-2000 revenue is often US-only, so early years are understated.",
        "ROI (revenue / budget)": "The typical popular film earns about <b>2–3× its budget</b>, in every era.",
        "IMDb rating": "Audiences rate new popular movies <b>no better or worse</b> than old ones.",
        "Metascore": "Critics' scores are <b>flat too</b>, just noisier.",
        "% not in English": "Non-English hits fell from the 1980s to the 2010s, and are <b>rising again</b> in the 2020s.",
        "% with US-only 'worldwide' revenue": "A <b>data-quality</b> finding: before 2000, TMDb's 'worldwide' revenue is often "
                                             "just the US total. We flag these and leave them out of money comparisons.",
    }
    a, b, c = st.columns([2, 2, 1])
    pick = a.selectbox("Measure", list(metrics))
    genre = b.selectbox("Genre", ["All genres"] + ALL_GENRES)
    band = c.toggle("Show middle 50%", value=False, help="Shade the 25th–75th percentile range")

    df = hist if genre == "All genres" else hist[hist["genre_list"].apply(lambda g: genre in g)]
    col, kind = metrics[pick]
    if kind == "median":
        scale = 1e6 if col in ("budget_usd", "revenue_usd") else 1
        g = df.groupby("year")[col]
        yearly = pd.DataFrame({"mid": g.median(), "lo": g.quantile(0.25), "hi": g.quantile(0.75)}) / scale
    else:
        vals = (df[col] != "en") if kind == "non_en" else (df[col] == 1)
        yearly = pd.DataFrame({"mid": vals.groupby(df["year"]).mean() * 100})
        band = False

    fig = go.Figure()
    if band:
        fig.add_trace(go.Scatter(x=yearly.index, y=yearly["hi"], line=dict(width=0), showlegend=False, hoverinfo="skip"))
        fig.add_trace(go.Scatter(x=yearly.index, y=yearly["lo"], fill="tonexty", fillcolor="rgba(232,185,49,0.18)",
                                 line=dict(width=0), name="Middle 50%", hoverinfo="skip"))
    fig.add_trace(go.Scatter(x=yearly.index, y=yearly["mid"], mode="lines+markers", name="Median" if kind == "median" else "Share",
                             line=dict(color=GOLD, width=3), marker=dict(size=5)))
    if col in ("budget_usd", "revenue_usd", "roi"):
        fig.add_vrect(x0=2019.5, x1=2021.5, fillcolor=RED, opacity=0.18, line_width=0,
                      annotation_text="COVID", annotation_position="top left", annotation_font_color=CREAM)
    fig.update_layout(title=f"{pick} · {genre.lower()} (n = {len(df):,})", xaxis_title="Release year",
                      yaxis_title=pick, showlegend=band)
    show(fig, 440)

    if kind == "median":
        dec = df.groupby("decade")[col].median() / (1e6 if col in ("budget_usd", "revenue_usd") else 1)
        cols = st.columns(len(dec))
        for (d, v), cc in zip(dec.items(), cols):
            cc.metric(f"{int(d)}s", f"{v:,.1f}")
    takeaway(notes[pick])


@st.cache_data
def eda_frames():
    """The loader's default sample (1980-2025 feature films), cached for the chart functions."""
    return load_movies(), load_movie_genres()


def genres_content():
    header("Genres & content", "Action rose, Comedy fell, and PG-13 took over",
           "What the films are: genres, MPAA ratings, languages and runtime. 1980–2025, 125 most-voted films per year.")
    movies_s, genres_s = eda_frames()
    t1, t2, t3, t4 = st.tabs(["Genres", "MPAA ratings", "Languages", "Runtime"])

    with t1:
        show(pgc.plot_genre_counts(genres_s), dark=True, key="genres_chart_counts")
        top5 = genres_s["genre_name"].value_counts().head(5).index.tolist()
        pick = st.multiselect("Genres to compare over time", sorted(genres_s["genre_name"].unique()), default=top5,
                              key="genres_pick")
        if pick:
            show(pgc.plot_top_genre_shares(genres_s, genre_list=pick), dark=True, key="genres_chart_shares")
        takeaway("Drama and Comedy are the biggest genres, but <b>Action grew from 21% to 33%</b> of films while "
                 "<b>Comedy fell from 41% to 29%</b>. Shares, not counts: the 2020s only cover six years.")
    with t2:
        show(pgc.plot_mpaa_shares(movies_s), dark=True, key="genres_chart_mpaa")
        takeaway("<b>PG-13 went from 10% to 38%</b> of films (it only began in mid-1984) while PG halved. "
                 "R stays the biggest group, and TV ratings rose to 8% in the 2020s as streaming films joined the list.")
    with t3:
        n = st.slider("Languages to show", 5, 15, 10, key="genres_languages")
        show(pgc.plot_language_counts(movies_s, top_n=n), dark=True, key="genres_chart_languages")
        takeaway("A caveat more than a finding: <b>86% of the films are in English</b>, because these are the "
                 "most-voted films on TMDb. Our findings describe well-known, mostly English-language films, not "
                 "world cinema.")
    with t4:
        show(pgc.plot_runtime_by_genre(genres_s), dark=True, key="genres_chart_runtime")
        takeaway("<b>History</b> (129 min), <b>War</b> (123) and Western (119) run longest; <b>Animation</b> (92) is "
                 "shortest. For runtime over the years, see the Over time slide.")


def critics_awards():
    header("Critics & awards", "Critics and audiences mostly agree, until you fix the scales",
           "Metascore (critics, 0–100) vs. IMDb rating (audiences, 1–10), as of Nov 2026.")
    movies_s, genres_s = eda_frames()
    t1, t2, t3, t4, t5 = st.tabs(["Do they agree?", "Who disagrees?", "Biggest gaps", "Oscars by genre",
                                  "Do Oscars pay?"])

    with t1:
        a, b = st.columns([1, 2])
        color = a.selectbox("Color dots by", ["Nothing", "Decade", "MPAA rating"])
        years = b.slider("Release years", 1980, 2025, (1980, 2025))
        sub = movies_s[movies_s["year"].between(*years)]
        show(pca.plot_critics_vs_audiences(sub, color_by={"Nothing": None, "Decade": "decade",
                                                          "MPAA rating": "rating_group"}[color]))
        takeaway("Critics and audiences <b>mostly agree</b> (r ≈ 0.74). In raw points critics are tougher: only "
                 "about 1 in 4 films sits above the dashed line.")
    with t2:
        method = st.radio("Measure the gap with", ["Percentile ranks (fair)", "Raw points (Metascore − IMDb × 10)"],
                          horizontal=True)
        m = "percentile" if method.startswith("Percentile") else "points"
        show(pca.plot_score_gap_by_genre(genres_s, method=m))      # slider under the chart steps through decades
        if m == "points":
            takeaway("In raw points <b>nearly every genre looks audience-favored</b>. That's a scale artifact: IMDb × 10 "
                     "runs ~9 points above Metascore and bunches up. Switch to percentile ranks.")
        else:
            takeaway("On a fair scale, critics rank <b>Horror</b> (and Family, Mystery) higher than audiences do; "
                     "audiences favor <b>Westerns, War and History</b>. The gap was near zero until the <b>2020s</b>, "
                     "when critics rated films well above audiences in nearly every genre. Use the decade slider.")
    with t3:
        a, b = st.columns(2)
        n = a.slider("Films each way", 5, 20, 10)
        method = b.radio("Rank by", ["Raw points", "Percentile ranks"], horizontal=True, key="gap_rank")
        show(pca.plot_biggest_score_gaps(movies_s, n=n, method="points" if method == "Raw points" else "percentile"))
        takeaway("Critics championed <i>I Saw the TV Glow</i>, <i>Moonlight</i> and even <i>Snow White</i> (2025: "
                 "IMDb 2.2, Metascore 50); audiences love comedies and thrillers critics panned "
                 "(<i>Billy Madison</i>, <i>Half Baked</i>, <i>I Am Sam</i>).")
    with t4:
        view = st.radio("Show", ["Oscar nods by genre and decade", "Genre mix of nominees"], horizontal=True)
        if view.startswith("Oscar nods"):
            show(pca.plot_oscars_by_genre(genres_s))                # buttons switch % of films / number of films
        else:
            show(pca.plot_oscar_genre_mix(genres_s))                # slider steps through decades
        takeaway("<b>History</b> (55–62% through the 2010s) and <b>War</b> films are the most Oscar-heavy; <b>Animation</b> jumped from "
                 "6% to 30–37% once Best Animated Feature began (2001); <b>Romance</b> fell from 34% to 13%. "
                 "By volume, nominees are mostly <b>Dramas</b>. Counts films with any win or nomination.")
    with t5:
        view = st.radio("Compare revenue", ["Overall", "At the same budget level"], horizontal=True)
        if view == "Overall":
            show(pca.plot_revenue_by_oscar_status(movies_s))
        else:
            show(pca.plot_revenue_by_budget_and_oscars(movies_s))
        takeaway("Compared with films of the same budget, Oscar winners earn <b>about twice as much</b> (1.9–2.3×); "
                 "nominees who don't win earn only 1.2–1.5×. The premium has narrowed in the <b>2020s</b> (~1.6×). "
                 "Lifetime box office in nominal USD, so this is an association, not proof of cause.")


def money_slide():
    header("Money", "Budget and buzz sell tickets. Reviews don't.",
           "Worldwide box office: films released 2000–2025 with verified figures. US box office: 1980–2025. "
           "Nominal USD, medians.")
    movies_s, _ = eda_frames()
    a, b = st.columns([1, 2])
    years = a.slider("Release years", 1980, 2025, (1980, 2025), key="money_years")
    pick_genres = b.multiselect("Genres (empty = all)", ALL_GENRES, key="money_genres")
    films = pbo.filter_movies(movies_s, years=years, genres=pick_genres)
    t1, t2, t3, t4, t5, t6 = st.tabs(["Budget vs. box office", "What predicts it?", "Blockbusters",
                                      "Return on investment", "Over time", "Where & when"])

    with t1:
        options = pbo.film_options(films)
        film = st.selectbox("Highlight a film", list(options), index=None, placeholder="Start typing a title…",
                            key="money_film")
        show(pbo.plot_budget_vs_box_office(films, highlight=options.get(film)), dark=True, key="money_chart_budget")
        takeaway("<b>86%</b> of films earn back their budget, but only <b>54%</b> reach 2.5×, a common rule of thumb "
                 "for real profit (all genres, 2000–2025).")
    with t2:
        market = st.radio("Box office", ["Worldwide", "US"], horizontal=True, key="money_market").lower()
        show(pbo.plot_box_office_predictors(films, market=market), dark=True, key="money_chart_predictors")
        factor = st.radio("Look closer at", ["Critic score", "Audience score", "Popularity"], horizontal=True,
                          key="money_factor")
        col = {"Critic score": "metascore", "Audience score": "imdb_rating", "Popularity": "imdb_votes"}[factor]
        show(pbo.plot_vs_box_office(films, col, market=market, highlight=options.get(film)), dark=True,
             key="money_chart_factor")
        takeaway("<b>Budget</b> (0.72) and <b>popularity</b> (0.56) go with box office; critic and audience "
                 "scores barely do (about 0). Reviews don't sell tickets for the typical film.")
    with t3:
        a, b = st.columns(2)
        rating = a.radio("Rating", ["Metascore", "IMDb rating"], horizontal=True, key="money_rating")
        cutoff = b.slider("Blockbuster cutoff (worldwide, $M)", 250, 1000, 500, step=50, key="money_cutoff")
        show(pbo.plot_blockbuster_ratings(films, "metascore" if rating == "Metascore" else "imdb_rating",
                                          threshold=cutoff * 1e6), dark=True, key="money_chart_blockbusters")
        takeaway("Hits are rarely panned: only <b>3%</b> of $500M+ blockbusters got unfavorable reviews, vs. 17% of "
                 "other films. Audiences like them more too: <b>16%</b> are rated 8+ on IMDb, vs. 4%.")
    with t4:
        view = st.radio("Group by", ["Genre", "Decade", "MPAA rating"], horizontal=True, key="money_roi")
        show(pbo.plot_roi_by(films, {"Genre": "genre", "Decade": "decade", "MPAA rating": "rating_group"}[view],
                             genres=pick_genres or None), dark=True, key="money_chart_roi")
        takeaway("<b>Animation</b> returns the most (3.5× its budget) and Westerns the least (1.8×). "
                 "<b>G-rated</b> films return 4.0×.")
    with t5:
        a, b = st.columns([2, 1])
        market5 = a.radio("Box office", ["US", "Worldwide"], horizontal=True, key="money_market5").lower()
        budget = b.checkbox("Show budget", value=True, key="money_budget")
        show(pbo.plot_box_office_over_time(films, market=market5, show_budget=budget), dark=True, key="money_chart_over_time")
        takeaway("Budgets and box office rose together until <b>COVID-19</b> (shaded) cut box office in 2020–2021. "
                 "Nominal dollars, not adjusted for inflation.")
    with t6:
        share_by = st.radio("US share of box office by", ["Release year", "Genre"], horizontal=True,
                            key="money_share")
        show(pbo.plot_us_share(films, "year" if share_by == "Release year" else "genre",
                               genres=pick_genres or None), dark=True, key="money_chart_us_share")
        months_by = st.radio("Release months by", ["Median US box office", "Number of films"], horizontal=True,
                             key="money_months")
        show(pbo.plot_release_months(films, "box_office" if months_by.startswith("Median") else "films"), dark=True,
             key="money_chart_months")
        takeaway("The US share of the typical film's box office fell from <b>56%</b> (2000) to as low as 38% (2013). "
                 "<b>June</b> releases earn the most in the US ($58M median), September the least ($19M).")


def now_showing():
    header("Now showing", "What's on the marquee today?",
           "TMDb's trending and now-playing lists, one snapshot per pipeline run. Colors show how old each movie is.")
    a, b, c = st.columns(3)
    day = a.selectbox("Day", SNAP_DAYS[::-1])
    lst = b.selectbox("List", ["trending", "now_playing"], format_func=lambda s: s.replace("_", " ").title())
    n = c.slider("Show top", 5, 50, 20, step=5)
    snap = snaps[(snaps["snapshot_date"] == day) & (snaps["list_type"] == lst)].nsmallest(n, "rank")
    age_colors = {"Not out yet": CREAM, "< 1 month": GOLD, "1–3 months": "#E07A1F",
                  "3–12 months": RED, "1 year +": "#6B4C4C"}
    fig = px.bar(snap.sort_values("rank", ascending=False), x="popularity", y="title", orientation="h",
                 color="age_group", color_discrete_map=age_colors,
                 category_orders={"age_group": list(age_colors)},
                 hover_data={"rank": True, "release_date": True, "vote_average": ":.1f", "age_group": False},
                 labels={"popularity": "TMDb popularity", "title": "", "age_group": "Released"},
                 title=f"Top {n} {lst.replace('_', ' ')} on {day}")
    show(fig, max(420, 26 * len(snap)))
    takeaway("Notice the colors: the trending list is almost all <b>brand-new or upcoming</b> releases. "
             "And rank ≠ popularity bar length: TMDb's trending rank measures today's activity, not its popularity score.")
    with st.expander("See the list as a table"):
        st.dataframe(snap[["rank", "title", "release_date", "age_days", "popularity", "vote_average", "vote_count"]],
                     hide_index=True, width="stretch")


def why_trend():
    header("The answer", "What makes a movie trend? Being new.",
           "One week of trending lists: timing, staying power, quality and genre.")
    t1, t2, t3, t4 = st.tabs(["Timing", "Staying power", "Does quality matter?", "Genres"])

    with t1:
        lst = st.radio("Compare", ["Trending", "Now playing", "Both"], horizontal=True)
        df = snaps if lst == "Both" else snaps[snaps["list_type"] == lst.lower().replace(" ", "_")]
        share = (df.groupby(["list_type", "age_group"], observed=False).size()
                   .groupby(level=0).transform(lambda s: s / s.sum() * 100).rename("pct").reset_index())
        share["list_type"] = share["list_type"].str.replace("_", " ").str.title()
        fig = px.bar(share, x="age_group", y="pct", color="list_type", barmode="group",
                     color_discrete_map={"Trending": GOLD, "Now Playing": RED},
                     text=share["pct"].round(0).astype(int).astype(str) + "%",
                     labels={"age_group": "Movie's age on the day it was listed", "pct": "% of list entries", "list_type": ""},
                     title="How old are the movies on each list?")
        show(fig, 420)
        tr = snaps[snaps["list_type"] == "trending"]
        c = st.columns(3)
        c[0].metric("Trending entries under 3 months old", f"{(tr['age_days'].between(0, 90)).mean():.0%}")
        c[1].metric("Not even released yet", f"{(tr['age_days'] < 0).mean():.0%}")
        c[2].metric("Trending movies from 2026+", f"{(trending_movies['year'] >= 2026).mean():.0%}")
        takeaway("Trending is about <b>timing</b>. Nearly 2 in 3 entries are under 3 months old, about 1 in 10 is "
                 "pre-release hype, and almost nothing older than a year makes the list.")

    with t2:
        days_on = trend.groupby("tmdb_id").agg(title=("title", "first"), days=("snapshot_date", "nunique"),
                                               best=("rank", "min"), avg=("rank", "mean"))
        a, b = st.columns(2)
        with a:
            vc = days_on["days"].value_counts().sort_index().reset_index()
            fig = px.bar(vc, x="days", y="count", color_discrete_sequence=[GOLD],
                         labels={"days": f"Days on the trending list (of {len(SNAP_DAYS)})", "count": "Movies"},
                         title=f"{len(days_on)} movies trended this week")
            show(fig, 360)
        with b:
            rows = []
            for d1, d2 in zip(SNAP_DAYS, SNAP_DAYS[1:]):
                A, B = trend[trend["snapshot_date"] == d1], trend[trend["snapshot_date"] == d2]
                rows.append({"day": d2,
                             "Whole list": len(set(A["tmdb_id"]) & set(B["tmdb_id"])) / len(A) * 100,
                             "Top 10": len(set(A[A["rank"] <= 10]["tmdb_id"]) & set(B[B["rank"] <= 10]["tmdb_id"])) * 10})
            churn = pd.DataFrame(rows).melt("day", var_name="part", value_name="kept")
            fig = px.line(churn, x="day", y="kept", color="part", markers=True,
                          color_discrete_map={"Whole list": GOLD, "Top 10": RED},
                          labels={"day": "Snapshot", "kept": "% still there from the previous snapshot", "part": ""},
                          title="Who stays from one snapshot to the next?")
            fig.update_yaxes(range=[0, 105])
            show(fig, 360)
        st.markdown("**On the list every single day**")
        regulars = days_on[days_on["days"] == len(SNAP_DAYS)].sort_values("avg").head(10)
        st.dataframe(regulars.rename(columns={"best": "best rank", "avg": "average rank"}).round(1),
                     hide_index=True, width="stretch")
        rho = days_on["best"].corr(days_on["days"], method="spearman")
        takeaway(f"About <b>1 in 4</b> movies drop off between snapshots, but the top is sticky, and movies that climb "
                 f"higher stay longer (ρ = {rho:.2f}). The all-week regulars are mostly <b>franchises</b>.")

    with t3:
        opts = {"TMDb popularity score": ("popularity", True), "TMDb rating (reliable only)": ("vote_average", False),
                "Number of TMDb votes": ("vote_count", True), "Days since release": ("age_days", False)}
        pick = st.radio("Plot trending rank against", list(opts), horizontal=True)
        col, logy = opts[pick]
        df = trend if col != "vote_average" else trend[trend["reliable_vote_average"] == "yes"]
        df = df[df[col] > 0] if logy else df
        fig = px.scatter(df, x="rank", y=col, log_y=logy, hover_name="title", opacity=0.6,
                         hover_data={"snapshot_date": True}, color_discrete_sequence=[GOLD],
                         labels={"rank": "Trending rank (1 = top)", col: pick},
                         title=f"Trending rank vs. {pick.lower()}")
        fig.update_traces(marker=dict(size=7))
        a, b = st.columns([3, 1])
        with a:
            show(fig, 440)
        with b:
            st.metric("Spearman ρ", f"{df['rank'].corr(df[col], method='spearman'):.2f}")
            st.caption("Near 0 = rank has nothing to do with it. Negative = higher values go with better (lower) ranks.")
        takeaway("Rank has <b>no relationship with rating or vote count</b>, only a moderate one with popularity. "
                 "Trending measures <b>attention right now</b>, not quality.")

    with t4:
        def share(ids):
            sub = genres[genres["tmdb_id"].isin(ids)]
            return sub.groupby("genre_name")["tmdb_id"].nunique() / len(set(ids)) * 100
        lift = pd.DataFrame({"trending": share(trending_movies["tmdb_id"]),
                             "baseline": share(hist[hist["decade"] == 2020]["tmdb_id"])}).fillna(0)
        lift["n"] = genres[genres["tmdb_id"].isin(trending_movies["tmdb_id"])].groupby("genre_name").size()
        lift = lift[lift["n"] >= 10]
        lift["lift"] = lift["trending"] / lift["baseline"]
        lift = lift.sort_values("lift").reset_index()
        lift["side"] = np.where(lift["lift"] >= 1, "More common on trending", "Less common on trending")
        fig = px.bar(lift, x="lift", y="genre_name", orientation="h", color="side",
                     color_discrete_map={"More common on trending": GOLD, "Less common on trending": DIM},
                     hover_data={"trending": ":.1f", "baseline": ":.1f", "n": True, "side": False},
                     labels={"lift": "Share on trending ÷ share among 2020s popular films", "genre_name": "",
                             "side": "", "trending": "% of trending", "baseline": "% of 2020s films", "n": "trending movies"},
                     title="Which genres show up on trending more than usual?")
        fig.add_vline(x=1, line_dash="dash", line_color=CREAM)
        show(fig, 500)
        takeaway("Genre matters <b>less than timing</b>. Animation shows up a bit more (holiday season); Mystery, Horror "
                 "and Sci-Fi a bit less. One late-November week is a small, seasonal window, so treat this as a hint.")


def takeaways():
    header("Roll credits", "What we learned",
           "Trending is a measure of attention, not quality.")
    a, b, c = st.columns(3)
    a.markdown(card("What makes a movie trend", "<ul><li><b>Being new</b>: ~2 in 3 entries are under 3 months old"
                    "</li><li><b>Pre-release hype</b>: ~1 in 10 isn't out yet</li><li><b>Franchises</b> hold the "
                    "top spots all week</li><li>Ratings and genre <b>barely matter</b></li></ul>"), unsafe_allow_html=True)
    b.markdown(card("45 years of popular movies", "<ul><li>~10 minutes <b>longer</b></li><li>Budgets ~4× "
                    "<b>bigger</b> (nominal)</li><li>Action up, Comedy down; <b>PG-13</b> took over</li><li>Revenue <b>crashed in 2020</b></li><li>Ratings <b>flat</b>; critics and "
                    "audiences mostly agree</li></ul>"), unsafe_allow_html=True)
    c.markdown(card("Money", "<ul><li>86% earn back their budget, only <b>54% reach 2.5×</b></li><li>Budget and "
                    "popularity predict box office; <b>ratings don't</b></li><li>Blockbusters are <b>rarely panned</b>"
                    "</li><li><b>Animation</b> returns the most (3.5×)</li></ul>"), unsafe_allow_html=True)
    st.write("")
    x, y = st.columns(2)
    x.markdown(card("Data lessons", "<ul><li>Compare scores on the <b>same scale</b>, or the conclusion flips</li>"
                    "<li>'Worldwide' revenue before 2000 is often US-only</li></ul>"), unsafe_allow_html=True)
    y.markdown(card("Caveats &amp; next steps", "<ul><li>History = 125 <b>most-voted</b> films per year</li>"
                    "<li>Money is nominal (not inflation-adjusted)</li><li>Only <b>6 days</b> of lists so far: "
                    "schedule the DAG daily to track trends over months</li></ul>"), unsafe_allow_html=True)


def lookup():
    header("Audience requests", "Look up any movie",
           "Type a title. Percentiles compare against the 1980–2025 history sample.")
    labels = movies.sort_values(["was_trending", "imdb_votes"], ascending=False)["label"].tolist()
    pick = st.selectbox("Movie", labels, index=None, placeholder="Start typing a title…")
    if pick is None:
        st.info("Pick a movie above. Trending movies are listed first.")
    else:
        m = movies[movies["label"] == pick].iloc[0]

        def pct(col):
            if pd.isna(m[col]):
                return None
            return f"{(hist[col].dropna() < m[col]).mean():.0%} percentile"

        st.markdown(f"### {m['title']}")
        st.caption(f"{m['release_date']} · {m['genres'] or 'no genres'} · {m['rated'] or 'unrated'} · "
                   f"{'' if pd.isna(m['runtime_min']) else f'{int(m.runtime_min)} min'}")
        c = st.columns(5)
        c[0].metric("IMDb", "n/a" if pd.isna(m["imdb_rating"]) else m["imdb_rating"], pct("imdb_rating"), delta_color="off")
        c[1].metric("Metascore", "n/a" if pd.isna(m["metascore"]) else int(m["metascore"]), pct("metascore"), delta_color="off")
        c[2].metric("Budget", money(m["budget_usd"]))
        c[3].metric("Revenue", money(m["revenue_usd"]))
        c[4].metric("ROI", "n/a" if pd.isna(m["roi"]) else f"{m['roi']:.1f}×", pct("roi"), delta_color="off")
        if isinstance(m["awards"], str) and m["awards"]:
            st.markdown(f"🏆 {m['awards']}")
        hist_rows = snaps[snaps["tmdb_id"] == m["tmdb_id"]]
        if len(hist_rows):
            fig = px.line(hist_rows, x="snapshot_date", y="rank", color="list_type", markers=True,
                          color_discrete_map={"trending": GOLD, "now_playing": RED},
                          labels={"snapshot_date": "Snapshot", "rank": "Rank", "list_type": "List"},
                          title="Rank on the daily lists")
            fig.update_yaxes(autorange="reversed")
            show(fig, 320)
        else:
            st.caption("Never appeared on the trending or now-playing lists.")

    with st.expander("Browse the clean tables"):
        table = st.selectbox("Table", ["movies_clean", "movie_genres_clean", "daily_snapshots_clean", "pipeline_runs"])
        df = run_query(f"SELECT * FROM {table}")
        st.caption(f"{len(df):,} rows")
        st.dataframe(df, hide_index=True, width="stretch")


# ---- slide order: add one entry per slide
# "Sidebar name": (slide function, presenter notes). The order here is the order of the talk:
# sidebar numbers, "Reel N" headings and the Prev / Next buttons all follow it.
SLIDES = {
    "Opening": (opening,
                "Introduce the team and the question. The pipeline is the data-engineering half; this talk is the "
                "analysis half. Everything here comes from the clean tables the DAG builds."),
    "The data": (the_data,
                 "Point out that only a handful of movies are in both datasets. Toggle to 'Trending movies' to show how empty their "
                 "ratings are."),
    "Over time": (over_time,
                  "Start on runtime, then budget and revenue (point out the COVID band), then IMDb rating to show "
                  "it's flat. Save the US-only revenue measure as the data-quality punchline. Ask the room to pick "
                  "a genre."),
    "Genres & content": (genres_content,
                         "Genres tab: point at Action vs. Comedy, and let the room add a genre to the picker. MPAA tab: "
                         "PG-13 didn't exist before mid-1984. Languages: say it plainly, our findings are about "
                         "well-known English-language films."),
    "Critics & awards": (critics_awards,
                         "Tab 1: r ≈ 0.74. Tab 2 is the key moment: show raw points first (everything blue), then "
                         "flip to percentile ranks and watch Horror swing to the critics' side, then slide to the "
                         "2020s. End on Oscar revenue at the same budget level."),
    "Money": (money_slide,
              "Start on budget vs. box office (search for a film the audience names). The 'What predicts it?' tab "
              "is the surprise: ratings don't move box office. Worldwide figures are 2000–2025 only."),
    "Now showing": (now_showing,
                    "Pick today's date. Note how many bars are gold (under a month old) or cream (not out yet)."),
    "Why movies trend": (why_trend,
                         "This is the answer slide. Timing tab first, then staying power. The quality tab shows "
                         "ρ ≈ 0 for rating."),
    "Takeaways": (takeaways,
                  "Recap in three cards. End on next steps: schedule the DAG daily to get months of trending data."),
    "Look up a movie": (lookup,
                        "Invite the audience to suggest titles."),
}
NAMES = list(SLIDES)

if "slide" not in st.session_state:
    st.session_state.slide = NAMES[0]


def go_to(step):
    i = NAMES.index(st.session_state.slide)
    st.session_state.slide = NAMES[max(0, min(len(NAMES) - 1, i + step))]


def reel_label(name):
    i = NAMES.index(name)
    return "🎬 Opening" if i == 0 else f"{i}. {name}"


with st.sidebar:
    st.title("🎟️ Program")
    st.radio("Reels", NAMES, key="slide", format_func=reel_label)
    st.divider()
    notes_on = st.toggle("Presenter notes", value=False)
    st.caption(f"Data: {len(movies):,} movies · snapshots {SNAP_DAYS[0]} to {SNAP_DAYS[-1]}")
    st.caption("Analysis: movie_trends_eda.ipynb")

st.markdown('<div class="marquee"><h1>What Makes a Movie Trend?</h1>'
            '<p>Now Showing &middot; TMDb + OMDb &middot; MLDS 400</p></div>', unsafe_allow_html=True)

idx = NAMES.index(st.session_state.slide)
st.progress((idx + 1) / len(NAMES), text=f"{reel_label(NAMES[idx])}  ·  {idx + 1} / {len(NAMES)}")

slide_function, slide_notes = SLIDES[st.session_state.slide]
slide_function()

if notes_on:
    st.info(f"🎤 **Presenter notes:** {slide_notes}")

st.write("")
left, _, right = st.columns([1, 4, 1])
left.button("◀ Prev", on_click=go_to, args=(-1,), disabled=idx == 0, width="stretch")
right.button("Next ▶", on_click=go_to, args=(1,), disabled=idx == len(NAMES) - 1, width="stretch")