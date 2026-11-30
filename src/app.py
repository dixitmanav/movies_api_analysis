"""
Movies Over the Years: an interactive class presentation of our EDA findings.

Run from the repo folder, after the pipeline has built and cleaned data/movies.db:
    pip install -r requirements.txt
    streamlit run src/app.py

Each "reel" is one slide: a headline finding, an interactive chart, and a takeaway.
Use the sidebar or the Prev / Next buttons to move through the talk. Turn on
"Presenter notes" in the sidebar to see talking points under each slide.

Adding a plot script and its slide
----------------------------------
1. Pull the latest main first (git pull origin main), and again just before opening your
   PR, so you build on the newest app.py.
2. Put the chart functions in src/plot_<topic>.py. Each function takes a DataFrame from
   load_clean_data.py and returns a Plotly figure, with no Streamlit code.
   plot_critics_audiences.py is the example to follow.
3. Add one import line under the "plot scripts" marker below.
4. Write a slide function under the "slides" marker, using header(), show() and
   takeaway(), with data from load_data(). critics_awards() is the example.
5. Add one entry to SLIDES (the "slide order" marker) where your slide should appear in
   the talk. Don't renumber anything: reel numbers update themselves.
6. Run streamlit run src/app.py and click through every slide.
7. Add your script to the "Repo layout" tree in README.md, above app.py.
"""

import sqlite3
import textwrap
from pathlib import Path

import pandas as pd
import plotly.express as px
import streamlit as st

import sys
sys.path.append(str(Path(__file__).resolve().parent))        # src/ holds the loader and chart modules
from load_clean_data import load_movies, load_movie_genres, load_snapshots   # noqa: E402

# ---- plot scripts: one import line per script
import plot_overview as pov                                  # noqa: E402  (The data, How films changed, Look up)
import plot_genres_content as pgc                            # noqa: E402  (Genres & content)
import plot_critics_audiences as pca                         # noqa: E402  (Critics & awards)
import plot_box_office as pbo                                # noqa: E402  (Box office)
import plot_trending as ptr                                  # noqa: E402  (What's trending right now)

st.set_page_config(page_title="Movies Over the Years", page_icon="🎬", layout="wide")

DB_PATH = Path(__file__).resolve().parent.parent / "data" / "movies.db"   # repo/data/movies.db

# ---------------------------------------------------------------- movie theater theme
GOLD = "#E8B931"
RED = "#C1121F"
CREAM = "#F4EBD0"
DIM = "rgba(244,235,208,0.22)"
INK = "#140708"                                              # near-black, for text on gold

TEAM = ["Manav Dixit", "Ayush Tharval", "Reeja Kurian", "Mehwish Ahmed", "Shivani Kedila"]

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

/* opening slide: the title on its own, centered */
.hero {{ text-align: center; padding: 11vh 10px 9vh; }}
.hero-kicker {{ font-family: 'Bebas Neue', sans-serif; letter-spacing: 6px; color: {RED}; font-size: 1.3rem;
               filter: brightness(1.6); }}
.hero-title {{
    font-family: 'Limelight', serif; font-size: 4.6rem; line-height: 1.1; color: {GOLD}; margin: 10px 0 18px;
    text-shadow: 0 0 10px rgba(232,185,49,0.8), 0 0 28px rgba(193,18,31,0.6);
}}
.hero-sub {{ color: {CREAM}; font-size: 1.3rem; opacity: 0.9; }}
.hero-team {{ font-family: 'Bebas Neue', sans-serif; letter-spacing: 3px; color: {GOLD}; font-size: 1.25rem;
             margin-top: 34px; }}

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

/* cards for The data and the closing slide */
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


def wrap_subtitle(fig, width=110):
    """Splits a long subtitle (the <sup> part of the title) over several lines so it isn't cut off.
    Returns the number of subtitle lines."""
    title = fig.layout.title.text or ""
    if "<sup>" not in title:
        return 0
    head, _, rest = title.partition("<sup>")
    sub, _, tail = rest.partition("</sup>")
    lines = [line for part in sub.split("<br>") for line in (textwrap.wrap(part, width) or [""])]
    fig.layout.title.text = f"{head}<sup>{'<br>'.join(lines)}</sup>{tail}"
    return len(lines)


def style(fig, height=None):
    """Dark, transparent chart background with marquee-gold titles."""
    top, bottom = fig.layout.margin.t or 0, fig.layout.margin.b or 0   # room a chart made for buttons / slider
    sub_lines = wrap_subtitle(fig)
    fig.update_layout(
        paper_bgcolor="rgba(0,0,0,0)", plot_bgcolor="rgba(20,7,8,0.6)",
        font=dict(family="Inter, sans-serif", color=CREAM),
        title_font=dict(family="Bebas Neue, sans-serif", size=24, color=GOLD),
        legend=dict(font=dict(color=CREAM)), margin=dict(t=60, l=10, r=10, b=10),
    )
    if height:
        fig.update_layout(height=height)
    if "<br>" in (fig.layout.title.text or ""):               # title + subtitle needs more room above the chart
        top = max(top, 100 + 20 * max(sub_lines - 1, 0))
    fig.update_layout(margin=dict(t=max(60, top), b=max(10, bottom)))
    for s in fig.layout.sliders:                              # slider labels readable on the dark background
        s.font.color = CREAM
        s.currentvalue.font.color = CREAM
    grid = dict(gridcolor="rgba(244,235,208,0.12)", zerolinecolor="rgba(244,235,208,0.25)",
                title_font=dict(color=CREAM), tickfont=dict(color=CREAM))
    fig.update_xaxes(**grid)
    fig.update_yaxes(**grid)
    return fig


# Fixed colors in plot scripts drawn for a white background -> theme colors (keys lower case)
DARK_SWAP = {
    "#636efa": GOLD, "black": CREAM, "#b0b7c3": DIM, "#ef553b": RED,   # plot_box_office, plot_overview, plot_trending
    "#555": CREAM,                                                       # plot_trending: "all films" diamonds
    "rgba(99,110,250,0.18)": "rgba(232,185,49,0.18)",                    # plot_overview: middle-50% band
    "#1f77b4": GOLD,                                                     # plot_genres_content MAIN_COLOR
}


def dark_colors(fig):
    """Recolors a white-background chart for the dark theme: swaps DARK_SWAP colors on traces
    and labels, puts dark text on gold bars, makes white label boxes dark, and uses dark hover boxes."""
    def swap(c):
        if isinstance(c, str):
            return DARK_SWAP.get(c.lower().replace(" ", ""), c)
        if isinstance(c, (list, tuple)):
            return [swap(x) for x in c]
        return c

    fig.update_layout(template="plotly_dark")
    for t in fig.data:
        if "marker" in t:
            t.marker.color = swap(t.marker.color)
            if t.marker.color is None and t.type in ("scatter", "bar"):
                t.marker.color = GOLD                             # no color set: the template's default blue
        if "line" in t:
            t.line.color = swap(t.line.color)
        if "fillcolor" in t:
            t.fillcolor = swap(t.fillcolor)
        if "textfont" in t and isinstance(t.textfont.color, str) and t.textfont.color.lower() == "white":
            t.textfont.color = INK                                # white labels inside bars -> dark on gold
    for a in fig.layout.annotations:
        a.font.color = swap(a.font.color)
        if a.bgcolor == "white":
            a.bgcolor = INK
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


# ---------------------------------------------------------------- data
@st.cache_data
def run_query(sql):
    with sqlite3.connect(DB_PATH) as conn:
        return pd.read_sql_query(sql, conn)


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
    """history: the 1980-2025 history sample (one row per film); genres: the same films, one row per genre;
    all_movies: every film in the database (trending films are mostly new releases outside the sample);
    snapshots: the daily trending / now-playing lists."""
    return (load_movies(), load_movie_genres(),
            load_movies(history_only=False, include_shorts=True), load_snapshots())


history, genres, all_movies, snapshots = load_data()
ALL_GENRES = sorted(genres["genre_name"].unique())
TRENDING = ptr.trending_summary(snapshots, all_movies)       # latest list: date, films, unreleased...
TODAY = f"{TRENDING['date']:%B %d, %Y}"
FIRST, LAST = int(history["year"].min()), int(history["year"].max())   # the history sample's years
SPAN = f"{FIRST}–{LAST}"


@st.cache_data
def load_facts():
    """Every number quoted in the takeaways, recomputed from the database on each run."""
    h, g, _, _ = load_data()
    return (pbo.box_office_facts(h), pgc.genres_content_facts(h, g), pca.critics_facts(h, g),
            {m: pov.decade_medians(h, m) for m in pov.MEASURES})


BO, GC, CR, DECADES = load_facts()


def pct(x):
    return f"{x:.0%}"


def month_name(abbr):
    return pd.to_datetime(abbr, format="%b").strftime("%B")


def first_last(decades):
    """(first decade, value, last decade, value) from {decade: value}."""
    k0, k1 = min(decades), max(decades)
    return k0, decades[k0], k1, decades[k1]


def change_headline():
    """'Longer, and rated about the same', from the runtime and IMDb medians by decade."""
    _, r0, _, r1 = first_last(DECADES["Runtime (minutes)"])
    length = "Longer" if r1 - r0 >= 3 else "Shorter" if r1 - r0 <= -3 else "About as long"
    imdb = DECADES["IMDb rating"]
    _, i0, _, i1 = first_last(imdb)
    if max(imdb.values()) - min(imdb.values()) <= 0.3:
        rated = "rated about the same"
    else:
        rated = "rated higher" if i1 > i0 else "rated lower"
    return f"{length}, and {rated}"


# ================================================================ slides
# ---- slides: one function per slide (see critics_awards() for one built on a plot script)
def opening():
    st.markdown('<div class="hero">'
                '<div class="hero-kicker">MLDS 400 &middot; Final project</div>'
                '<div class="hero-title">Movies Over the Years</div>'
                f'<div class="hero-sub">The most popular films of {SPAN}, plus today\'s trending list, '
                'from two movie APIs</div>'
                f'<div class="hero-team">{" &middot; ".join(TEAM)}</div>'
                '</div>', unsafe_allow_html=True)


def the_data():
    header("The data", "Two APIs, two datasets, one database",
           "An even history sample for long-term trends, and TMDb's daily lists for what's hot right now. "
           "They barely overlap.")
    c = st.columns(5)
    c[0].metric("History sample", f"{len(history):,}", help=f"125 most-voted TMDb movies per year, {SPAN}")
    c[1].metric("Movies on the daily lists", f"{int(all_movies['on_daily_lists'].sum()):,}")
    c[2].metric("In both", int((all_movies["on_daily_lists"] & all_movies["in_history"]).sum()))
    c[3].metric(f"Trending today ({TRENDING['date']:%b %d})", TRENDING["films"])
    c[4].metric("Have Metascore", f"{history['metascore'].notna().mean():.0%}",
                help="Share of the history sample with a critic score")

    st.write("")
    a, b = st.columns(2)
    a.markdown(card("TMDb", f"<p>The <b>125 most-voted films of each year</b> ({SPAN}), with budget, worldwide box "
                    "office, genres, runtime and language, plus the <b>daily trending and now-playing lists</b>.</p>"),
               unsafe_allow_html=True)
    b.markdown(card("OMDb", f"<p><b>IMDb rating</b> and number of votes (our popularity measure), <b>Metascore</b> "
                    f"(critics), <b>US box office</b> back to {FIRST}, MPAA rating and awards, for the same films.</p>"),
               unsafe_allow_html=True)
    st.write("")
    st.caption("Joined on the IMDb ID. Built by an Airflow pipeline: check keys → build database → clean snapshots → "
               "clean movies → quality checks → log run, into SQLite.")

    pop = st.radio("Show completeness for", ["History sample", "Trending today"], horizontal=True)
    if pop == "History sample":
        films, label = history, f"History sample, {SPAN}"
    else:
        today_ids = ptr.latest_trending(snapshots, all_movies)["tmdb_id"]
        films, label = all_movies[all_movies["tmdb_id"].isin(today_ids)], f"Trending films, {TODAY}"
    show(pov.plot_field_completeness(films, label), dark=True, key="data_completeness")
    before, after = pov.us_only_share(history)
    takeaway(f"Every critic comparison uses <b>Metascore</b> ({history['metascore'].notna().mean():.0%} of the history "
             "sample). Trending films are mostly brand-new, too new for ratings or box office, so the trending slide "
             f"uses TMDb's own fields. And TMDb's <b>'worldwide' box office is just the US total for {pct(before)} of "
             f"films before 2000</b> (vs. {pct(after)} from 2000 on), so our worldwide box office charts start in 2000.")


def how_films_changed():
    header(f"Popular movies, {SPAN}", change_headline(),
           "Median per release year, history sample. Pick a measure and a genre. "
           "Budgets and box office over time are on the Box office slide.")
    a, b, c = st.columns([2, 2, 1])
    pick = a.selectbox("Measure", list(pov.MEASURES))
    genre = b.selectbox("Genre", ["All genres"] + ALL_GENRES)
    band = c.toggle("Show middle 50%", value=False, help="Shade the range of the middle half of films")

    films = history if genre == "All genres" else pbo.filter_movies(history, genres=[genre])
    show(pov.plot_over_time(films, pick, band=band), dark=True, key="changed_chart")
    decades = pov.decade_medians(films, pick)
    cols = st.columns(len(decades) or 1)
    for (d, v), cc in zip(decades.items(), cols):
        cc.metric(f"{d}s", f"{v:.0f}%" if pick.startswith("%") else f"{v:,.1f}")
    if decades:
        takeaway(change_note(pick, decades, "Across all genres" if genre == "All genres" else f"For {genre} films"))


def change_note(measure, decades, who):
    """The takeaway for one measure on the How films changed slide, from its values by decade."""
    k0, v0, k1, v1 = first_last(decades)
    lo, hi = min(decades.values()), max(decades.values())
    if measure == "Runtime (minutes)":
        return (f"{who}, median runtime went from <b>{v0:.0f} minutes</b> in the {k0}s to <b>{v1:.0f}</b> in the "
                f"{k1}s ({v1 - v0:+.0f} minutes).")
    if measure == "IMDb rating":
        if hi - lo <= 0.3:
            return (f"{who}, audiences rate new popular movies <b>no better or worse</b> than old ones: the median "
                    f"stays between {lo:.1f} and {hi:.1f} in every decade.")
        return f"{who}, the median IMDb rating went from <b>{v0:.1f}</b> in the {k0}s to <b>{v1:.1f}</b> in the {k1}s."
    if measure == "Metascore":
        if hi - lo <= 5:
            return (f"{who}, critics' scores are <b>flat too</b>: a median between {lo:.0f} and {hi:.0f} in every "
                    "decade.")
        return f"{who}, the median Metascore went from <b>{v0:.0f}</b> in the {k0}s to <b>{v1:.0f}</b> in the {k1}s."
    low_decade = min(decades, key=decades.get)
    return (f"{who}, non-English films were <b>{v0:.0f}%</b> of the {k0}s sample, {lo:.0f}% at their lowest "
            f"({low_decade}s) and <b>{v1:.0f}%</b> in the {k1}s.")


def genres_content():
    header("Genres & content", f"{GC['riser'][0]} rose, {GC['faller'][0]} fell, and {GC['mpaa_gainer'][0]} grew",
           f"What the films are: genres, MPAA ratings, languages and runtime. {SPAN}, 125 most-voted films per year.")
    t1, t2, t3, t4 = st.tabs(["Genres", "MPAA ratings", "Languages", "Runtime"])

    with t1:
        show(pgc.plot_genre_counts(genres), dark=True, key="genres_chart_counts")
        top5 = genres["genre_name"].value_counts().head(5).index.tolist()
        pick = st.multiselect("Genres to compare over time", ALL_GENRES, default=top5, key="genres_pick")
        if pick:
            show(pgc.plot_top_genre_shares(genres, genre_list=pick), dark=True, key="genres_chart_shares")
        g0, g1 = GC["biggest"]
        riser, _, ra, rb = GC["riser"]
        faller, _, fa, fb = GC["faller"]
        takeaway(f"{g0} and {g1} are the biggest genres, but <b>{riser} grew from {pct(ra)} to {pct(rb)}</b> of films "
                 f"while <b>{faller} went from {pct(fa)} to {pct(fb)}</b> ({GC['first']}s to {GC['last']}s). "
                 f"Shares, not counts: the {GC['last']}s only cover {LAST - GC['last'] + 1} years.")
    with t2:
        show(pgc.plot_mpaa_shares(history), dark=True, key="genres_chart_mpaa")
        gainer, ga, gb = GC["mpaa_gainer"]
        loser, la, lb = GC["mpaa_loser"]
        takeaway(f"<b>{gainer} went from {pct(ga)} to {pct(gb)}</b> of films ({GC['first']}s to {GC['last']}s"
                 + ("; it only began in mid-1984" if gainer == "PG-13" else "") + ")"
                 + f" while {loser} went from {pct(la)} to {pct(lb)}. {GC['mpaa_biggest']} is the biggest group "
                 f"overall, and TV ratings reached {pct(GC['tv_last'])} in the {GC['last']}s.")
    with t3:
        n = st.slider("Languages to show", 5, 15, 10, key="genres_languages")
        show(pgc.plot_language_counts(history, top_n=n), dark=True, key="genres_chart_languages")
        takeaway(f"A caveat more than a finding: <b>{pct(GC['english'])} of the films are in English</b>, because "
                 "these are the most-voted films on TMDb. Our findings describe well-known, mostly English-language films, not "
                 "world cinema.")
    with t4:
        show(pgc.plot_runtime_by_genre(genres), dark=True, key="genres_chart_runtime")
        (l1, l2, l3), (m1, m2, m3) = GC["runtime_longest"], GC["runtime_longest_min"]
        short, short_min = GC["runtime_shortest"]
        takeaway(f"<b>{l1}</b> ({m1:.0f} min), <b>{l2}</b> ({m2:.0f}) and {l3} ({m3:.0f}) run longest; "
                 f"<b>{short}</b> ({short_min:.0f}) is shortest. For runtime over the years, see the How films changed slide.")


def critics_awards():
    header("Critics & awards", "Critics and audiences mostly agree, until you fix the scales",
           f"Metascore (critics, 0–100) vs. IMDb rating (audiences, 1–10), as of the latest pipeline run ({TODAY}).")
    t1, t2, t3, t4 = st.tabs(["Do they agree?", "Who disagrees?", "Biggest gaps", "Oscars by genre"])

    with t1:
        a, b = st.columns([1, 2])
        color = a.selectbox("Color dots by", ["Nothing", "Decade", "MPAA rating"])
        years = b.slider("Release years", FIRST, LAST, (FIRST, LAST))
        sub = history[history["year"].between(*years)]
        show(pca.plot_critics_vs_audiences(sub, color_by={"Nothing": None, "Decade": "decade",
                                                          "MPAA rating": "rating_group"}[color]))
        agree = "mostly agree" if CR["r"] >= 0.5 else "only loosely agree"
        takeaway(f"Critics and audiences <b>{agree}</b> (r = {CR['r']:.2f}). In raw points critics are tougher: only "
                 f"{pct(CR['above_line'])} of films sit above the dashed line.")
    with t2:
        method = st.radio("Measure the gap with", ["Percentile ranks (fair)", "Raw points (Metascore − IMDb × 10)"],
                          horizontal=True)
        m = "percentile" if method.startswith("Percentile") else "points"
        show(pca.plot_score_gap_by_genre(genres, method=m))        # slider under the chart steps through decades
        if m == "points":
            takeaway(f"In raw points <b>{pct(CR['audience_side_points'])} of genres look audience-favored</b>. That's a "
                     f"scale artifact: IMDb × 10 runs about {CR['offset']:.0f} points above Metascore and bunches up. "
                     "Switch to percentile ranks.")
        else:
            c0, c1, c2 = CR["critic_genres"]
            a0, a1, a2 = CR["audience_genres"]
            last_gap = CR["decade_gap"][CR["last_decade"]]
            if CR["earlier_max"] is not None and abs(last_gap) > 2 * CR["earlier_max"]:
                trend = (f"The overall gap stayed within ±{CR['earlier_max']:.0f} points until the "
                         f"<b>{CR['last_decade']}s</b>, when critics rated films {abs(last_gap):.0f} points "
                         f"{'above' if last_gap > 0 else 'below'} audiences.")
            else:
                trend = "The overall gap stays small in every decade."
            takeaway(f"On a fair scale, critics rank <b>{c0}</b> (and {c1}, {c2}) higher than audiences do; audiences "
                     f"favor <b>{a0}, {a1} and {a2}</b>. {trend} Use the decade slider.")
    with t3:
        a, b = st.columns(2)
        n = a.slider("Films each way", 5, 20, 10)
        method = b.radio("Rank by", ["Raw points", "Percentile ranks"], horizontal=True, key="gap_rank")
        show(pca.plot_biggest_score_gaps(history, n=n, method="points" if method == "Raw points" else "percentile"))
        crit, aud = CR["critic_films"], CR["audience_films"]

        def names(films):
            titles = [f"<i>{f}</i>" for f, _, _ in films]
            return ", ".join(titles[:-1]) + " and " + titles[-1] if len(titles) > 1 else "".join(titles)
        takeaway("In raw points, critics liked " + names(crit)
                 + f" far more than audiences did (<i>{crit[0][0]}</i>: IMDb {crit[0][1]:.1f}, Metascore {crit[0][2]:.0f}); "
                 "audiences liked " + names(aud)
                 + f" far more than critics did (<i>{aud[0][0]}</i>: IMDb {aud[0][1]:.1f}, Metascore {aud[0][2]:.0f}).")
    with t4:
        view = st.radio("Show", ["Oscar nods by genre and decade", "Genre mix of nominees"], horizontal=True)
        if view.startswith("Oscar nods"):
            measure = st.radio("Count", ["% of the genre's films", "Number of films"], horizontal=True,
                               key="oscar_measure")
            show(pca.plot_oscars_by_genre(genres, measure="share" if measure.startswith("%") else "count"))
        else:
            show(pca.plot_oscar_genre_mix(genres))                  # slider steps through decades
        (t1g, t1s), (t2g, t2s) = CR["oscar_top"]
        rg, ra, rb = CR["oscar_riser"]
        fg, fa, fb = CR["oscar_faller"]
        d0, d1 = CR["oscar_decades"]
        takeaway(f"<b>{t1g}</b> ({pct(t1s)} of its films) and <b>{t2g}</b> ({pct(t2s)}) are the most Oscar-heavy "
                 f"genres; <b>{rg}</b> rose from {pct(ra)} to {pct(rb)} ({d0}s to {d1}s)"
                 + (" once Best Animated Feature began (2001)" if rg == "Animation" else "")
                 + f"; <b>{fg}</b> fell from {pct(fa)} to {pct(fb)}. By volume, nominees are mostly "
                 f"<b>{CR['oscar_most_common']}</b> films. Counts films with any win or nomination.")


def box_office():
    header("Box office", "Budget and buzz sell tickets. Reviews don't.",
           f"Worldwide box office: films released 2000–{LAST} with verified figures. US box office: {SPAN}. "
           "Nominal USD, medians. Chart subtitles follow the year range; takeaways describe all films.")
    years = st.slider("Release years", FIRST, LAST, (FIRST, LAST), key="bo_years")
    films = pbo.filter_movies(history, years=years)
    t1, t2, t3, t4, t5, t6 = st.tabs(["Budget vs. box office", "What predicts it?", "Blockbusters",
                                      "Return on investment", "Over time", "Where & when"])

    with t1:
        options = pbo.film_options(pbo.budget_chart_films(films))          # only films on this chart
        film = st.selectbox(f"Highlight a film (2000–{LAST} films with a budget)", list(options), index=None,
                            placeholder="Start typing a title…", key="bo_film")
        show(pbo.plot_budget_vs_box_office(films, highlight=options.get(film)), dark=True, key="bo_chart_budget")
        takeaway(f"Across all films, <b>{pct(BO['broke_even'])}</b> earn back their budget, but only "
                 f"<b>{pct(BO['hit_2_5x'])}</b> reach 2.5×, a common rule of thumb for real profit ({BO['ww_span']}).")
    with t2:
        market = st.radio("Box office", ["Worldwide", "US"], horizontal=True, key="bo_market").lower()
        show(pbo.plot_box_office_predictors(films, market=market), dark=True, key="bo_chart_predictors")
        factor = st.radio("Look closer at", ["Critic score", "Audience score", "Popularity"], horizontal=True,
                          key="bo_factor")
        col = {"Critic score": "metascore", "Audience score": "imdb_rating", "Popularity": "imdb_votes"}[factor]
        factor_options = pbo.film_options(pbo.factor_chart_films(films, col, market))   # only films on this chart
        factor_film = st.selectbox("Highlight a film", list(factor_options), index=None,
                                   placeholder="Start typing a title…", key="bo_film_factor",
                                   help=f"Lists only the films on this chart: worldwide box office covers 2000–{LAST}, "
                                        f"US box office {SPAN}")
        show(pbo.plot_vs_box_office(films, col, market=market, highlight=factor_options.get(factor_film)), dark=True,
             key="bo_chart_factor")
        c = BO["corr"]
        cb, cp = c["Budget"], c["Popularity (IMDb votes)"]
        ca, cc = c["Audience score (IMDb rating)"], c["Critic score (Metascore)"]
        takeaway(f"Across all films, <b>budget</b> ({cb:.2f}) and <b>popularity</b> ({cp:.2f}) go with box office; "
                 f"audience ({ca:.2f}) and critic ({cc:.2f}) scores barely do."
                 + (" Reviews don't sell tickets for the typical film." if max(abs(ca), abs(cc)) < 0.2 else ""))
    with t3:
        a, b, c = st.columns([1, 1, 2])
        market3 = a.radio("Box office", ["Worldwide", "US"], horizontal=True, key="bo_market3").lower()
        rating = b.radio("Rating", ["Metascore", "IMDb rating"], horizontal=True, key="bo_rating")
        cutoff = c.slider("Blockbuster cutoff (worldwide, $M)", 250, 1000, 500, step=50, key="bo_cutoff",
                          help="US box office: films from 2000 on use this worldwide cutoff; films before 2000 use "
                               f"a US cutoff that scales with it ({pbo.money(pbo.PRE_2000_US_BLOCKBUSTER)} US when the worldwide "
                               f"cutoff is {pbo.money(pbo.WORLDWIDE_BLOCKBUSTER)})")
        show(pbo.plot_blockbuster_ratings(films, "metascore" if rating == "Metascore" else "imdb_rating",
                                          market=market3, threshold=cutoff * 1e6), dark=True,
             key="bo_chart_blockbusters")
        bb = pbo.blockbuster_facts(history, market3, cutoff * 1e6)
        text = (f"Across all films, only <b>{pct(bb['panned_hits'])}</b> of {pbo.money(cutoff * 1e6)}+ blockbusters "
                f"got unfavorable reviews, vs. {pct(bb['panned_other'])} of other films. <b>{pct(bb['top_hits'])}</b> "
                f"are rated 8+ on IMDb, vs. {pct(bb['top_other'])}.")
        if market3 == "worldwide":
            us_bb = pbo.blockbuster_facts(history, "us", cutoff * 1e6)
            if us_bb["panned_hits"] < us_bb["panned_other"] and us_bb["top_hits"] > us_bb["top_other"]:
                text += f" The same patterns hold with US box office back to {FIRST}."
        takeaway(text)
    with t4:
        view = st.radio("Group by", ["Genre", "Decade", "MPAA rating"], horizontal=True, key="bo_roi")
        show(pbo.plot_roi_by(films, {"Genre": "genre", "Decade": "decade", "MPAA rating": "rating_group"}[view]),
             dark=True, key="bo_chart_roi")
        (tg, tv), (bg, bv), (rg, rv) = BO["roi_top"], BO["roi_bottom"], BO["rating_top"]
        takeaway(f"Across all films, <b>{tg}</b> returns the most ({tv:.1f}× its budget) and {bg} the least "
                 f"({bv:.1f}×). <b>{rg}-rated</b> films return {rv:.1f}×, the most of any MPAA rating.")
    with t5:
        a, b = st.columns([2, 1])
        market5 = a.radio("Box office", ["US", "Worldwide"], horizontal=True, key="bo_market5").lower()
        budget = b.checkbox("Show budget", value=True, key="bo_budget")
        show(pbo.plot_box_office_over_time(films, market=market5, show_budget=budget), dark=True,
             key="bo_chart_over_time")
        (y0, b0), b2000, later = BO["budget_first"], BO["budget_2000"], BO["budget_after_2000"]
        parts = []
        if b2000 and later:
            parts.append(f"Median budgets rose about <b>{b2000 / b0:.0f}×</b> from {y0} to 2000, then leveled off "
                         f"around {pbo.money(later)} a film.")
        if BO["us_2019"] and BO["us_2020"]:
            parts.append(f"<b>COVID-19</b> (shaded) cut the median US box office from {pbo.money(BO['us_2019'])} "
                         f"(2019) to {pbo.money(BO['us_2020'])} (2020).")
        takeaway(" ".join(parts) + " Nominal dollars, not adjusted for inflation.")
    with t6:
        share_by = st.radio("US share of box office by", ["Release year", "Genre"], horizontal=True,
                            key="bo_share")
        show(pbo.plot_us_share(films, "year" if share_by == "Release year" else "genre"), dark=True,
             key="bo_chart_us_share")
        months_by = st.radio("Release months by", ["Median US box office", "Number of films"], horizontal=True,
                             key="bo_months")
        show(pbo.plot_release_months(films, "box_office" if months_by.startswith("Median") else "films"), dark=True,
             key="bo_chart_months")
        (sy, sv), (ly, lv) = BO["share_first"], BO["share_low"]
        (best, bv), (worst, wv) = BO["month_best"], BO["month_worst"]
        takeaway(f"Across all films, the US share of the typical film's box office went from <b>{pct(sv)}</b> ({sy}) to "
                 f"as low as {pct(lv)} ({ly}). <b>{month_name(best)}</b> releases earn the most in the US "
                 f"({pbo.money(bv)} median), {month_name(worst)} the least ({pbo.money(wv)}).")


def trending_now():
    header("What's trending right now", f"TMDb's trending list, {TODAY}",
           f"The latest list the pipeline saved, compared with the popular films of {SPAN}. "
           "Rerun the pipeline and this slide updates.")
    c = st.columns(3)
    c[0].metric("Trending films", TRENDING["films"])
    c[1].metric(f"Not released yet ({TRENDING['unreleased']} films)", f"{TRENDING['unreleased_share']:.0%}")
    c[2].metric(f"Unreleased in the top {TRENDING['top']}", f"{TRENDING['unreleased_in_top']} of {TRENDING['top']}")

    show(ptr.plot_trending_genres(snapshots, all_movies), dark=True, key="trend_chart_genres")

    st.subheader(f"Top {TRENDING['top']} today")
    st.dataframe(ptr.trending_top(snapshots, all_movies, top=TRENDING["top"]), hide_index=True, width="stretch")
    st.subheader("Is my movie trending?")
    query = st.text_input("Search any film in the database", placeholder="e.g. Dune", key="trend_search")
    results = ptr.search_trending(snapshots, all_movies, query)
    if query and results.empty:
        st.info(f"No film in the database matches “{query}”.")
    elif query:
        st.dataframe(results, hide_index=True, width="stretch")
    above = ", ".join(ptr.genres_above_usual(snapshots, all_movies))
    takeaway(f"<b>{TRENDING['unreleased_share']:.0%}</b> of today's trending films aren't out yet, including "
             f"<b>{TRENDING['unreleased_in_top']} of the top {TRENDING['top']}</b>: trending reflects hype as well as "
             f"viewing. Genres trending furthest above their usual share: <b>{above}</b>.")


def takeaways():
    header("Roll credits", "What we learned",
           "What's trending is new and hyped; what earns is big-budget and popular; reviews matter less than you'd think.")
    above = ", ".join(ptr.genres_above_usual(snapshots, all_movies))
    a, b, c = st.columns(3)
    a.markdown(card("What's trending right now", f"<ul><li><b>{TRENDING['films']}</b> films on the {TODAY} list</li>"
                    f"<li><b>{TRENDING['unreleased_share']:.0%}</b> aren't out yet, including "
                    f"<b>{TRENDING['unreleased_in_top']} of the top {TRENDING['top']}</b></li>"
                    f"<li>Trending above their usual share: <b>{above}</b></li></ul>"), unsafe_allow_html=True)
    k0, r0, k1, r1 = first_last(DECADES["Runtime (minutes)"])
    bb = pbo.blockbuster_facts(history)
    b.markdown(card(f"Popular movies, {SPAN}",
                    f"<ul><li>Median runtime <b>{r1 - r0:+.0f} minutes</b> ({k0}s to {k1}s)</li>"
                    f"<li>{GC['riser'][0]} up, {GC['faller'][0]} down; <b>{GC['mpaa_gainer'][0]}</b> grew</li>"
                    f"<li>{change_headline().split(', and ')[1].capitalize()}; critics and audiences agree "
                    f"(r = {CR['r']:.2f})</li>"
                    + (f"<li>Median US box office fell from {pbo.money(BO['us_2019'])} (2019) to "
                       f"{pbo.money(BO['us_2020'])} (2020)</li>" if BO["us_2019"] and BO["us_2020"] else "")
                    + "</ul>"), unsafe_allow_html=True)
    c.markdown(card("Box office", f"<ul><li>{pct(BO['broke_even'])} earn back their budget, only "
                    f"<b>{pct(BO['hit_2_5x'])} reach 2.5×</b></li>"
                    f"<li>Budget ({BO['corr']['Budget']:.2f}) and popularity "
                    f"({BO['corr']['Popularity (IMDb votes)']:.2f}) go with box office; ratings barely do</li>"
                    f"<li>{pct(bb['panned_hits'])} of $500M+ blockbusters were badly reviewed, vs. "
                    f"{pct(bb['panned_other'])} of other films</li>"
                    f"<li><b>{BO['roi_top'][0]}</b> returns the most ({BO['roi_top'][1]:.1f}×)</li></ul>"),
               unsafe_allow_html=True)
    st.write("")
    x, y = st.columns(2)
    x.markdown(card("Data lessons", "<ul><li>Compare scores on the <b>same scale</b>, or the conclusion flips</li>"
                    "<li>'Worldwide' box office before 2000 is often just the US total</li></ul>"), unsafe_allow_html=True)
    y.markdown(card("Caveats &amp; next steps", "<ul><li>History = 125 <b>most-voted</b> films per year</li>"
                    "<li>Money is nominal (not inflation-adjusted)</li><li>Trending is <b>one day's list</b>: "
                    "rerun the pipeline, or schedule the DAG daily, to refresh it</li></ul>"), unsafe_allow_html=True)


def lookup():
    header("Audience requests", "Look up any movie",
           f"Type a title. Ratings are compared with the {SPAN} history sample.")
    films = all_movies.merge(ptr.latest_trending(snapshots, all_movies)[["tmdb_id", "rank"]], on="tmdb_id", how="left")
    films = films.sort_values(["rank", "imdb_votes"], ascending=[True, False], na_position="last")
    labels = {int(i): label for i, label in
              zip(films["tmdb_id"], films["title"] + " (" + films["year"].astype("string").fillna("?") + ")")}
    pick = st.selectbox("Movie", list(labels), format_func=labels.get, index=None, placeholder="Start typing a title…")
    if pick is None:
        st.info("Pick a movie above. Today's trending movies are listed first.")
    else:
        f = pov.movie_facts(all_movies, history, snapshots, pick)
        st.markdown(f"### {f['title']}")
        st.caption(f["details"])
        c = st.columns(6)
        c[0].metric("IMDb", f["imdb"], f["imdb_pct"], delta_color="off")
        c[1].metric("Metascore", f["metascore"], f["metascore_pct"], delta_color="off")
        c[2].metric("Budget", f["budget"])
        c[3].metric("US box office", f["us_box_office"])
        c[4].metric("Worldwide", f["worldwide_box_office"],
                    help="Worldwide box office: verified figures only (films released 2000 or later)")
        c[5].metric("ROI", f["roi"], help="Worldwide box office / budget, verified figures only")
        d = st.columns(2)
        d[0].metric(f"Trending today ({TRENDING['date']:%b %d})", f["trending"])
        d[1].metric("In theaters now", f["in_theaters"])
        if f["awards"]:
            st.markdown(f"🏆 {f['awards']}")

    with st.expander("Browse the clean tables"):
        table = st.selectbox("Table", ["movies_clean", "movie_genres_clean", "daily_snapshots_clean", "pipeline_runs"])
        if table in have:
            df = run_query(f"SELECT * FROM {table}")
            st.caption(f"{len(df):,} rows")
            st.dataframe(df, hide_index=True, width="stretch")
        else:
            st.caption(f"{table} doesn't exist yet (it's written by log_run.py).")


# ---- slide order: add one entry per slide
# "Sidebar name": (slide function, presenter notes). The order here is the order of the talk:
# sidebar numbers, "Reel N" headings and the Prev / Next buttons all follow it.
SLIDES = {
    "Opening": (opening,
                "Title slide for anyone running the app on their own. In the talk, Part 1 uses the deck and the app "
                "starts on The data, so this slide isn't shown."),
    "The data": (the_data,
                 "Point at the boxes: only a handful of movies are in both datasets. The two cards say which API gives "
                 "what. Then point at the takeaway: before 2000, TMDb's 'worldwide' box office is usually just the US "
                 "total, so worldwide box office charts start in 2000. If there's time, toggle to 'Trending today' to "
                 "show how empty their ratings are."),
    "How films changed": (how_films_changed,
                          "Start on runtime, then IMDb rating to show it's flat. Ask the room to pick a genre. "
                          "Budgets and box office come on the Box office slide."),
    "Genres & content": (genres_content,
                         "Genres tab: point at Action vs. Comedy, and let the room add a genre to the picker. MPAA tab: "
                         "PG-13 didn't exist before mid-1984. Languages: say it plainly, our findings are about "
                         "well-known English-language films."),
    "Critics & awards": (critics_awards,
                         f"Tab 1: r = {CR['r']:.2f}. Tab 2 is the key moment: show raw points first (everything blue), "
                         f"then flip to percentile ranks and watch {CR['critic_genres'][0]} swing to the critics' side, "
                         f"then slide to the {CR['last_decade']}s. End on Oscars by genre."),
    "Box office": (box_office,
                   "Start on budget vs. box office (highlight a film the audience names; only 2000+ films are listed). "
                   "The 'What predicts it?' tab is the surprise: ratings don't move box office. Worldwide figures are "
                   "2000+ only."),
    "What's trending": (trending_now,
                        "Read the three numbers first, then the genre chart (bars past the diamonds trend more than "
                        "usual). Ask the room for a film to search."),
    "Takeaways": (takeaways,
                  "Recap in three cards. End on next steps: schedule the DAG daily to keep the trending list fresh."),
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
    st.caption(f"Data: {len(all_movies):,} movies · trending list from {TODAY}")

if NAMES.index(st.session_state.slide) > 0:                 # the opening has its own big title
    st.markdown('<div class="marquee"><h1>Movies Over the Years</h1>'
                '<p>1980 to Today &middot; TMDb + OMDb &middot; MLDS 400</p></div>', unsafe_allow_html=True)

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
