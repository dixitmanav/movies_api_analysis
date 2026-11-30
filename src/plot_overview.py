"""
Charts and lookups for the dashboard's overview slides: what's in the data, how films changed over
time, and a lookup for any single film.

Each function takes DataFrames from load_clean_data.py and returns a Plotly figure, a table or a
dict of values, with no Streamlit code; app.py displays them.

    plot_field_completeness(films)        share of films with each field filled in
    plot_us_only_box_office(movies)       share of films whose "worldwide" box office is just the US total
    plot_over_time(movies, measure)       runtime, ratings or non-English share per release year
    decade_medians(movies, measure)       the same measure per decade, for a row of numbers
    movie_facts(all_movies, history, snapshots, tmdb_id)   one film's numbers, for the lookup slide

Data notes:
  - The history sample is the 125 most-voted films of each year, 1980-2025 (load_movies() defaults).
  - Money comparisons over time live in plot_box_office.py, which uses the verified 2000+ worldwide
    box office rule; the over-time measures here are non-money ones.
"""

import pandas as pd
import plotly.graph_objects as go

FIELDS = {
    "Runtime": "runtime_min",
    "IMDb rating": "imdb_rating",
    "MPAA rating": "rated",
    "Metascore": "metascore",
    "Worldwide box office": "revenue_usd",
    "US box office": "box_office_usd",
    "Budget": "budget_usd",
}
MEASURES = {
    "Runtime (minutes)": dict(col="runtime_min", kind="median"),
    "IMDb rating": dict(col="imdb_rating", kind="median"),
    "Metascore": dict(col="metascore", kind="median"),
    "% not in English": dict(col="original_language", kind="non_english"),
}
COLOR = "#636EFA"
LOW_COLOR = "#EF553B"


def message_figure(text, height=300):
    """An empty chart with a message, for selections with nothing to show."""
    fig = go.Figure()
    fig.add_annotation(text=text, x=0.5, y=0.5, xref="paper", yref="paper", showarrow=False, font=dict(size=16))
    fig.update_xaxes(visible=False)
    fig.update_yaxes(visible=False)
    fig.update_layout(template="plotly_white", height=height)
    return fig


# ---------------------------------------------------------------------------
# What's in the data
# ---------------------------------------------------------------------------

def plot_field_completeness(films, label="history sample"):
    """Horizontal bars: share of `films` with each field filled in. Fields under half are highlighted."""
    if films.empty:
        return message_figure("No films to show.")
    stats = pd.Series({name: films[col].notna().mean() for name, col in FIELDS.items()}).sort_values()
    fig = go.Figure(go.Bar(
        x=stats.values, y=stats.index, orientation="h",
        marker_color=[LOW_COLOR if v < 0.5 else COLOR for v in stats.values],
        text=[f"{v:.0%}" for v in stats.values], textposition="outside", cliponaxis=False,
        hovertemplate="%{y}: %{x:.0%} of films<extra></extra>",
    ))
    fig.update_xaxes(title_text="Share of films with a value", tickformat=".0%", range=[0, 1.1])
    fig.update_layout(
        template="plotly_white", height=420, font=dict(size=13), showlegend=False,
        title=dict(text=f"How complete is each field?<br><sup>{label}, n = {len(films):,} films. "
                        "Fields under half are highlighted.</sup>"),
    )
    return fig


def us_only_share(movies):
    """Share of films with box office whose "worldwide" figure is just the US total: (before 2000, 2000 on)."""
    films = movies[movies["revenue_usd"].notna()]
    return (films.loc[films["year"] < 2000, "revenue_is_us_only"].mean(),
            films.loc[films["year"] >= 2000, "revenue_is_us_only"].mean())


def plot_us_only_box_office(movies):
    """Line: share of each year's films with box office whose TMDb "worldwide" figure is really just the
    US total (revenue_is_us_only). This is why worldwide box office charts start in 2000."""
    films = movies[movies["revenue_usd"].notna()]
    if films.empty:
        return message_figure("No films with box office to show.")
    stats = films.groupby("year")["revenue_is_us_only"].agg(share="mean", n="size")
    years = stats.index.astype(int)
    fig = go.Figure(go.Scatter(
        x=years, y=stats["share"], mode="lines+markers", name="US-only 'worldwide' box office",
        line=dict(color=LOW_COLOR, width=2), marker=dict(size=5), customdata=stats[["n"]],
        hovertemplate="%{x}: %{y:.0%} of films<br>n = %{customdata[0]} films with box office<extra></extra>",
    ))
    if years.min() < 2000 <= years.max():
        fig.add_vline(x=2000, line_dash="dash", line_color="gray",
                      annotation_text="Worldwide box office charts start here", annotation_position="top right")
    before, after = us_only_share(movies)
    parts = []
    if not pd.isna(before):
        parts.append(f"{before:.0%} of films before 2000")
    if not pd.isna(after):
        parts.append(f"{after:.0%} from 2000 on")
    fig.update_xaxes(title_text="Release year", dtick=5)
    fig.update_yaxes(title_text="Share of films with box office", tickformat=".0%", range=[0, 1])
    fig.update_layout(
        template="plotly_white", height=420, font=dict(size=13), showlegend=False,
        title=dict(text="How often TMDb's 'worldwide' box office is really just the US total"
                        f"<br><sup>{' vs. '.join(parts)} (n = {len(films):,} films with box office)</sup>"),
    )
    return fig


# ---------------------------------------------------------------------------
# Over time (non-money measures)
# ---------------------------------------------------------------------------

def measure_values(movies, measure):
    """The column behind a measure: the numbers themselves, or 1 / 0 for a share."""
    spec = MEASURES[measure]
    if spec["kind"] == "non_english":
        return (movies[spec["col"]] != "en").astype(float) * 100
    return movies[spec["col"]]


def plot_over_time(movies, measure, band=False):
    """Line: median per release year (or share, for "% not in English"). `band` shades the middle 50%."""
    values = measure_values(movies, measure).dropna()
    if values.empty:
        return message_figure("No films with this measure for this selection.")
    by_year = values.groupby(movies.loc[values.index, "year"])
    share = MEASURES[measure]["kind"] == "non_english"
    yearly = pd.DataFrame({"mid": by_year.mean() if share else by_year.median(), "n": by_year.size()})
    years = yearly.index.astype(int)

    fig = go.Figure()
    if band and not share:
        fig.add_trace(go.Scatter(x=years, y=by_year.quantile(0.75), line=dict(width=0), showlegend=False,
                                 hoverinfo="skip"))
        fig.add_trace(go.Scatter(x=years, y=by_year.quantile(0.25), fill="tonexty", line=dict(width=0),
                                 fillcolor="rgba(99,110,250,0.18)", name="Middle 50% of films", hoverinfo="skip"))
    fig.add_trace(go.Scatter(
        x=years, y=yearly["mid"], mode="lines+markers", name="Share" if share else "Median",
        line=dict(color=COLOR, width=3), marker=dict(size=5), customdata=yearly[["n"]],
        hovertemplate="%{x}: %{y:,.1f}<br>n = %{customdata[0]} films<extra></extra>",
    ))
    fig.update_xaxes(title_text="Release year", dtick=5)
    fig.update_yaxes(title_text=measure, rangemode="tozero" if share else "normal")
    fig.update_layout(
        template="plotly_white", height=440, font=dict(size=13), showlegend=band and not share,
        legend=dict(orientation="h", y=-0.18),
        title=dict(text=f"{measure} by release year"
                        f"<br><sup>{'Share' if share else 'Median'} per year, n = {len(values):,} films "
                        f"{years.min()}-{years.max()}</sup>"),
    )
    return fig


def decade_medians(movies, measure):
    """The measure per decade (median, or share for "% not in English"), e.g. {1980: 101.0, ...}."""
    values = measure_values(movies, measure).dropna()
    by_decade = values.groupby(movies.loc[values.index, "decade"])
    stats = by_decade.mean() if MEASURES[measure]["kind"] == "non_english" else by_decade.median()
    return {int(d): v for d, v in stats.items()}


# ---------------------------------------------------------------------------
# Look up one film
# ---------------------------------------------------------------------------

def percentile(history, col, value):
    """How the value compares with the history sample, e.g. "Higher than 85% of films" (None if no value)."""
    if pd.isna(value):
        return None
    return f"Higher than {int((history[col].dropna() < value).mean() * 100)}% of films"


def money_text(v):
    """$1.2B, $45.0M, or "n/a"."""
    if pd.isna(v):
        return "n/a"
    return f"${v / 1e9:,.2f}B" if v >= 1e9 else f"${v / 1e6:,.1f}M"


def movie_facts(all_movies, history, snapshots, tmdb_id):
    """One film's numbers for the lookup slide: ratings with percentiles (vs. the history sample),
    budget, box office, ROI, and today's trending rank / whether it's in theaters now."""
    m = all_movies[all_movies["tmdb_id"] == tmdb_id].iloc[0]
    latest = snapshots[snapshots["snapshot_date"] == snapshots["snapshot_date"].max()]
    rank = latest.loc[(latest["list_type"] == "trending") & (latest["tmdb_id"] == tmdb_id), "rank"]
    verified = not m["revenue_is_us_only"] and not pd.isna(m["year"]) and m["year"] >= 2000
    details = [
        "" if pd.isna(m["release_date"]) else f"{m['release_date']:%b %d, %Y}",
        m["genres"] if isinstance(m["genres"], str) and m["genres"] else "no genres",
        m["rated"] if isinstance(m["rated"], str) and m["rated"] else "unrated",
        "" if pd.isna(m["runtime_min"]) else f"{int(m['runtime_min'])} min",
    ]
    return {
        "title": m["title"],
        "details": " · ".join(d for d in details if d),
        "imdb": "n/a" if pd.isna(m["imdb_rating"]) else f"{m['imdb_rating']:.1f}",
        "imdb_pct": percentile(history, "imdb_rating", m["imdb_rating"]),
        "metascore": "n/a" if pd.isna(m["metascore"]) else f"{int(m['metascore'])}",
        "metascore_pct": percentile(history, "metascore", m["metascore"]),
        "budget": money_text(m["budget_usd"]),
        "us_box_office": money_text(m["box_office_usd"]),
        "worldwide_box_office": money_text(m["revenue_usd"]) if verified else "n/a",
        "roi": f"{m['roi']:.1f}x" if verified and not pd.isna(m["roi"]) else "n/a",
        "awards": m["awards"] if isinstance(m["awards"], str) and m["awards"] not in ("", "N/A") else None,
        "trending": f"#{int(rank.iloc[0])}" if len(rank) else "No",
        "in_theaters": "Yes" if ((latest["list_type"] == "now_playing") & (latest["tmdb_id"] == tmdb_id)).any() else "No",
    }
