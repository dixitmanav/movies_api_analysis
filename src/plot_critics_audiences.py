"""
plot_critics_audiences.py

Charts comparing critics (Metascore, 0-100) with audiences (IMDb rating, 1-10), how Oscar
recognition varies by genre, and whether Oscar films earn more. Every plot_* function takes
a DataFrame from load_clean_data.py and returns a Plotly figure, with no Streamlit code, so
the same figure works in the dashboard, in a notebook or saved as a file.

    S1  plot_critics_vs_audiences(movies)           scatter, IMDb vs Metascore
    S2  plot_score_gap_by_genre(genres)             median critic-audience gap per genre (decade slider)
        plot_biggest_score_gaps(movies)             films with the largest gaps either way (decade slider)
    S3  plot_oscars_by_genre(genres)                % / number of each genre's films with an Oscar nod, per decade
        plot_oscar_genre_mix(genres)                genre mix of Oscar-nominated films, pie (decade slider)
    S8  plot_revenue_by_oscar_status(movies)        revenue by Oscar record: no Oscar / nominated / won
        plot_revenue_by_budget_and_oscars(movies)   median revenue by Oscar record within each budget level

Run it to save every chart as an interactive HTML file (from the repo's root folder):
    python src/plot_critics_audiences.py                     # writes to plots/critics_audiences/
    python src/plot_critics_audiences.py --out some/folder

Data notes:
  - Ratings are as of Nov 2026 (they change over time).
  - The sample is the 125 most-voted films of each year, 1980-2025: well-known films, mostly in English.
  - Missing scores and revenue are not filled in; each chart uses the films that have the
    columns it needs and shows n.
  - Revenue is lifetime worldwide theatrical box office in nominal USD, one total with no
    dates, so the S8 charts show an association, not the effect of winning an Oscar.
"""

import argparse
from pathlib import Path

import numpy as np
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
from plotly.subplots import make_subplots

TEMPLATE = "plotly_white"
CRITIC_COLOR = "#C1121F"      # critics (Metascore)
AUDIENCE_COLOR = "#1F77B4"    # audiences (IMDb)
NEUTRAL_COLOR = "#7F7F7F"
SMALL_COLOR = "#C8C8C8"       # bars based on too few films
ALL_COLOR = "#333333"         # the "All genres" bar
MIN_FILMS = 20                # genre-decade bars with fewer scored films are greyed out
DROP_GENRES = ["TV Movie", "Documentary"]   # too few films to split by decade

OSCAR_GROUPS = ["No Oscar mention", "Nominated, no win", "Won an Oscar"]
OSCAR_COLORS = {"No Oscar mention": NEUTRAL_COLOR, "Nominated, no win": "#E8B931",
                "Won an Oscar": CRITIC_COLOR}
BUDGET_BANDS = [0, 20e6, 50e6, 100e6, np.inf]
BUDGET_LABELS = ["Under $20M", "$20–50M", "$50–100M", "$100M+"]

OUT_DIR = Path(__file__).resolve().parent.parent / "plots" / "critics_audiences"   # repo/plots/...


def _label(df):
    """Film names as 'title (year)', since titles repeat for remakes."""
    year = df["year"].astype("Int64").astype(str).replace("<NA>", "?")
    return df["title"] + " (" + year + ")"


def _decade_steps(df):
    """Slider stops: all decades first, then each decade in order."""
    decades = sorted(int(d) for d in df["decade"].dropna().unique())
    return [("All decades", None)] + [(f"{d}s", d) for d in decades]


def _slider(steps, prefix="Decade: "):
    return [dict(active=0, currentvalue=dict(prefix=prefix, font=dict(size=14)), pad=dict(t=50),
                 steps=steps)]


def add_score_gap(df):
    """Adds critic-vs-audience gap columns for films that have both scores.

    gap_points     = metascore - imdb_rating * 10  (raw points on a 0-100 scale)
    gap_percentile = critic percentile - audience percentile

    The two scores are spread very differently: IMDb ratings bunch up between 6 and 7.5,
    while Metascores range across the whole scale. So raw points mostly measure that
    offset (IMDb x 10 runs ~9 points above Metascore). Percentile ranks put both scores on
    the same footing: +30 means critics ranked the film 30 percentile points higher among
    all films than audiences did. Ranks are computed once over all films in the sample
    (not within each decade), so decades can be compared with each other.

    Percentiles are computed over unique films, so a genre table (one row per movie +
    genre) gives the same values as the movie table. Positive = critics liked it more.
    """
    df = df.dropna(subset=["imdb_rating", "metascore"]).copy()
    films = df.drop_duplicates("tmdb_id")[["tmdb_id", "imdb_rating", "metascore"]].copy()
    films["critic_pct"] = films["metascore"].rank(pct=True) * 100
    films["audience_pct"] = films["imdb_rating"].rank(pct=True) * 100
    films["gap_percentile"] = films["critic_pct"] - films["audience_pct"]
    df = df.merge(films[["tmdb_id", "critic_pct", "audience_pct", "gap_percentile"]], on="tmdb_id")
    df["gap_points"] = df["metascore"] - df["imdb_rating"] * 10
    return df


def oscar_group(df):
    """Each film's Oscar record: No Oscar mention, Nominated (no win) or Won an Oscar."""
    conditions = [df["oscar_wins"] >= 1, df["oscar_nominated"]]
    groups = ["Won an Oscar", "Nominated, no win"]           # first matching condition wins
    return pd.Series(np.select(conditions, groups, default="No Oscar mention"), index=df.index)


def _revenue_frame(movies):
    """Films with a real worldwide revenue figure, labeled with their Oscar group.

    Leaves out films whose 'worldwide' revenue is really the US total (common before 2000).
    """
    df = movies.dropna(subset=["revenue_usd"])
    df = df[~df["revenue_is_us_only"]].copy()
    df["oscars"] = oscar_group(df)
    df["film"] = _label(df)
    return df


# ---------------------------------------------------------------- S1
def plot_critics_vs_audiences(movies, color_by=None):
    """S1: IMDb rating (audiences) vs Metascore (critics), one dot per film.

    Shows the Pearson correlation and n in the title, and a dashed reference line where
    the two agree in raw points (IMDb x 10 = Metascore). color_by can be a column such as
    "decade" or "rating_group" to color the dots.
    """
    df = movies.dropna(subset=["imdb_rating", "metascore"]).copy()
    df["film"] = _label(df)
    r = df["imdb_rating"].corr(df["metascore"])
    if color_by == "decade":
        df["decade"] = df["decade"].astype(int).astype(str) + "s"

    fig = px.scatter(
        df, x="imdb_rating", y="metascore", color=color_by,
        color_discrete_sequence=None if color_by else [AUDIENCE_COLOR],
        category_orders={"decade": sorted(df["decade"].unique())} if color_by == "decade" else None,
        opacity=0.45, hover_name="film",
        hover_data={"imdb_rating": True, "metascore": True, "imdb_votes": ":,"},
        labels={"imdb_rating": "IMDb rating (audiences, 1–10)", "metascore": "Metascore (critics, 0–100)",
                "imdb_votes": "IMDb votes", "decade": "Decade", "rating_group": "MPAA"},
        title=f"Critics and audiences mostly agree (r = {r:.2f}, n = {len(df):,} films)",
        template=TEMPLATE, height=550,
    )
    fig.update_traces(marker=dict(size=5))
    fig.add_trace(go.Scatter(x=[0, 10], y=[0, 100], mode="lines", name="IMDb × 10 = Metascore",
                             line=dict(dash="dash", color=NEUTRAL_COLOR), hoverinfo="skip"))
    fig.update_xaxes(range=[1, 10])
    fig.update_yaxes(range=[0, 101])
    fig.add_annotation(x=1.3, y=96, xanchor="left", showarrow=False, font=dict(color=NEUTRAL_COLOR),
                       text="Above the line: critics scored it higher<br>Below: audiences did")
    return fig


# ---------------------------------------------------------------- S2
def plot_score_gap_by_genre(genres, method="percentile"):
    """S2: median critic-audience gap per genre, with a slider to step through decades.

    Takes the genre table from load_movie_genres(). A film counts in every genre it has.
    The "All genres" bar at the top is the median over all films in that decade, each film
    counted once. Genre order stays fixed (sorted by the all-decades gap) so bars can be
    compared as the slider moves. Bars based on fewer than MIN_FILMS scored films are grey;
    n is in the hover. TV Movie and Documentary are left out (too few films to split by decade).

    method="percentile" (default) compares percentile ranks; "points" uses
    Metascore - IMDb x 10, which makes nearly every group look audience-favored because of
    the scale difference (see add_score_gap).
    """
    col = f"gap_{method}"
    df = add_score_gap(genres)
    films = df.drop_duplicates("tmdb_id")                     # every film once, for "All genres"
    df = df[~df["genre_name"].isin(DROP_GENRES)]

    overall = df.groupby("genre_name")[col].median().sort_values()
    order = overall.index.tolist() + ["All genres"]           # bottom to top; All genres on top

    def step_values(decade):
        sub = df if decade is None else df[df["decade"] == decade]
        sub_films = films if decade is None else films[films["decade"] == decade]
        stats = sub.groupby("genre_name")[col].agg(["median", "size"]).reindex(order[:-1])
        med = stats["median"].tolist() + [sub_films[col].median()]
        n = stats["size"].fillna(0).astype(int).tolist() + [len(sub_films)]
        colors = []
        for g, v, k in zip(order, med, n):
            if g == "All genres":
                colors.append(ALL_COLOR)
            elif k < MIN_FILMS:
                colors.append(SMALL_COLOR)
            else:
                colors.append(CRITIC_COLOR if v > 0 else AUDIENCE_COLOR)
        return med, n, colors

    label = "percentile points" if method == "percentile" else "points (Metascore − IMDb × 10)"
    first_med, first_n, first_colors = step_values(None)
    fig = go.Figure(go.Bar(
        x=first_med, y=order, orientation="h", marker_color=first_colors, customdata=first_n,
        hovertemplate="%{y}<br>median gap %{x:.1f}<br>n = %{customdata:,} films<extra></extra>",
    ))
    allx, steps = [], []
    for name, decade in _decade_steps(df):
        med, n, colors = step_values(decade)
        allx += [v for v, k in zip(med, n) if pd.notna(v) and k >= MIN_FILMS]   # size axis to reliable bars
        steps.append(dict(method="update", label=name,
                          args=[{"x": [med], "customdata": [n], "marker.color": [colors]},
                                {"title.text": f"Critic-audience gap by genre: {name.lower()}"}]))
    lim = max(abs(v) for v in allx) * 1.15
    fig.update_layout(
        title="Critic-audience gap by genre: all decades", template=TEMPLATE, height=650,
        xaxis=dict(title=f"Median gap, {label}<br>← audiences like it more · critics like it more →",
                   range=[-lim, lim], zeroline=True, zerolinecolor="black", zerolinewidth=1),
        yaxis=dict(title="", categoryorder="array", categoryarray=order),
        sliders=_slider(steps), margin=dict(b=40),
    )
    fig.add_annotation(xref="paper", yref="paper", x=0, y=1.04, showarrow=False, xanchor="left",
                       font=dict(size=11, color=NEUTRAL_COLOR),
                       text="A few grey (small) bars run past the edge; hover for their values")
    fig.add_annotation(xref="paper", yref="paper", x=1, y=1.04, showarrow=False, xanchor="right",
                       font=dict(size=11, color=NEUTRAL_COLOR),
                       text=f"Red = critics · blue = audiences · grey = under {MIN_FILMS} films · "
                            "dark = all genres")
    return fig


def plot_biggest_score_gaps(movies, n=10, method="points"):
    """S2: the n films critics liked most over audiences, and the n audiences liked most
    over critics, with a slider for all decades or a single decade.

    Defaults to raw points (Metascore - IMDb x 10), which read naturally for single films
    ("IMDb 2.2 vs Metascore 50"); method="percentile" ranks by percentile gap instead.
    """
    col = f"gap_{method}"
    df = add_score_gap(movies)
    df["film"] = _label(df)
    unit = "points (Metascore − IMDb × 10)" if method == "points" else "percentile points (critics − audiences)"

    def info(d):
        return np.column_stack([d["imdb_rating"], d["metascore"]])

    def step_data(decade):
        sub = df if decade is None else df[df["decade"] == decade]
        top = pd.concat([sub.nlargest(n, col), sub.nsmallest(n, col)]).sort_values(col)
        return top[top[col] > 0], top[top[col] <= 0], top["film"].tolist()

    crit, aud, first_order = step_data(None)
    hover = "%{y}<br>gap %{x:.0f}<br>IMDb %{customdata[0]} · Metascore %{customdata[1]:.0f}<extra></extra>"
    fig = go.Figure([
        go.Bar(x=crit[col], y=crit["film"], orientation="h", name="Critics liked it more",
               marker_color=CRITIC_COLOR, customdata=info(crit), hovertemplate=hover),
        go.Bar(x=aud[col], y=aud["film"], orientation="h", name="Audiences liked it more",
               marker_color=AUDIENCE_COLOR, customdata=info(aud), hovertemplate=hover),
    ])
    allx, steps = [], []
    for name, decade in _decade_steps(df):
        crit, aud, order = step_data(decade)
        allx += crit[col].tolist() + aud[col].tolist()
        steps.append(dict(method="update", label=name, args=[
            {"x": [crit[col], aud[col]], "y": [crit["film"], aud["film"]],
             "customdata": [info(crit), info(aud)]},
            {"yaxis.categoryarray": order,
             "title.text": f"Biggest critic-audience disagreements: {name.lower()} (top {n} each way)"}]))
    lim = max(abs(v) for v in allx) * 1.08
    fig.update_layout(
        title=f"Biggest critic-audience disagreements: all decades (top {n} each way)",
        template=TEMPLATE, height=max(520, 30 * 2 * n + 160), barmode="overlay",
        xaxis=dict(title=f"Gap, {unit}", range=[-lim, lim], zeroline=True, zerolinecolor="black"),
        yaxis=dict(title="", categoryorder="array", categoryarray=first_order),
        legend=dict(orientation="h", y=1.06, x=0), sliders=_slider(steps),
    )
    return fig


# ---------------------------------------------------------------- S3
def plot_oscars_by_genre(genres, min_films=50):
    """S3: Oscar-nominated films per genre, one panel per decade, with buttons to switch
    between the share of the genre's films and the number of films.

    "Nominated" counts films that won or were nominated for any Oscar, not the number of
    nominations. The share is fair to the 2020s (only 2020-2025, so fewer films); counts
    are not. A film counts in every genre it has. Genres with fewer than min_films films
    overall are left out; hover shows the counts behind each bar.
    """
    df = genres.copy()
    sizes = df["genre_name"].value_counts()
    df = df[df["genre_name"].isin(sizes[sizes >= min_films].index)]
    decades = sorted(int(d) for d in df["decade"].dropna().unique())
    order = df.groupby("genre_name")["oscar_nominated"].mean().sort_values().index.tolist()

    cells = df.groupby(["decade", "genre_name"]).agg(
        films=("tmdb_id", "size"), nominated=("oscar_nominated", "sum")).reset_index()
    cells["share"] = cells["nominated"] / cells["films"] * 100

    fig = make_subplots(rows=1, cols=len(decades), shared_yaxes=True, horizontal_spacing=0.025,
                        subplot_titles=[f"{d}s" for d in decades])
    shares, counts = [], []
    for i, d in enumerate(decades, start=1):
        c = cells[cells["decade"] == d].set_index("genre_name").reindex(order)
        shares.append(c["share"].round(1).tolist())
        counts.append(c["nominated"].tolist())
        fig.add_trace(go.Bar(
            x=c["share"], y=order, orientation="h", marker_color=CRITIC_COLOR, showlegend=False,
            customdata=np.column_stack([c["nominated"], c["films"]]),
            hovertemplate=f"%{{y}}, {d}s<br>%{{customdata[0]:.0f}} of %{{customdata[1]:.0f}} films "
                          "Oscar-nominated<extra></extra>"), row=1, col=i)

    max_share, max_count = cells["share"].max() * 1.05, cells["nominated"].max() * 1.05
    fig.update_xaxes(range=[0, max_share], ticksuffix="%", nticks=3)
    axes = [f"xaxis{'' if i == 1 else i}" for i in range(1, len(decades) + 1)]
    share_layout = {**{f"{a}.range": [0, max_share] for a in axes}, **{f"{a}.ticksuffix": "%" for a in axes}}
    count_layout = {**{f"{a}.range": [0, max_count] for a in axes}, **{f"{a}.ticksuffix": "" for a in axes}}
    share_title = f"Share of each genre's films with an Oscar win or nomination (genres with {min_films}+ films)"
    count_title = "Number of Oscar-nominated films per genre (2020s = 2020-2025 only)"
    fig.update_layout(
        title=dict(text=share_title, y=0.98), template=TEMPLATE, height=640, margin=dict(t=150),
        updatemenus=[dict(type="buttons", direction="right", x=0, y=1.2, xanchor="left", showactive=True,
                          buttons=[
                              dict(label="% of the genre's films", method="update",
                                   args=[{"x": shares}, {**share_layout, "title.text": share_title}]),
                              dict(label="Number of films", method="update",
                                   args=[{"x": counts}, {**count_layout, "title.text": count_title}]),
                          ])],
    )
    return fig


def plot_oscar_genre_mix(genres, top_n=7):
    """S3: genre mix of Oscar-nominated films (pie), with a slider for all decades or one decade.

    Films have several genres, so the slices are shares of genre labels on nominated films,
    not shares of films: a Drama-Romance nominee adds to both slices. The top_n genres
    among nominees keep their own slice and color in every decade; the rest are "Other".
    """
    noms = genres[genres["oscar_nominated"]]
    top = noms["genre_name"].value_counts().head(top_n).index.tolist()
    labels = top + ["Other"]
    palette = px.colors.qualitative.Set2 + px.colors.qualitative.Pastel1
    colors = palette[:top_n] + [SMALL_COLOR]

    def step_values(decade):
        sub = noms if decade is None else noms[noms["decade"] == decade]
        g = sub["genre_name"].where(sub["genre_name"].isin(top), "Other")
        counts = g.value_counts().reindex(labels, fill_value=0)
        return counts.tolist(), sub["tmdb_id"].nunique()

    values, n_films = step_values(None)
    fig = go.Figure(go.Pie(labels=labels, values=values, sort=False, direction="clockwise",
                           marker=dict(colors=colors), textinfo="label+percent", hole=0.35,
                           hovertemplate="%{label}: %{value} genre labels (%{percent})<extra></extra>"))
    steps = []
    for name, decade in _decade_steps(noms):
        values, n = step_values(decade)
        steps.append(dict(method="update", label=name, args=[
            {"values": [values]},
            {"title.text": f"Genre mix of Oscar-nominated films: {name.lower()} ({n:,} films)"}]))
    fig.update_layout(
        title=f"Genre mix of Oscar-nominated films: all decades ({n_films:,} films)",
        template=TEMPLATE, height=560, sliders=_slider(steps),
        annotations=[dict(text="Shares of genre labels:<br>a film with 2 genres<br>counts in both",
                          showarrow=False, x=0.5, y=0.5, font=dict(size=11, color=NEUTRAL_COLOR))],
    )
    return fig


# ---------------------------------------------------------------- S8
def plot_revenue_by_oscar_status(movies):
    """S8: worldwide revenue by Oscar record (box plots on a log axis, medians in the labels).

    Groups: no Oscar mention, nominated without a win, won an Oscar. Leaves out films whose
    'worldwide' revenue is really the US total (common before 2000). Revenue is lifetime
    theatrical box office in nominal US dollars, a single total that mixes money earned
    before and after the nominations, so the chart shows an association, not the effect
    of winning.
    """
    df = _revenue_frame(movies)
    med = df.groupby("oscars")["revenue_usd"].median()
    n = df["oscars"].value_counts()

    fig = px.box(df, x="oscars", y="revenue_usd", color="oscars", log_y=True, points=False,
                 category_orders={"oscars": OSCAR_GROUPS}, color_discrete_map=OSCAR_COLORS,
                 labels={"oscars": "", "revenue_usd": "Worldwide revenue (USD, log scale)"},
                 title="Worldwide revenue by Oscar record (nominal USD)",
                 template=TEMPLATE, height=500)
    fig.update_layout(showlegend=False)
    fig.update_yaxes(tickprefix="$")
    fig.update_xaxes(ticktext=[f"<b>{g}</b><br>median ${med[g]/1e6:,.0f}M · n = {n[g]:,}" for g in OSCAR_GROUPS],
                     tickvals=OSCAR_GROUPS)
    return fig


def plot_revenue_by_budget_and_oscars(movies):
    """S8: median revenue by Oscar record within each budget level (dot plot, log axis).

    Comparing films with similar budgets shows the Oscar premium isn't just bigger
    budgets: winners earn more than films that cost about the same. Labels give each
    group's median as a multiple of the no-Oscar median in the same budget level; hover
    shows n.
    """
    df = _revenue_frame(movies).dropna(subset=["budget_usd"])
    df["budget_level"] = pd.cut(df["budget_usd"], BUDGET_BANDS, labels=BUDGET_LABELS, right=False)
    stats = (df.groupby(["budget_level", "oscars"], observed=True)["revenue_usd"]
               .agg(["median", "size"]).reset_index())
    base = stats[stats["oscars"] == OSCAR_GROUPS[0]].set_index("budget_level")["median"]
    stats["multiple"] = stats["median"] / stats["budget_level"].map(base).astype(float)

    fig = go.Figure()
    for level in BUDGET_LABELS:                                 # grey line spanning each row
        row = stats[stats["budget_level"] == level]
        fig.add_trace(go.Scatter(x=[row["median"].min(), row["median"].max()], y=[level, level], mode="lines",
                                 line=dict(color="#DDDDDD", width=6), showlegend=False, hoverinfo="skip"))
    positions = {"No Oscar mention": "bottom center", "Nominated, no win": "bottom center",
                 "Won an Oscar": "top center"}
    for g in OSCAR_GROUPS:
        s = stats[stats["oscars"] == g]
        text = ["" if g == OSCAR_GROUPS[0] else f"{m:.1f}×" for m in s["multiple"]]
        fig.add_trace(go.Scatter(
            x=s["median"], y=s["budget_level"], mode="markers+text", name=g,
            text=text, textposition=positions[g], textfont=dict(size=12, color=OSCAR_COLORS[g]),
            marker=dict(size=15, color=OSCAR_COLORS[g], line=dict(width=1, color="white")),
            customdata=np.column_stack([s["size"], s["multiple"]]),
            hovertemplate=f"<b>{g}</b>, %{{y}} budget<br>median revenue $%{{x:,.0f}}<br>"
                          "%{customdata[1]:.1f}× the no-Oscar median<br>n = %{customdata[0]:.0f} films<extra></extra>"))
    fig.update_layout(
        title="At every budget level, Oscar winners out-earn films that cost the same",
        template=TEMPLATE, height=480, legend=dict(orientation="h", y=1.1, x=0),
        xaxis=dict(title="Median worldwide revenue (USD, log scale)", type="log",
                   tickvals=[1e7, 3e7, 1e8, 3e8, 1e9], ticktext=["$10M", "$30M", "$100M", "$300M", "$1B"]),
        yaxis=dict(title="Budget", categoryorder="array", categoryarray=BUDGET_LABELS),
    )
    return fig


# ---------------------------------------------------------------- run as a script
def make_all_figures(movies, genres):
    """Every chart in this module, as {file name: figure}."""
    return {
        "s1_critics_vs_audiences": plot_critics_vs_audiences(movies),
        "s1_critics_vs_audiences_by_decade": plot_critics_vs_audiences(movies, color_by="decade"),
        "s2_score_gap_by_genre": plot_score_gap_by_genre(genres),
        "s2_score_gap_by_genre_points": plot_score_gap_by_genre(genres, method="points"),
        "s2_biggest_score_gaps": plot_biggest_score_gaps(movies),
        "s3_oscars_by_genre": plot_oscars_by_genre(genres),
        "s3_oscar_genre_mix": plot_oscar_genre_mix(genres),
        "s8_revenue_by_oscar_status": plot_revenue_by_oscar_status(movies),
        "s8_revenue_by_budget_and_oscars": plot_revenue_by_budget_and_oscars(movies),
    }


def main(out_dir=OUT_DIR):
    """Loads the clean data and saves every chart as an interactive HTML file in out_dir."""
    from load_clean_data import load_movies, load_movie_genres   # same folder (src/)

    movies = load_movies()
    genres = load_movie_genres()
    print(f"Loaded {len(movies):,} films ({len(genres):,} movie-genre rows)")

    out_dir = Path(out_dir)
    out_dir.mkdir(parents=True, exist_ok=True)
    for name, fig in make_all_figures(movies, genres).items():
        path = out_dir / f"{name}.html"
        fig.write_html(path, include_plotlyjs="cdn")             # sliders and buttons keep working
        print(f"  saved {path}")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Save the critics, audiences and Oscars charts as HTML.")
    parser.add_argument("--out", default=OUT_DIR, help=f"output folder (default: {OUT_DIR})")
    main(parser.parse_args().out)
