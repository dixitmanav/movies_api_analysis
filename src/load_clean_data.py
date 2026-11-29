"""
load_clean_data.py

Loads the clean tables from data/movies.db into pandas DataFrames, with the right
types and the default filters, so every chart and the dashboard start from the same data.

Use it from a notebook or another script in src/:
    from load_clean_data import load_movies, load_movie_genres, load_snapshots

    movies = load_movies()          # one row per movie: 1980-2025 feature films
    genres = load_movie_genres()    # one row per movie + genre, with the movie's columns
    snapshots = load_snapshots()    # one row per movie + list + day

Or run it to see what's in each table:
    python src/load_clean_data.py

Default sample: movies released 1980-2025 (in_history) that are feature films, not
shorts (is_short). Pass history_only=False or include_shorts=True to change that.

Run build_database.py and the cleaning scripts first, so the clean tables exist.
"""

import sqlite3
from pathlib import Path

import pandas as pd

DB_PATH = Path(__file__).resolve().parent.parent / "data" / "movies.db"   # repo/data/movies.db

FLAGS = ["in_history", "is_short", "revenue_is_us_only", "on_daily_lists",
         "was_trending", "oscar_nominated"]   # stored as 1 / 0 in SQLite


def read_table(query, parse_dates=None):
    """Run a query on data/movies.db and return the result as a DataFrame."""
    if not DB_PATH.exists():
        raise FileNotFoundError(f"{DB_PATH} not found. Put the shared movies.db in the data/ folder.")
    with sqlite3.connect(DB_PATH) as conn:
        return pd.read_sql_query(query, conn, parse_dates=parse_dates)


def load_movies(history_only=True, include_shorts=False):
    """movies_clean: one row per movie, flags as True / False, years as whole numbers."""
    df = read_table("SELECT * FROM movies_clean", parse_dates=["release_date"])
    for flag in FLAGS:
        df[flag] = df[flag].astype(bool)
    df["year"] = df["year"].astype("Int64")       # Int64 allows blanks (one movie has no date)
    df["decade"] = df["decade"].astype("Int64")

    if history_only:
        df = df[df["in_history"]]
    if not include_shorts:
        df = df[~df["is_short"]]
    return df.reset_index(drop=True)


def load_movie_genres(history_only=True, include_shorts=False):
    """movie_genres_clean joined to the movie columns: one row per movie + genre.

    A movie with 3 genres appears 3 times, so use it for per-genre charts
    (e.g. median roi by genre), not for totals across all movies.
    """
    links = read_table("SELECT tmdb_id, genre_id, genre_name FROM movie_genres_clean")
    movies = load_movies(history_only, include_shorts)
    return links.merge(movies, on="tmdb_id", how="inner")   # inner: keeps only movies in the sample


def load_snapshots():
    """daily_snapshots_clean: one row per movie + list (trending / now_playing) + day."""
    return read_table("SELECT * FROM daily_snapshots_clean",
                      parse_dates=["snapshot_date", "release_date"])


def main():
    movies = load_movies()
    genres = load_movie_genres()
    snapshots = load_snapshots()

    print(f"database: {DB_PATH}")
    print(f"\nmovies (1980-2025, feature films): {len(movies)}")
    print(f"  with Metascore + IMDb rating: {int(movies[['metascore', 'imdb_rating']].notna().all(axis=1).sum())}")
    print(f"  with roi (budget + revenue):  {int(movies['roi'].notna().sum())}")
    print(f"  with us_share:                {int(movies['us_share'].notna().sum())}")
    print(f"\nmovie + genre rows: {len(genres)} ({genres['genre_name'].nunique()} genres)")
    print(f"\nsnapshot rows: {len(snapshots)} over {snapshots['snapshot_date'].nunique()} days "
          f"({snapshots['snapshot_date'].min():%Y-%m-%d} to {snapshots['snapshot_date'].max():%Y-%m-%d})")


if __name__ == "__main__":
    main()
