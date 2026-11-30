"""
plot_genres_content.py

Charts about what the films are: genres, MPAA ratings, original languages and runtime.
Every plot_* function takes a DataFrame from load_clean_data.py and returns a Plotly figure,
with no Streamlit code, so the same figure works in the dashboard, in a notebook or saved
as a file.

    S4  plot_genre_counts(genres)               films per genre (context: which genres are big enough to trust)
        plot_top_genre_shares(genres)           top genres' share of each decade's films (one color per genre)
    S5  plot_mpaa_shares(movies)                MPAA rating mix by decade (stacked to 100%)
    S6  plot_language_counts(movies)            films by original language (a caveat about the sample)
    S7  plot_runtime_by_genre(genres)           runtime spread per genre

Run it to save every chart as an interactive HTML file (from the repo's root folder):
    python src/plot_genres_content.py                        # writes to plots/genres_content/
    python src/plot_genres_content.py --out some/folder

Data notes:
  - The sample is the 125 most-voted films of each year, 1980-2025: well-known films, mostly in English.
  - Decades are compared with shares, not counts, because the 2020s cover only 2020-2025.
  - A film with several genres counts in each of them, so genre totals add up to more than
    the number of films.
  - Short films (under 40 minutes) are already left out by the loader.
"""

import argparse
import colorsys
from pathlib import Path

import pandas as pd
import plotly.express as px

TEMPLATE = "plotly_white"
MAIN_COLOR = "#1F77B4"
SMALL_COLOR = "#B0B0B0"       # genres with too few films to trust
SMALL_GROUP = 100             # genres with fewer films are greyed out

LANGUAGE_NAMES = {
    "en": "English", "fr": "French", "it": "Italian", "ja": "Japanese", "es": "Spanish",
    "cn": "Cantonese", "zh": "Mandarin", "de": "German", "ko": "Korean", "pl": "Polish",
    "hi": "Hindi", "sv": "Swedish", "da": "Danish", "ru": "Russian", "pt": "Portuguese",
    "nl": "Dutch", "no": "Norwegian", "fa": "Persian", "th": "Thai", "te": "Telugu",
    "ta": "Tamil", "tr": "Turkish", "he": "Hebrew", "fi": "Finnish", "id": "Indonesian",
}

# NC-17, Other and Unknown are ~3% of films together, so they share one group
MPAA_MERGE = {"NC-17": "Other / unknown", "Other": "Other / unknown", "Unknown": "Other / unknown"}
MPAA_ORDER = ["G", "PG", "PG-13", "R", "Not Rated", "TV", "Other / unknown"]
MPAA_COLORS = {"G": "#2CA02C", "PG": "#98DF8A", "PG-13": "#FFBB33", "R": "#D62728",
               "Not Rated": "#9467BD", "TV": "#17BECF", "Other / unknown": "#C7C7C7"}

RUNTIME_RANGE = [60, 220]     # minutes; keeps the boxes readable (a few epics fall off the edge)

OUT_DIR = Path(__file__).resolve().parent.parent / "plots" / "genres_content"   # repo/plots/...


def _decade_label(s):
    """1980 -> '1980s'."""
    return s.astype(int).astype(str) + "s"


def _language_name(code):
    """ISO code -> full name ('cn' is Cantonese, 'zh' is Mandarin); unknown codes stay as they are."""
    return LANGUAGE_NAMES.get(code, code)


def _label(df):
    """Film names as 'title (year)', since titles repeat for remakes."""
    year = df["year"].astype("Int64").astype(str).replace("<NA>", "?")
    return df["title"] + " (" + year + ")"


def _genre_colors(names):
    """One color per name, in order. Hues step around the color wheel by the golden ratio, so
    names next to each other get clearly different colors for any number of names; brightness
    is fixed so every line reads on a white or a dark background."""
    hues = [(0.6 + i * 0.618034) % 1 for i in range(len(names))]
    return {n: "#{:02x}{:02x}{:02x}".format(*(round(c * 255) for c in colorsys.hls_to_rgb(h, 0.55, 0.75)))
            for n, h in zip(names, hues)}


# ---------------------------------------------------------------- S4
def plot_genre_counts(genres):
    """S4: number of films in each genre (from load_movie_genres()).

    A film with several genres counts in each, so the bars add up to more than the number
    of films. Genres with fewer than SMALL_GROUP films are grey, as a reminder that
    conclusions about them rest on few films.
    """
    counts = genres["genre_name"].value_counts().sort_values().reset_index()
    counts.columns = ["genre", "films"]
    small, big = f"Fewer than {SMALL_GROUP} films", f"{SMALL_GROUP}+ films"
    counts["size"] = counts["films"].map(lambda n: small if n < SMALL_GROUP else big)
    n_films = genres["tmdb_id"].nunique()

    fig = px.bar(counts, x="films", y="genre", orientation="h", color="size", text="films",
                 color_discrete_map={big: MAIN_COLOR, small: SMALL_COLOR},
                 labels={"films": "Number of films", "genre": "", "size": ""},
                 title=f"Films per genre (n = {n_films:,} films; a film can have several genres)",
                 template=TEMPLATE, height=580)
    fig.update_traces(textposition="outside", texttemplate="%{text:,}")
    fig.update_xaxes(range=[0, counts["films"].max() * 1.12])
    return fig


def plot_top_genre_shares(genres, top_n=5, genre_list=None):
    """S4: share of each decade's films that belong to the top genres (one line per genre).

    Uses shares rather than counts because the 2020s cover only six years. The genres are
    the top_n by overall film count, or pass genre_list to choose them. Shares can add up
    to more than 100% because films have several genres.
    """
    if not genre_list:
        genre_list = genres["genre_name"].value_counts().head(top_n).index.tolist()
    per_decade = genres.groupby("decade")["tmdb_id"].nunique()          # films in each decade
    share = (genres[genres["genre_name"].isin(genre_list)]
             .groupby(["decade", "genre_name"])["tmdb_id"].nunique().reset_index(name="films"))
    share["decade_films"] = share["decade"].map(per_decade)
    share["share"] = share["films"] / share["decade_films"] * 100
    share["decade_label"] = _decade_label(share["decade"])
    change = genre_share_change(genres, genre_list)
    riser, faller = change["change"].idxmax(), change["change"].idxmin()
    if change.loc[riser, "change"] > 0 and change.loc[faller, "change"] < 0:
        headline = f"{riser} rose and {faller} fell"
    elif change.loc[riser, "change"] > 0:
        headline = f"{riser} rose the most"
    else:
        headline = f"{faller} fell the most"

    fig = px.line(share, x="decade_label", y="share", color="genre_name", markers=True,
                  category_orders={"genre_name": genre_list, "decade_label": sorted(share["decade_label"].unique())},
                  hover_data={"films": True, "decade_films": True, "share": ":.1f", "decade_label": False},
                  labels={"decade_label": "Release decade", "share": "% of the decade's films",
                          "genre_name": "Genre", "films": "Films in genre", "decade_films": "Films in decade"},
                  color_discrete_map=_genre_colors(genres["genre_name"].value_counts().index),  # fixed per genre
                  title=f"{headline}: genres' share of films by decade",
                  template=TEMPLATE, height=450)
    fig.update_yaxes(ticksuffix="%", rangemode="tozero")
    return fig


# ---------------------------------------------------------------- S5
def plot_mpaa_shares(movies):
    """S5: MPAA rating mix of each decade's films (stacked to 100%), with n under each bar.

    'TV' groups TV ratings (TV-MA, TV-14, ...). NC-17, other ratings and films OMDb had no
    rating for are merged into 'Other / unknown' (about 3% of films). The PG-13 rating
    only started in July 1984, which explains its small 1980s share.
    """
    df = movies.copy()
    df["decade_label"] = _decade_label(df["decade"])
    df["rating"] = df["rating_group"].replace(MPAA_MERGE)
    counts = df.groupby(["decade_label", "rating"]).size().reset_index(name="films")
    counts["share"] = counts["films"] / counts.groupby("decade_label")["films"].transform("sum") * 100
    n = df["decade_label"].value_counts().sort_index()
    mpaa = mpaa_share_change(movies)
    gainer = mpaa["change"].idxmax()

    fig = px.bar(counts, x="decade_label", y="share", color="rating",
                 category_orders={"rating": MPAA_ORDER}, color_discrete_map=MPAA_COLORS,
                 hover_data={"films": True, "share": ":.1f", "decade_label": False},
                 labels={"decade_label": "Release decade", "share": "% of the decade's films",
                         "rating": "MPAA rating", "films": "Films"},
                 title=f"{gainer} grew the most ({mpaa.loc[gainer, 'first']:.0%} to {mpaa.loc[gainer, 'last']:.0%}): "
                       f"MPAA rating mix by decade (n = {len(df):,} films)",
                 template=TEMPLATE, height=480)
    fig.update_yaxes(ticksuffix="%", range=[0, 100])
    fig.update_xaxes(ticktext=[f"{d}<br>n = {n[d]:,}" for d in n.index], tickvals=list(n.index))
    return fig


# ---------------------------------------------------------------- S6
def plot_language_counts(movies, top_n=10):
    """S6: number of films by original language, top_n languages, with full names.

    This describes the sample more than a trend: the most-voted films on TMDb are mostly
    English-language, so the English share is in the title. (The non-English share over
    time is on the dashboard's Over time slide.)
    """
    counts = movies["original_language"].value_counts()
    english = counts.get("en", 0) / counts.sum() * 100
    top = counts.head(top_n).sort_values().reset_index()
    top.columns = ["code", "films"]
    top["language"] = top["code"].map(_language_name)
    top["share"] = top["films"] / counts.sum() * 100

    fig = px.bar(top, x="films", y="language", orientation="h", text="films",
                 color_discrete_sequence=[MAIN_COLOR],
                 hover_data={"share": ":.1f", "code": True},
                 labels={"films": "Number of films", "language": "", "share": "% of films",
                         "code": "ISO code"},
                 title=f"{english:.0f}% of the films are in English (top {top_n} languages, n = {counts.sum():,})",
                 template=TEMPLATE, height=460)
    fig.update_traces(textposition="outside", texttemplate="%{text:,}")
    fig.update_xaxes(range=[0, top["films"].max() * 1.12])
    return fig


# ---------------------------------------------------------------- S7
def plot_runtime_by_genre(genres):
    """S7: runtime spread per genre (box plots sorted by median, longest on top; from load_movie_genres()).

    Boxes show the middle 50% of films and the line inside is the median. The axis stops at
    RUNTIME_RANGE so the boxes stay readable, which leaves a few epics off the chart.
    n per genre is in the axis labels.
    """
    df = genres.dropna(subset=["runtime_min"]).copy()
    df["film"] = _label(df)
    medians = df.groupby("genre_name")["runtime_min"].median().sort_values()
    order = medians.index.tolist()
    n = df["genre_name"].value_counts()

    fig = px.box(df, x="runtime_min", y="genre_name", category_orders={"genre_name": order[::-1]},
                 hover_name="film", color_discrete_sequence=[MAIN_COLOR],
                 labels={"runtime_min": "Runtime (minutes)", "genre_name": ""},
                 title=f"{order[-1]} and {order[-2]} run longest, {order[0]} shortest (runtime by genre)",
                 template=TEMPLATE, height=680)
    fig.update_yaxes(ticktext=[f"{g} (n = {n[g]:,})" for g in order], tickvals=order)
    fig.update_xaxes(range=RUNTIME_RANGE)
    return fig


# ---------------------------------------------------------------- numbers for the dashboard's takeaways
def genre_share_change(genres, genre_list=None, top_n=5):
    """Each genre's share of the first and last decade's films, and the change (shares as 0-1).
    Uses the top_n genres by film count unless genre_list is given."""
    if not genre_list:
        genre_list = genres["genre_name"].value_counts().head(top_n).index.tolist()
    per_decade = genres.groupby("decade")["tmdb_id"].nunique()
    first, last = per_decade.index.min(), per_decade.index.max()
    films = genres[genres["genre_name"].isin(genre_list)].groupby(["genre_name", "decade"])["tmdb_id"].nunique()
    share = films.unstack().div(per_decade, axis=1)
    out = pd.DataFrame({"first": share[first], "last": share[last]}).fillna(0)
    out["change"] = out["last"] - out["first"]
    out.attrs.update(first=int(first), last=int(last))
    return out


def mpaa_share_change(movies):
    """Each MPAA group's share of the first and last decade's films, and the change (shares as 0-1)."""
    df = movies.assign(rating=movies["rating_group"].replace(MPAA_MERGE))
    share = pd.crosstab(df["rating"], df["decade"], normalize="columns")
    first, last = share.columns.min(), share.columns.max()
    out = pd.DataFrame({"first": share[first], "last": share[last], "overall": df["rating"].value_counts(normalize=True)})
    out = out.fillna(0)
    out["change"] = out["last"] - out["first"]
    out.attrs.update(first=int(first), last=int(last))
    return out


def genres_content_facts(movies, genres):
    """The numbers behind the Genres & content takeaways."""
    shares = genre_share_change(genres)
    mpaa = mpaa_share_change(movies)
    runtime = genres.dropna(subset=["runtime_min"]).groupby("genre_name")["runtime_min"].median().sort_values()
    langs = movies["original_language"].value_counts(normalize=True)
    biggest = genres["genre_name"].value_counts().head(2).index.tolist()
    return dict(
        first=shares.attrs["first"], last=shares.attrs["last"], biggest=biggest,
        riser=(shares["change"].idxmax(), shares["change"].max(), shares["first"].loc[shares["change"].idxmax()],
               shares["last"].loc[shares["change"].idxmax()]),
        faller=(shares["change"].idxmin(), shares["change"].min(), shares["first"].loc[shares["change"].idxmin()],
                shares["last"].loc[shares["change"].idxmin()]),
        mpaa_gainer=(mpaa["change"].idxmax(), mpaa.loc[mpaa["change"].idxmax(), "first"],
                     mpaa.loc[mpaa["change"].idxmax(), "last"]),
        mpaa_loser=(mpaa["change"].idxmin(), mpaa.loc[mpaa["change"].idxmin(), "first"],
                    mpaa.loc[mpaa["change"].idxmin(), "last"]),
        mpaa_biggest=mpaa["overall"].idxmax(),
        tv_last=mpaa["last"].get("TV", 0),
        english=langs.get("en", 0),
        runtime_longest=list(runtime.index[::-1][:3]), runtime_longest_min=list(runtime.values[::-1][:3]),
        runtime_shortest=(runtime.index[0], runtime.iloc[0]),
    )


# ---------------------------------------------------------------- run as a script
def make_all_figures(movies, genres):
    """Every chart in this module, as {file name: figure}."""
    return {
        "s4_genre_counts": plot_genre_counts(genres),
        "s4_top_genre_shares": plot_top_genre_shares(genres),
        "s5_mpaa_shares": plot_mpaa_shares(movies),
        "s6_language_counts": plot_language_counts(movies),
        "s7_runtime_by_genre": plot_runtime_by_genre(genres),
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
        fig.write_html(path, include_plotlyjs="cdn")
        print(f"  saved {path}")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Save the genres and content charts as HTML.")
    parser.add_argument("--out", default=OUT_DIR, help=f"output folder (default: {OUT_DIR})")
    main(parser.parse_args().out)
