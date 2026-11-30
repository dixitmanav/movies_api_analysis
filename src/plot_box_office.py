"""
Box office charts for the dashboard.

Each plot_* function takes the movies DataFrame from load_clean_data.load_movies() and returns a
Plotly figure. The functions don't draw any widgets; app.py passes widget values in as arguments
(filtered films, a film to highlight, a blockbuster cutoff, a worldwide / US choice).

Which films each chart uses:
- Worldwide box office (revenue_usd): only films released 2000-2025 with a US box office figure and a
  worldwide total clearly bigger than it (revenue_is_us_only is False). For many older films TMDb's
  "worldwide" number is really just the US total, which would make them look far less successful.
- US box office (box_office_usd, from OMDb): every film that has it, 1980-2025.
- Blockbuster: $500M+ worldwide box office. For the US versions, films released before 2000 count
  when they earned $200M+ in the US. Both cutoffs move together when the threshold changes.
- Money is in nominal USD (not adjusted for inflation). Typical values are medians, because a few
  huge hits pull averages far above what most films earn.
"""

import numpy as np
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go


# ---------------------------------------------------------------------------
# Which films count, blockbusters, filters
# ---------------------------------------------------------------------------

WORLDWIDE_BLOCKBUSTER = 500e6      # worldwide box office, films released 2000+
PRE_2000_US_BLOCKBUSTER = 200e6    # US box office, films released before 2000 (US charts only)
MIN_CHART_FILMS = 30               # below this, a chart shows a message instead of an unreliable picture
TOO_FEW = "Not enough films for this selection. Try a wider year range or more genres."
WORLDWIDE_ONLY_2000 = "Worldwide box office is only verified for films released 2000-2025. Include later years."


def worldwide_box_office_films(movies):
    """Films released 2000-2025 with verified worldwide box office: a US box office figure exists and
    worldwide box office is clearly bigger than it (not flagged revenue_is_us_only)."""
    keep = ((movies["year"] >= 2000) & movies["revenue_usd"].notna()
            & movies["box_office_usd"].notna() & ~movies["revenue_is_us_only"])
    return movies[keep.fillna(False)]


def us_box_office_films(movies):
    """Films with a US box office figure (1980-2025)."""
    return movies[movies["box_office_usd"].notna()]


BOX_OFFICE = {
    "worldwide": dict(films=worldwide_box_office_films, col="revenue_usd", name="worldwide box office",
                      sample="verified worldwide box office"),
    "us": dict(films=us_box_office_films, col="box_office_usd", name="US box office",
               sample="US box office"),
}


def is_blockbuster(df, market="worldwide", threshold=WORLDWIDE_BLOCKBUSTER):
    """True for blockbusters. Worldwide: `threshold`+ worldwide box office ($500M by default).
    US: the same 2000+ films, plus pre-2000 films with US box office above the matching US cutoff
    ($200M when the worldwide cutoff is $500M; it scales with the threshold)."""
    worldwide_hit = worldwide_box_office_films(df)["revenue_usd"] >= threshold
    hit = pd.Series(False, index=df.index)
    hit[worldwide_hit[worldwide_hit].index] = True
    if market == "us":
        us_cutoff = threshold * PRE_2000_US_BLOCKBUSTER / WORLDWIDE_BLOCKBUSTER
        hit |= (df["year"] < 2000).fillna(False) & (df["box_office_usd"] >= us_cutoff)
    return hit


def filter_movies(movies, years=None, genres=None):
    """Keep films released in `years` (start, end), inclusive, that have any of `genres`."""
    df = movies
    if years:
        df = df[df["year"].between(*years)]
    if genres:
        df = df[df["genres"].fillna("").str.split(", ").apply(lambda gs: any(g in gs for g in genres))]
    return df


def budget_chart_films(movies):
    """The films plot_budget_vs_box_office() draws: verified worldwide box office (2000-2025) and a budget."""
    return worldwide_box_office_films(movies).dropna(subset=["budget_usd"])


def factor_chart_films(movies, factor, market="worldwide"):
    """The films plot_vs_box_office() draws for `factor` and `market`: box office for that market and a
    value for the factor."""
    return BOX_OFFICE[market]["films"](movies).dropna(subset=[factor])


def film_options(movies):
    """{"Title (Year)": tmdb_id} for every film, sorted by title, for a searchable film picker."""
    labels = movies["title"] + " (" + movies["year"].astype(str) + ")"
    return dict(sorted(zip(labels, movies["tmdb_id"])))


# ---------------------------------------------------------------------------
# Shared chart helpers
# ---------------------------------------------------------------------------

def spearman(x, y):
    """Spearman correlation: the ordinary (Pearson) correlation of the two columns' ranks.
    Same result as .corr(method="spearman"), without needing scipy."""
    return x.rank().corr(y.rank())


def sample_text(df, market="worldwide"):
    """Describes the films in a chart, e.g. "films 2000-2025, verified worldwide box office"."""
    return f"films {int(df['year'].min())}-{int(df['year'].max())}, {BOX_OFFICE[market]['sample']}"


def money(v):
    """$500M, $1B, $1.5B"""
    return f"${v / 1e9:g}B" if v >= 1e9 else f"${v / 1e6:,.0f}M"


def dollar_ticks(max_value, step, include_zero=True):
    """Tick positions and labels in plain dollars, e.g. $0, $500M, $1B, $1.5B."""
    vals = np.arange(0 if include_zero else step, max_value + step, step)
    labels = [f"${v / 1e9:g}B" if v >= 1e9 else f"${v / 1e6:g}M" if v > 0 else "$0" for v in vals]
    return vals, labels


def too_few(movies, market="worldwide", extra=""):
    """Message chart for a selection with too few films, explaining the 2000+ rule when it's the reason."""
    if market == "worldwide" and len(movies) and movies["year"].max() < 2000:
        return message_figure(WORLDWIDE_ONLY_2000)
    return message_figure(TOO_FEW + extra)


def message_figure(text, height=300):
    """An empty chart with a message, for selections with too few films."""
    fig = go.Figure()
    fig.add_annotation(text=text, x=0.5, y=0.5, xref="paper", yref="paper", showarrow=False, font=dict(size=16))
    fig.update_xaxes(visible=False)
    fig.update_yaxes(visible=False)
    fig.update_layout(template="plotly_white", height=height)
    return fig


def label_top_films(fig, df, x, y, top=3, skip=None):
    """Label the `top` films by the y column. Labels go left of the leftmost films and right of the
    rightmost, sorted by position, so the leader lines never cross. `skip`: a tmdb_id labeled elsewhere."""
    picks = df[df["tmdb_id"] != skip].nlargest(top, y).sort_values(x)
    for i, (_, row) in enumerate(picks.iterrows()):
        left = i < (len(picks) + 1) // 2
        fig.add_annotation(x=row[x], y=row[y], text=row["label"], showarrow=True, arrowhead=0,
                           ax=-40 if left else 40, ay=-20 - 12 * (i % 2), font=dict(size=11),
                           xanchor="right" if left else "left")   # text extends away from the point


def highlight_film(fig, df, x, y, tmdb_id):
    """Draw the chosen film as a large labeled marker. Returns a note for the subtitle if the film
    isn't in this chart, otherwise an empty string."""
    if tmdb_id is None:
        return ""
    row = df[df["tmdb_id"] == tmdb_id]
    if row.empty:
        return " The selected film isn't in this chart (missing figures or outside the sample/filters)."
    r = row.iloc[0]
    fig.add_trace(go.Scatter(
        x=[r[x]], y=[r[y]], mode="markers", name=f"Selected: {r['label']}",
        marker=dict(size=15, color="#EF553B", line=dict(color="white", width=2)),
        hovertemplate=f"<b>{r['label']}</b><extra></extra>",
    ))
    fig.add_annotation(x=r[x], y=r[y], text=f"<b>{r['label']}</b>", showarrow=True, arrowhead=2,
                       ax=0, ay=-45, font=dict(color="#EF553B", size=13), bgcolor="white")
    return ""


# ---------------------------------------------------------------------------
# Budget vs. box office
# ---------------------------------------------------------------------------

def plot_budget_vs_box_office(movies, highlight=None, label_top=3):
    """Scatter of budget vs. worldwide box office (one dot per film) with break-even and 2.5x lines.
    The top `label_top` films by box office are labeled; `highlight` (a tmdb_id) marks a chosen film."""
    df = budget_chart_films(movies).copy()
    if len(df) < MIN_CHART_FILMS:
        return too_few(movies)
    df["label"] = df["title"] + " (" + df["year"].astype(str) + ")"
    broke_even = (df["roi"] > 1).mean()
    hit_2_5x = (df["roi"] >= 2.5).mean()

    fig = px.scatter(
        df, x="budget_usd", y="revenue_usd",
        custom_data=["label", "roi"],
        opacity=0.35,
        template="plotly_white",
        labels={"budget_usd": "Budget (USD)", "revenue_usd": "Worldwide box office (USD)"},
    )
    fig.update_traces(
        marker=dict(size=5),
        hovertemplate="<b>%{customdata[0]}</b><br>Budget: $%{x:,.0f}<br>Box office: $%{y:,.0f}"
                      "<br>ROI: %{customdata[1]:.1f}x<extra></extra>",
    )

    # reference lines across the full budget range
    lo, hi = 0, df["budget_usd"].max()
    for mult, name, dash in [(1, "Break-even (box office = budget)", "solid"),
                             (2.5, "2.5x budget (rough profit line)", "dash")]:
        fig.add_trace(go.Scatter(x=[lo, hi], y=[lo * mult, hi * mult], mode="lines", name=name,
                                 line=dict(color="gray", dash=dash, width=1), hoverinfo="skip"))

    label_top_films(fig, df, "budget_usd", "revenue_usd", label_top, skip=highlight)
    note = highlight_film(fig, df, "budget_usd", "revenue_usd", highlight)

    x_vals, x_text = dollar_ticks(df["budget_usd"].max(), 100e6)
    y_vals, y_text = dollar_ticks(df["revenue_usd"].max(), 500e6, include_zero=False)   # one $0 at the corner is enough
    fig.update_xaxes(tickvals=x_vals, ticktext=x_text, rangemode="tozero")
    fig.update_yaxes(tickvals=y_vals, ticktext=y_text, rangemode="tozero")
    fig.update_layout(
        height=600, legend=dict(orientation="h", y=-0.15), font=dict(size=13),
        title=dict(text=(
            "Budget vs. worldwide box office"
            f"<br><sup>{broke_even:.0%} earned back their budget, but only {hit_2_5x:.0%} reached 2.5x, "
            f"a common rule of thumb for profit (n = {len(df):,} {sample_text(df)}){note}</sup>"
        )),
    )
    return fig


# ---------------------------------------------------------------------------
# What predicts box office: budget, popularity, audience and critic scores
# ---------------------------------------------------------------------------

PREDICTORS = {
    "Budget": "budget_usd",
    "Popularity (IMDb votes)": "imdb_votes",
    "Audience score (IMDb rating)": "imdb_rating",
    "Critic score (Metascore)": "metascore",
}
FACTORS = {
    "metascore": dict(label="Critic score (Metascore, 0-100)", bins=list(range(0, 101, 10))),
    "imdb_rating": dict(label="Audience score (IMDb rating, 1-10)", bins=list(range(1, 11))),
    "imdb_votes": dict(label="Popularity (IMDb votes)", bins="deciles"),
}
MIN_BAND_FILMS = 20
RATING_GROUPS = {
    "metascore": dict(
        axis="Metacritic review category",
        bins=[0, 40, 61, 81, 101],
        labels=["Unfavorable (0-39)", "Mixed (40-60)", "Favorable (61-80)", "Acclaim (81-100)"],
    ),
    "imdb_rating": dict(
        axis="IMDb rating",
        bins=[0, 6, 7, 8, 10.01],
        labels=["Under 6", "6.0-6.9", "7.0-7.9", "8.0+"],
    ),
}


def plot_box_office_predictors(movies, market="worldwide"):
    """Bar chart: Spearman correlation of box office (worldwide or US) with budget, popularity,
    audience score and critic score."""
    rev = BOX_OFFICE[market]
    films = rev["films"](movies)
    if len(films) < MIN_CHART_FILMS:
        return too_few(movies, market)
    rows = []
    for name, col in PREDICTORS.items():
        pair = films.dropna(subset=[col])
        rows.append({"factor": name, "n": len(pair), "correlation": spearman(pair[col], pair[rev["col"]])})
    df = pd.DataFrame(rows).sort_values("correlation")

    fig = px.bar(
        df, x="correlation", y="factor", orientation="h",
        template="plotly_white",
        labels={"correlation": f"Correlation with {rev['name']} (Spearman)", "factor": ""},
    )
    fig.update_traces(hovertemplate="%{y}: %{x:.2f}<extra></extra>")
    # value labels to the right of each bar (or of zero, for negative bars) so they never overlap the axis labels
    for _, r in df.iterrows():
        fig.add_annotation(x=max(r["correlation"], 0) + 0.01, y=r["factor"], xanchor="left", showarrow=False,
                           text=f"{r['correlation']:.2f}  (n = {r['n']:,})", font=dict(size=12))
    fig.update_xaxes(range=[-0.1, 1], zeroline=True, zerolinecolor="gray")
    fig.update_layout(
        title=dict(text="What predicts box office?"
                        f"<br><sup>Correlation with {rev['name']} (0 = none, 1 = perfect), {sample_text(films, market)}. "
                        "Ratings barely move the typical film's box office, but the charts below show where they matter.</sup>"),
        height=420, font=dict(size=13),
    )
    return fig


def box_office_by_band(df, col, bins, rev_col="revenue_usd"):
    """Median box office per band of `col` (bands with MIN_BAND_FILMS+ films)."""
    df = df.copy()
    if bins == "deciles":
        df["band"] = pd.qcut(df[col], 10)
    else:
        df["band"] = pd.cut(df[col], bins=bins, right=False, include_lowest=True)
    bands = df.groupby("band", observed=True).agg(
        x=(col, "median"),                       # where to place the band on the x-axis
        n=(rev_col, "size"),
        median_box_office=(rev_col, "median"),
    )
    return bands[bands["n"] >= MIN_BAND_FILMS].reset_index()


def plot_vs_box_office(movies, factor, market="worldwide", highlight=None, label_top=3):
    """Scatter of one factor ("metascore", "imdb_rating" or "imdb_votes") vs. box office (worldwide
    or US), with the median box office per band. `highlight` (a tmdb_id) marks a chosen film."""
    col, spec, rev = factor, FACTORS[factor], BOX_OFFICE[market]
    y = rev["col"]
    df = factor_chart_films(movies, col, market).copy()
    if len(df) < MIN_CHART_FILMS:
        return too_few(movies, market)
    df["label"] = df["title"] + " (" + df["year"].astype(str) + ")"
    bands = box_office_by_band(df, col, spec["bins"], y)
    if bands.empty:
        return message_figure(TOO_FEW)

    fig = go.Figure()
    fig.add_trace(go.Scatter(
        x=df[col], y=df[y], mode="markers", name="Films",
        marker=dict(size=5, opacity=0.3), customdata=df[["label"]],
        hovertemplate="<b>%{customdata[0]}</b><br>" + spec["label"] + ": %{x:,}<br>Box office: $%{y:,.0f}<extra></extra>",
    ))
    fig.add_trace(go.Scatter(
        x=bands["x"], y=bands["median_box_office"], mode="lines+markers", name="Median box office (typical film)",
        line=dict(color="black", width=2), customdata=bands[["n"]],
        hovertemplate="Median box office: $%{y:,.0f}<br>n = %{customdata[0]:,}<extra></extra>",
    ))
    label_top_films(fig, df, col, y, label_top, skip=highlight)
    note = highlight_film(fig, df, col, y, highlight)

    step = 500e6 if df[y].max() > 1.5e9 else 250e6
    y_vals, y_text = dollar_ticks(df[y].max(), step, include_zero=False)
    fig.update_yaxes(title_text=f"{rev['name'][0].upper() + rev['name'][1:]} (USD)",
                     tickvals=y_vals, ticktext=y_text, rangemode="tozero")
    fig.update_xaxes(title_text=spec["label"])
    fig.update_layout(
        template="plotly_white", height=600, font=dict(size=13), legend=dict(orientation="h", y=-0.15),
        title=dict(text=(
            f"{spec['label'].split(' (')[0]} vs. {rev['name']}"
            f"<br><sup>Typical film (median per band): ${bands['median_box_office'].min() / 1e6:,.0f}M to "
            f"${bands['median_box_office'].max() / 1e6:,.0f}M. "
            f"Spearman = {spearman(df[col], df[y]):.2f}, n = {len(df):,} {sample_text(df, market)}.{note}</sup>"
        )),
    )
    return fig


def rating_mix(movies, factor, market="worldwide", threshold=WORLDWIDE_BLOCKBUSTER):
    """Share of blockbusters and of non-blockbusters in each rating group, plus the films used."""
    spec = RATING_GROUPS[factor]
    df = BOX_OFFICE[market]["films"](movies).dropna(subset=[factor]).copy()
    df["group"] = pd.cut(df[factor], bins=spec["bins"], right=False, labels=spec["labels"])
    df["blockbuster"] = is_blockbuster(df, market, threshold)
    mix = pd.DataFrame({
        "non-blockbuster": df.loc[~df["blockbuster"], "group"].value_counts(normalize=True),
        "blockbuster": df.loc[df["blockbuster"], "group"].value_counts(normalize=True),
        "blockbuster count": df.loc[df["blockbuster"], "group"].value_counts(),
    }).reindex(spec["labels"])
    return mix, df


def plot_blockbuster_ratings(movies, factor, market="worldwide", threshold=WORLDWIDE_BLOCKBUSTER):
    """Grouped bars: share of blockbusters (`threshold`+, $500M by default) vs. non-blockbusters
    in each rating group ("metascore" or "imdb_rating")."""
    spec = RATING_GROUPS[factor]
    mix, df = rating_mix(movies, factor, market, threshold)
    hits, other = df[df["blockbuster"]], df[~df["blockbuster"]]
    if len(hits) < 10 or len(other) < MIN_CHART_FILMS:
        return too_few(movies, market, " Or lower the blockbuster cutoff.")
    us_cutoff = threshold * PRE_2000_US_BLOCKBUSTER / WORLDWIDE_BLOCKBUSTER
    hit_label = (f"Blockbusters, {money(threshold)}+" if market == "worldwide"
                 else f"Blockbusters, {money(threshold)}+ worldwide or pre-2000 {money(us_cutoff)}+ US")

    long = pd.DataFrame({
        "group": spec["labels"] * 2,
        "films": [f"Non-blockbusters (n = {len(other):,})"] * len(mix) + [f"{hit_label} (n = {len(hits):,})"] * len(mix),
        "share": list(mix["non-blockbuster"]) + list(mix["blockbuster"]),
    })

    if factor == "metascore":
        panned = (hits[factor] < 40).mean()
        title = ("Almost no blockbuster was badly reviewed by critics" if panned < 0.05
                 else "Few blockbusters were badly reviewed by critics")
        subtitle = (f"{panned:.0%} of blockbusters got unfavorable reviews (Metascore under 40), "
                    f"vs. {(other[factor] < 40).mean():.0%} of non-blockbusters")
    else:
        title = "Audiences rate blockbusters higher"
        subtitle = (f"{(hits[factor] >= 8).mean():.0%} of blockbusters are rated 8+ on IMDb, vs. "
                    f"{(other[factor] >= 8).mean():.0%} of non-blockbusters; {(hits[factor] < 6).mean():.0%} are rated "
                    f"under 6, vs. {(other[factor] < 6).mean():.0%}")
    subtitle += f" ({sample_text(df, market)})"

    fig = px.bar(
        long, x="group", y="share", color="films", barmode="group", template="plotly_white",
        labels={"group": spec["axis"], "share": "Share of films", "films": ""},
        color_discrete_sequence=["#B0B7C3", "#636EFA"],
    )
    fig.update_traces(texttemplate="%{y:.0%}", textposition="outside", hovertemplate="%{x}: %{y:.0%}<extra></extra>")
    fig.update_yaxes(tickformat=".0%", rangemode="tozero")
    fig.update_layout(title=dict(text=f"{title}<br><sup>{subtitle}</sup>"),
                      height=500, font=dict(size=13), legend=dict(orientation="h", y=-0.2))
    return fig


# ---------------------------------------------------------------------------
# Return on investment by genre, decade and MPAA rating
# ---------------------------------------------------------------------------

MPAA_ORDER = ["G", "PG", "PG-13", "R", "NC-17", "Not Rated"]   # TV / Other / Unknown aren't theatrical MPAA ratings
MIN_GROUP_FILMS = 20
ROI_VIEWS = {"genre": "genre", "decade": "decade", "rating_group": "MPAA rating"}


def roi_by(movies, factor, genres=None):
    """Median ROI and film count per group (films with verified worldwide box office), the groups
    left off for having too few films, and the films used. `genres`: in the genre view, show only these."""
    df = worldwide_box_office_films(movies)
    df = df[df["roi"].notna()].copy()
    if factor == "genre":
        df = df.assign(group=df["genres"].str.split(", ")).explode("group")
        if genres:
            df = df[df["group"].isin(genres)]
    elif factor == "decade":
        df["group"] = df["decade"].astype(int).astype(str) + "s"
    else:
        df = df[df["rating_group"].isin(MPAA_ORDER)]
        df["group"] = df["rating_group"]
    stats = df.groupby("group")["roi"].agg(median="median", n="size").reset_index()
    dropped = stats.loc[stats["n"] < MIN_GROUP_FILMS, "group"].tolist()
    return stats[stats["n"] >= MIN_GROUP_FILMS], dropped, df


def plot_roi_by(movies, factor, genres=None):
    """Bar chart of median ROI by "genre", "decade" or "rating_group" (MPAA rating)."""
    stats, dropped, df = roi_by(movies, factor, genres)
    if stats.empty:
        return too_few(movies)
    overall = df.drop_duplicates("tmdb_id")["roi"].median()   # median of the films in this chart, each counted once
    stats["text"] = stats.apply(lambda r: f"{r['median']:.1f}x  (n = {r['n']:,})", axis=1)
    axis_title = "Median ROI (worldwide box office / budget)"

    if factor == "genre":
        stats = stats.sort_values("median")          # horizontal bars: highest at the top
        fig = px.bar(stats, x="median", y="group", orientation="h", text="text", template="plotly_white")
        fig.add_trace(go.Scatter(x=[overall, overall], y=[stats["group"].iloc[0], stats["group"].iloc[-1]],
                                 mode="lines", line=dict(color="gray", dash="dash"), hoverinfo="skip",
                                 name=f"Median, all films in this chart: {overall:.1f}x"))
        fig.update_xaxes(title_text=axis_title, ticksuffix="x", range=[0, stats["median"].max() * 1.1])
        fig.update_yaxes(title_text="")
        height = 650
    else:
        order = sorted(stats["group"]) if factor == "decade" else [g for g in MPAA_ORDER if g in set(stats["group"])]
        stats = stats.set_index("group").loc[order].reset_index()
        fig = px.bar(stats, x="group", y="median", text="text", template="plotly_white")
        fig.add_trace(go.Scatter(x=[stats["group"].iloc[0], stats["group"].iloc[-1]], y=[overall, overall],
                                 mode="lines", line=dict(color="gray", dash="dash"), hoverinfo="skip",
                                 name=f"Median, all films in this chart: {overall:.1f}x"))
        fig.update_yaxes(title_text=axis_title, ticksuffix="x", range=[0, stats["median"].max() * 1.1])
        fig.update_xaxes(title_text="")
        height = 500

    top, bottom = stats.loc[stats["median"].idxmax()], stats.loc[stats["median"].idxmin()]
    summary = (f"{top['group']}: {top['median']:.1f}x." if len(stats) == 1 else
               f"Highest: {top['group']} ({top['median']:.1f}x). Lowest: {bottom['group']} ({bottom['median']:.1f}x).")
    left_off = f"; fewer than {MIN_GROUP_FILMS} films, left off: " + ", ".join(dropped) if dropped else ""
    # labels inside the bars at their base, well away from the reference line
    fig.update_traces(selector=dict(type="bar"), textposition="inside", insidetextanchor="start",
                      textfont=dict(color="white"), hovertemplate="%{text}<extra></extra>")
    fig.update_layout(
        height=height, font=dict(size=13), showlegend=True,
        legend=dict(orientation="h", y=-0.12 if factor == "genre" else -0.15),
        title=dict(text=(
            f"Median return on investment by {ROI_VIEWS[factor]}"
            f"<br><sup>{summary} n = {df['tmdb_id'].nunique():,} {sample_text(df)}{left_off}</sup>"
        )),
    )
    return fig


# ---------------------------------------------------------------------------
# Budgets and box office over time
# ---------------------------------------------------------------------------

def add_covid_band(fig, first_year, last_year):
    """Shade 2020-2021 when the chart's years include them."""
    if first_year <= 2021 and last_year >= 2020:
        fig.add_vrect(x0=2019.5, x1=2021.5, fillcolor="gray", opacity=0.15, line_width=0,
                      annotation_text="COVID-19", annotation_position="top left")


def plot_box_office_over_time(movies, market="us", show_budget=True):
    """Median box office (US or worldwide) and, optionally, median budget per release year."""
    rev = BOX_OFFICE[market]
    films = rev["films"](movies)
    if len(films) < MIN_CHART_FILMS:
        return too_few(movies, market)
    first_year, last_year = int(films["year"].min()), int(films["year"].max())
    years = movies[movies["year"].between(first_year, last_year)]   # budget line: every film with a budget

    lines = {f"Median {rev['name']}": films.groupby("year")[rev["col"]].agg(["median", "count"])}
    if show_budget:
        lines["Median budget"] = years.groupby("year")["budget_usd"].agg(["median", "count"])
    colors = {"Median budget": "gray", f"Median {rev['name']}": "#636EFA"}

    fig = go.Figure()
    for name, stats in lines.items():
        fig.add_trace(go.Scatter(
            x=stats.index.astype(int), y=stats["median"], mode="lines+markers", name=name,
            line=dict(color=colors[name], width=2), marker=dict(size=5), customdata=stats[["count"]],
            hovertemplate="%{x}: $%{y:,.0f}<br>n = %{customdata[0]} films<extra>" + name + "</extra>",
        ))
    add_covid_band(fig, first_year, last_year)

    top = max(s["median"].max() for s in lines.values())
    y_vals, y_text = dollar_ticks(top, 20e6 if top < 100e6 else 25e6, include_zero=True)
    fig.update_yaxes(title_text="Median per film (USD, nominal)", tickvals=y_vals, ticktext=y_text, range=[0, top * 1.12])
    fig.update_xaxes(title_text="Release year", dtick=5)
    title = (f"Budgets and {rev['name']} over time" if show_budget
             else f"{rev['name'][0].upper() + rev['name'][1:]} over time")
    fig.update_layout(
        template="plotly_white", height=550, font=dict(size=13), legend=dict(orientation="h", y=-0.18),
        title=dict(text=(
            f"{title}<br><sup>Median per film by release year, {first_year}-{last_year}, nominal USD (not adjusted for inflation)</sup>"
        )),
    )
    return fig


# ---------------------------------------------------------------------------
# Share of box office from the US
# ---------------------------------------------------------------------------

def plot_us_share(movies, factor="year", genres=None):
    """Median US share of worldwide box office (each film's US box office / worldwide box office),
    by release year (line, factor="year") or by genre (bars, factor="genre")."""
    df = worldwide_box_office_films(movies).copy()
    if len(df) < MIN_CHART_FILMS:
        return too_few(movies)
    df["us_share"] = df["box_office_usd"] / df["revenue_usd"]
    n = len(df)

    if factor == "year":
        stats = df.groupby("year")["us_share"].agg(typical="median", n="size")
        years = stats.index.astype(int)
        fig = go.Figure(go.Scatter(
            x=years, y=stats["typical"], mode="lines+markers", name="Median US share",
            line=dict(color="#636EFA", width=2), marker=dict(size=5), customdata=stats[["n"]],
            hovertemplate="%{x}: median %{y:.0%} from the US<br>n = %{customdata[0]} films<extra></extra>",
        ))
        add_covid_band(fig, years.min(), years.max())
        fig.update_xaxes(title_text="Release year", dtick=5)
        fig.update_yaxes(title_text="Median US share of the year's films", tickformat=".0%", range=[0, 0.7])
        first, low, low_year = stats["typical"].iloc[0], stats["typical"].min(), int(stats["typical"].idxmin())
        title = "Share of box office from the US, by release year"
        subtitle = (f"Typical film: {first:.0%} from the US in {years[0]}, as low as {low:.0%} in {low_year}. "
                    f"n = {n:,} {sample_text(df)}")
        height = 520
    else:
        by_genre = df.assign(genre=df["genres"].str.split(", ")).explode("genre")
        if genres:
            by_genre = by_genre[by_genre["genre"].isin(genres)]
        stats = by_genre.groupby("genre")["us_share"].agg(median="median", n="size").reset_index()
        stats = stats[stats["n"] >= MIN_GROUP_FILMS].sort_values("median")
        if stats.empty:
            return too_few(movies)
        stats["text"] = stats.apply(lambda r: f"{r['median']:.0%}  (n = {r['n']:,})", axis=1)
        fig = px.bar(stats, x="median", y="genre", orientation="h", text="text")
        fig.update_traces(marker_color="#636EFA", textposition="inside", insidetextanchor="start",
                          textfont=dict(color="white"), hovertemplate="%{y}: %{x:.0%} from the US<extra></extra>",
                          showlegend=False)
        fig.update_xaxes(title_text="Median US share of the genre's films", tickformat=".0%", range=[0, 0.7])
        fig.update_yaxes(title_text="")
        top, bottom = stats.iloc[-1], stats.iloc[0]
        title = "Share of box office from the US, by genre"
        summary = (f"{top['genre']}: {top['median']:.0%} from the US." if len(stats) == 1 else
                   f"Most international: {bottom['genre']} ({bottom['median']:.0%} from the US). "
                   f"Most US-centric: {top['genre']} ({top['median']:.0%}).")
        subtitle = f"{summary} n = {n:,} {sample_text(df)}"
        height = 650

    fig.update_layout(template="plotly_white", height=height, font=dict(size=13),
                      legend=dict(orientation="h", y=-0.18),
                      title=dict(text=f"{title}<br><sup>{subtitle}</sup>"))
    return fig


# ---------------------------------------------------------------------------
# Release months
# ---------------------------------------------------------------------------

MONTHS = ["Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"]


def plot_release_months(movies, metric="box_office"):
    """Bars by release month: median US box office (metric="box_office", films with US box office)
    or number of films released (metric="films", every film passed in)."""
    df = us_box_office_films(movies).copy()
    if len(df) < MIN_CHART_FILMS:
        return message_figure(TOO_FEW)
    df["month"] = df["release_date"].dt.month
    counts = movies["release_date"].dt.month.value_counts().reindex(range(1, 13), fill_value=0)
    stats = df.groupby("month")["box_office_usd"].agg(
        median="median", n="size", hits=lambda s: (s >= 100e6).mean()
    ).reindex(range(1, 13))
    stats["n"] = stats["n"].fillna(0).astype(int)
    stats["label"] = MONTHS

    if metric == "box_office":
        y = stats["median"]
        text = ["" if pd.isna(v) else f"${v / 1e6:.0f}M" for v in y]
        best, worst = y.idxmax(), y.idxmin()
        title = "Median US box office by release month"
        subtitle = (f"Best: {MONTHS[best - 1]} (${y[best] / 1e6:.0f}M). "
                    f"Worst: {MONTHS[worst - 1]} (${y[worst] / 1e6:.0f}M). ")
        y_title = "Median US box office per film (USD)"
        sample = f"n = {len(df):,} {sample_text(df, 'us')}"
    else:
        y, text = counts, [f"{v:,}" for v in counts]
        most, least = counts.idxmax(), counts.idxmin()
        title = "Films released by month"
        subtitle = (f"Most: {MONTHS[most - 1]} ({counts[most]:,} films). "
                    f"Fewest: {MONTHS[least - 1]} ({counts[least]:,}). ")
        y_title = "Number of films released"
        sample = f"n = {int(counts.sum()):,} films {int(movies['year'].min())}-{int(movies['year'].max())}"

    fig = go.Figure(go.Bar(
        x=stats["label"], y=y, text=text, marker_color="#636EFA",
        textposition="inside", insidetextanchor="end", textfont=dict(color="white"),
        customdata=stats[["n", "hits", "median"]],
        hovertemplate="%{x}: %{y:,}<br>Films with US box office: %{customdata[0]:,}"
                      "<br>Median US box office: $%{customdata[2]:,.0f}"
                      "<br>Earned $100M+ in the US: %{customdata[1]:.0%}<extra></extra>",
    ))
    if metric == "box_office":
        y_vals, y_text = dollar_ticks(y.max(), 10e6, include_zero=True)
        fig.update_yaxes(tickvals=y_vals, ticktext=y_text)
    fig.update_yaxes(title_text=y_title)
    fig.update_xaxes(title_text="Release month")
    fig.update_layout(
        template="plotly_white", height=500, font=dict(size=13),
        title=dict(text=f"{title}<br><sup>{subtitle}{sample}</sup>"),
    )
    return fig


# ---------------------------------------------------------------------------
# Numbers for the dashboard's takeaways (recomputed from the data on every run)
# ---------------------------------------------------------------------------

def box_office_facts(movies):
    """The numbers behind the box office takeaways, computed from `movies` (the full history sample)."""
    budget_films = budget_chart_films(movies)
    worldwide = worldwide_box_office_films(movies)
    us = us_box_office_films(movies)
    corr = {}
    for name, col in PREDICTORS.items():
        pair = worldwide.dropna(subset=[col])
        corr[name] = spearman(pair[col], pair["revenue_usd"])
    roi_genre, _, _ = roi_by(movies, "genre")
    roi_rating, _, _ = roi_by(movies, "rating_group")
    budgets = movies.groupby("year")["budget_usd"].median()
    us_by_year = us.groupby("year")["box_office_usd"].median()
    share = (worldwide["box_office_usd"] / worldwide["revenue_usd"]).groupby(worldwide["year"]).median()
    months = us.groupby(us["release_date"].dt.month)["box_office_usd"].median()
    first = int(budgets.index.min())
    after_2000 = budgets[budgets.index > 2000]
    pick = lambda s, how: (s.idxmax(), s.max()) if how == "max" else (s.idxmin(), s.min())   # noqa: E731
    return dict(
        ww_span=f"{int(worldwide['year'].min())}–{int(worldwide['year'].max())}",
        us_span=f"{int(us['year'].min())}–{int(us['year'].max())}",
        broke_even=(budget_films["roi"] > 1).mean(),
        hit_2_5x=(budget_films["roi"] >= 2.5).mean(),
        corr=corr,
        roi_top=tuple(roi_genre.loc[roi_genre["median"].idxmax(), ["group", "median"]]),
        roi_bottom=tuple(roi_genre.loc[roi_genre["median"].idxmin(), ["group", "median"]]),
        rating_top=tuple(roi_rating.loc[roi_rating["median"].idxmax(), ["group", "median"]]),
        budget_first=(first, budgets[first]),
        budget_2000=budgets.get(2000),
        budget_after_2000=after_2000.median() if len(after_2000) else None,
        us_2019=us_by_year.get(2019),
        us_2020=us_by_year.get(2020),
        share_first=(int(share.index.min()), share.iloc[0]),
        share_low=tuple(pick(share, "min")),
        month_best=(MONTHS[int(months.idxmax()) - 1], months.max()),
        month_worst=(MONTHS[int(months.idxmin()) - 1], months.min()),
    )


def blockbuster_facts(movies, market="worldwide", threshold=WORLDWIDE_BLOCKBUSTER):
    """Shares behind the blockbuster takeaway for one market and cutoff: unfavorable reviews (Metascore
    under 40) and IMDb 8+ among blockbusters vs. non-blockbusters."""
    out = {}
    for factor in ("metascore", "imdb_rating"):
        _, df = rating_mix(movies, factor, market, threshold)
        hits, other = df[df["blockbuster"]], df[~df["blockbuster"]]
        if factor == "metascore":
            out.update(panned_hits=(hits[factor] < 40).mean(), panned_other=(other[factor] < 40).mean())
        else:
            out.update(top_hits=(hits[factor] >= 8).mean(), top_other=(other[factor] >= 8).mean())
        out["hits"] = len(hits)
    return out
