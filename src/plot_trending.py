"""
"What's trending right now" charts for the dashboard.

Each pipeline run saves TMDb's trending and now-playing lists for that day (daily_snapshots_clean).
These functions use only the most recent day, so they show what's trending right now and work the
same whether the pipeline has run once or every day.

Each function takes the snapshots from load_clean_data.load_snapshots() and every movie from
load_clean_data.load_movies(history_only=False, include_shorts=True). Trending films are mostly new
releases that aren't in the 1980-2025 history sample, so all movies are needed for their genres;
the history sample (in_history, no shorts) is the comparison point for genre shares.
The functions return a Plotly figure, a table or numbers; app.py displays them.
"""

import pandas as pd
import plotly.graph_objects as go


def latest_trending(snapshots, all_movies):
    """The most recent day's TMDb trending list (one row per film), with each film's genres."""
    trending = snapshots[snapshots["list_type"] == "trending"]
    latest = trending[trending["snapshot_date"] == trending["snapshot_date"].max()]
    return latest.merge(all_movies[["tmdb_id", "genres"]], on="tmdb_id", how="left")


def genre_shares(films):
    """Share of the films in `films` that have each genre (a film with 3 genres counts in all 3)."""
    per_genre = films.assign(genre=films["genres"].str.split(", ")).explode("genre")
    return per_genre.groupby("genre")["tmdb_id"].nunique() / films["tmdb_id"].nunique()


def message_figure(text, height=300):
    """An empty chart with a message, for selections with nothing to show."""
    fig = go.Figure()
    fig.add_annotation(text=text, x=0.5, y=0.5, xref="paper", yref="paper", showarrow=False, font=dict(size=16))
    fig.update_xaxes(visible=False)
    fig.update_yaxes(visible=False)
    fig.update_layout(template="plotly_white", height=height)
    return fig


def trending_summary(snapshots, all_movies, top=10):
    """Headline numbers for the latest trending list: date, number of films, and how many aren't
    released yet, overall and in the top `top`."""
    today = latest_trending(snapshots, all_movies)
    unreleased = today["trend_status"] == "trending_unreleased"
    in_top = today["rank"] <= top
    return {
        "date": today["snapshot_date"].max(),
        "films": today["tmdb_id"].nunique(),
        "unreleased": int(unreleased.sum()),
        "unreleased_share": float(unreleased.mean()),
        "unreleased_in_top": int((unreleased & in_top).sum()),
        "top": int(in_top.sum()),
    }


def genres_above_usual(snapshots, all_movies, n=3):
    """The `n` genres whose share of today's trending films is furthest above their share of all
    1980-2025 films, e.g. ["Fantasy", "Adventure", "Animation"]."""
    today = latest_trending(snapshots, all_movies)
    history = all_movies[all_movies["in_history"] & ~all_movies["is_short"]]
    gap = (genre_shares(today) - genre_shares(history)).dropna()
    return gap.nlargest(n).index.tolist()


def plot_trending_genres(snapshots, all_movies, genres=None):
    """Bars: share of the latest trending films in each genre, with each genre's share of all
    1980-2025 films as a gray marker for comparison. `genres`: show only these genres."""
    today = latest_trending(snapshots, all_movies)
    day = today["snapshot_date"].max()
    history = all_movies[all_movies["in_history"] & ~all_movies["is_short"]]
    span = f"{int(history['year'].min())}-{int(history['year'].max())}"

    stats = pd.DataFrame({"trending": genre_shares(today), "history": genre_shares(history)}).fillna(0)
    stats = stats[stats["trending"] > 0]
    if genres:
        stats = stats[stats.index.isin(genres)]
    if stats.empty:
        return message_figure("None of the selected genres are trending right now.")
    stats = stats.sort_values("trending")
    stats["gap"] = stats["trending"] - stats["history"]

    fig = go.Figure()
    fig.add_trace(go.Bar(
        x=stats["trending"], y=stats.index, orientation="h", name=f"Trending films, {day:%b %d}",
        marker_color="#636EFA", text=[f"{v:.0%}" for v in stats["trending"]],
        textposition=["inside" if v >= 0.05 else "outside" for v in stats["trending"]],
        insidetextanchor="start", cliponaxis=False,
        hovertemplate="%{y}: %{x:.0%} of trending films<extra></extra>",
    ))
    fig.add_trace(go.Scatter(
        x=stats["history"], y=stats.index, mode="markers", name=f"All films {span}",
        marker=dict(symbol="diamond", size=10, color="#555", line=dict(color="white", width=1)),
        hovertemplate="%{y}: %{x:.0%} of all films " + span + "<extra></extra>",
    ))
    top, above = stats.iloc[-1], stats["gap"].idxmax()
    fig.update_xaxes(title_text="Share of films with this genre (a film can have several)", tickformat=".0%",
                     range=[0, max(stats["trending"].max(), stats["history"].max()) * 1.1])
    fig.update_yaxes(title_text="")
    fig.update_layout(
        template="plotly_white", height=max(350, 30 * len(stats) + 150), font=dict(size=13),
        legend=dict(orientation="h", y=-0.15),
        title=dict(text=(
            f"What's trending right now: genres on TMDb's trending list, {day:%B %d, %Y}"
            f"<br><sup>Most common: {top.name} ({top['trending']:.0%} of {today['tmdb_id'].nunique()} trending films). "
            f"Furthest above its usual share: {above} ({stats.loc[above, 'trending']:.0%} vs. "
            f"{stats.loc[above, 'history']:.0%} of all films)</sup>"
        )),
    )
    return fig


def trending_top(snapshots, all_movies, top=10):
    """The latest day's top trending films as a table for the dashboard."""
    today = latest_trending(snapshots, all_movies).nsmallest(top, "rank")
    return pd.DataFrame({
        "Rank": today["rank"],
        "Film": today["title"],
        "Genres": today["genres"],
        "Release date": today["release_date"].dt.strftime("%b %d, %Y"),
        "Out yet?": today["trend_status"].map({"trending_released": "Yes", "trending_unreleased": "Not yet"}),
    }).reset_index(drop=True)


def search_trending(snapshots, all_movies, query, limit=20):
    """Look up any film in the database by title: today's trending rank (or "No") and whether it's
    in theaters now. Trending matches come first, by rank; then the most-voted films."""
    columns = ["Film", "Year", "Genres", "Trending today", "In theaters now"]
    query = (query or "").strip()
    if not query:
        return pd.DataFrame(columns=columns)

    latest = snapshots[snapshots["snapshot_date"] == snapshots["snapshot_date"].max()]
    rank = latest[latest["list_type"] == "trending"].set_index("tmdb_id")["rank"]
    in_theaters = set(latest.loc[latest["list_type"] == "now_playing", "tmdb_id"])

    matches = all_movies[all_movies["title"].str.contains(query, case=False, regex=False, na=False)].copy()
    matches["rank"] = matches["tmdb_id"].map(rank)
    matches = matches.sort_values(["rank", "imdb_votes"], ascending=[True, False], na_position="last").head(limit)
    return pd.DataFrame({
        "Film": matches["title"],
        "Year": matches["year"].astype("string").fillna(""),
        "Genres": matches["genres"].fillna(""),
        "Trending today": matches["rank"].map(lambda r: "No" if pd.isna(r) else f"#{int(r)}"),
        "In theaters now": matches["tmdb_id"].isin(in_theaters).map({True: "Yes", False: "No"}),
    }).reset_index(drop=True)
