# Movie Trends Pipeline

MLDS 400 (Topics in Data Engineering) final project, Northwestern University, Fall 2026.

A pipeline that pulls movies from **TMDb** (today's trending and now-playing lists, plus the most-voted movies of every year since 1980), adds critic and audience ratings from **OMDb**, cleans and checks the data, and stores it in a SQLite database. An Airflow DAG runs every step in order and logs each run, and a Streamlit dashboard presents what we found (see [Running the dashboard](#running-the-dashboard)).

## Data sources

| API | What we use it for | Limits |
| --- | --- | --- |
| [TMDb](https://www.themoviedb.org/) | Trending and now-playing movies, the most-voted movies of each year (1980–2025), movie details (genres, budget, revenue, popularity, IMDb ID) | Free for non-commercial use |
| [OMDb](https://www.omdbapi.com/) | IMDb and Metacritic ratings, US box office, MPAA rating, awards (Rotten Tomatoes is no longer returned, see Known issues) | Free key, 1,000 requests a day |

The two join on the IMDb ID.

*This product uses the TMDB API but is not endorsed or certified by TMDB.*

## Setup

### 1. Get your API keys (free)

- **TMDb:** make an account at [themoviedb.org](https://www.themoviedb.org/), then go to **Settings → API → Request an API key → Developer**. Copy the **API Key** (the 32-character one).
- **OMDb:** go to [omdbapi.com/apikey.aspx](https://www.omdbapi.com/apikey.aspx), choose **FREE**, and submit the form. The key arrives by email. Click the activation link in that email, or the key won't work.

### 2. Clone the repo

```bash
git clone https://github.com/dixitmanav/movies_api_analysis.git
cd movies_api_analysis
```

### 3. Add your keys

Copy the example file and paste your keys into the copy:

```bash
cp .env.example .env
```

`.env` should look like this (no quotes, no spaces):

```
TMDB_API_KEY=your_tmdb_key
OMDB_API_KEY=your_omdb_key
```

`.env` is listed in `.gitignore`, so your keys never get pushed to GitHub.

## Run the pipeline

There are two ways to run it. Both run the same scripts in `src/` and write to the same database, `data/movies.db`.

### Option A: Airflow (default)

Airflow runs every step in order, checks the data, and logs each run. The DAG runs **only when you trigger it**, so nothing calls the APIs unless you press the button.

| DAG | What it does |
|---|---|
| `movies_pipeline` | check_keys → build_database → clean_snapshots → clean_movies → quality_checks → log_run |

1. Install [Docker Desktop](https://www.docker.com/products/docker-desktop/) and open it.
2. From the repo folder, start Airflow:

    ```bash
    docker compose up --build -d   # first time takes a few minutes; -d runs it in the background
    ```

3. Open http://localhost:8080 (user `admin`, password `admin`), click `movies_pipeline`, and press the ▶ (Trigger) button. Watch the tasks in the **Grid** view; each turns green when it finishes.
4. When the run is done, stop Airflow:

    ```bash
    docker compose down
    ```

Without `-d`, the terminal shows Airflow's logs instead; press Ctrl+C to stop, then run `docker compose down`. Airflow's run history is kept between restarts.

- The first run takes about 30 minutes; later runs take a few minutes (see [How long it takes](#how-long-it-takes-to-fill-the-database)).
- Wait for a run to finish before triggering another, and don't run the scripts by hand while it's running. SQLite only allows one writer at a time.
- Inside Docker, dates use Chicago time (set in `docker-compose.yml`), so a late-evening run on the West Coast saves tomorrow's date.
- To run it every day automatically, set `SCHEDULE = "0 9 * * *"` in `airflow/dags/movies_pipeline.py`.

### Option B: Run the scripts by hand

Use this if you don't want Docker. You need Python 3.10, 3.11 or 3.12 (the pinned pandas version doesn't install on newer Python). With conda, for example:

```bash
conda create -n movies python=3.11
conda activate movies
pip install -r requirements.txt
```

Then, from the repo folder, run the same steps the DAG runs, in this order:

```bash
python src/build_database.py
python src/clean_snapshots.py
python src/clean_movies.py
python src/quality_checks.py
python src/log_run.py
```

For a quick run that skips the history step, use `python src/build_database.py --skip-history`. You also need this setup for the dashboard or for querying `data/movies.db` from Python, even if you run the pipeline with Airflow.

## Running the dashboard

The dashboard (`src/app.py`) is an interactive Streamlit presentation of our findings, one slide per topic. It needs the Option B Python setup above (Python 3.10–3.12), even if you ran the pipeline with Airflow, and a `data/movies.db` that the pipeline has built and cleaned. From the repo folder:

```bash
pip install -r requirements.txt   # includes Streamlit
streamlit run src/app.py
```

It opens in your browser. Move through the slides with the sidebar or the Prev / Next buttons, and turn on **Presenter notes** in the sidebar for talking points. To stop it, press Ctrl+C in the terminal.

The dashboard only reads the clean tables, so it always shows the latest pipeline run: the trending slide uses the most recent trending list, and every number in the takeaways is recomputed from the database. Rerun the pipeline and reload the page to update it. If you change a `plot_*.py` file while it's running, stop and restart Streamlit so it picks up the change.

| Slide | What it shows | Chart functions |
| --- | --- | --- |
| Opening | The title, what the project covers, and the team | |
| The data | The two datasets and how much they overlap, what each API provides, how complete each field is, and why worldwide box office starts in 2000 | `plot_overview.py` |
| How films changed | Runtime, IMDb rating, Metascore and non-English share by year, for any genre | `plot_overview.py` |
| Genres & content | Genres, MPAA ratings, languages and runtime by genre | `plot_genres_content.py` |
| Critics & awards | Critics vs. audiences, where they disagree, Oscars by genre | `plot_critics_audiences.py` |
| Box office | Budget vs. box office, what predicts it, blockbusters, return on investment, budgets over time, US share and release months | `plot_box_office.py` |
| What's trending | Today's trending list: headline numbers, genres vs. 1980–2025 films, top 10, and a search for any film | `plot_trending.py` |
| Takeaways | A recap of each section | all of the above |
| Look up a movie | Any film's ratings, budget, box office, and whether it's trending or in theaters today | `plot_overview.py` |

## What each step does

**`build_database.py`** pulls both APIs into `data/movies.db`. Each run does four things:

1. **Today's lists:** the top 100 trending and top 100 now-playing movies go into `daily_snapshots`.
2. **History:** the 125 most-voted movies of each year from 1980 to 2025 (at least 100 votes), about 5,750 movies. The settings (`START_YEAR`, `END_YEAR`, `MOVIES_PER_YEAR`, `MIN_VOTES`) are at the top of the script.
3. **Movie details** from TMDb for any movie not saved yet.
4. **OMDb ratings,** up to 1,000 calls a day (the free limit): today's list movies first, then the rest in random order so gaps are spread across all years. Leftover calls refresh old ratings.

**`clean_snapshots.py`** rebuilds `daily_snapshots_clean` from `daily_snapshots` (the daily lists).

**`clean_movies.py`** rebuilds `movies_clean` and `movie_genres_clean` from `movies`, `omdb_ratings` and the genre tables. The cleaning scripts only read the raw tables and rebuild the clean ones, so the same raw data always gives the same clean tables.

**`quality_checks.py`** checks the tables exist, nothing is corrupted, IDs link up, ratings are between 0 and 10, today's snapshot exists, each clean table has a row for every raw row (and `movies_clean` one row per movie), and the movie count never drops. It prints PASS / FAIL for each check; any failure turns the Airflow run red.

**`log_run.py`** writes one row per run to the `pipeline_runs` table: start and end time, duration, row counts, what was added since the last run, and which tasks failed. In Airflow it runs even when an earlier step fails, so failed runs are logged too.

```sql
SELECT dag_id, status, duration_sec, new_movies, new_snapshots, new_omdb_ratings
FROM pipeline_runs ORDER BY finished_at DESC;
```

In Airflow, `check_keys` runs first and fails right away if an API key is missing from `.env`.

Every step is safe to rerun: movies already saved are skipped, progress is saved as it goes, and running twice in one day doesn't duplicate anything. `data/movies.db` is in `.gitignore`, so each user builds their own. If you have a `movies.db` from before the scripts moved into `src/`, move it into `data/` so it keeps being used.

## The database

**Raw tables**, filled by `build_database.py`:

| Table | One row per | What's in it |
| --- | --- | --- |
| `movies` | movie | title, release date, runtime, budget, revenue, IMDb ID |
| `genres` | genre | genre name |
| `movie_genres` | movie + genre | links movies to their genres |
| `daily_snapshots` | movie + list + day | rank, popularity and votes on that day's trending / now-playing list |
| `omdb_ratings` | movie | IMDb rating and votes, Rotten Tomatoes, Metascore, US box office |

**Clean tables.** Use these for analysis instead of the raw tables:

| Table | One row per | Use it for |
| --- | --- | --- |
| `movies_clean` | movie (about 6,000) | anything about movies: ratings, money, trends over the years |
| `movie_genres_clean` | movie + genre (a movie with 3 genres has 3 rows) | genre analysis; join to `movies_clean` on `tmdb_id` |
| `daily_snapshots_clean` | movie + list + day | what's trending or in theaters right now |

**`movies_clean`** combines `movies`, `omdb_ratings` and genres, with invalid values removed and extra columns for analysis:

| Column | What it is |
| --- | --- |
| `year`, `decade` | from the release date |
| `genres` | all of a movie's genres in one text column, e.g. `Drama, Crime` |
| `rating_group` | MPAA rating grouped into G, PG, PG-13, R, NC-17, Not Rated, TV, Other, Unknown |
| `roi` | worldwide revenue / budget (2.0 = earned twice its budget) |
| `us_share` | US box office / worldwide revenue (blank when the revenue figure is US-only) |
| `oscar_wins`, `award_wins`, `award_nominations` | counts from OMDb's awards text (no awards listed = 0) |
| `oscar_nominated` | 1 if the awards text mentions an Oscar (won or nominated) |
| `in_history` | 1 if released 1980-2025: the even 125-movies-per-year sample. Use this for analysis over time. |
| `is_short` | 1 if under 40 minutes (short films, not features) |
| `revenue_is_us_only` | 1 if the "worldwide" revenue is really the US total (US box office is at least 99% of it). Common before 2000. |
| `on_daily_lists` | 1 if the movie appeared on a trending or now-playing list |
| `was_trending` | 1 if the movie appeared on a trending list |

The flags are stored as 1 / 0 (SQLite has no True / False). For most analysis, start from:

```sql
SELECT * FROM movies_clean WHERE in_history = 1 AND is_short = 0;
```

**`movie_genres_clean`** has `tmdb_id`, `title`, `genre_id` and `genre_name`. For example, movies per genre over the years:

```sql
SELECT g.genre_name, m.decade, COUNT(*) AS movies
FROM movie_genres_clean g
JOIN movies_clean m ON g.tmdb_id = m.tmdb_id
WHERE m.in_history = 1 AND m.is_short = 0
GROUP BY g.genre_name, m.decade;
```

**Cleaning decisions** (details in the `clean_movies.py` docstring):

- Invalid values become blank: budgets or revenues under $1,000 (placeholders), revenue under 0.1% of budget (streaming / TV films whose box office wasn't tracked), and revenue lower than US box office (impossible, since worldwide includes the US).
- Missing ratings and money are left blank, not filled in. They're mostly missing for less-known and non-English films, so filling them in would invent data.
- Rotten Tomatoes is dropped (99% blank, see Known issues). Use Metascore for critic scores.
- Outliers are real films and are kept. Chart budget, revenue and `roi` on log scales and use medians, since a few films (e.g. a $15,000 film earning $194M) are extreme.
- Money is in nominal US dollars (not adjusted for inflation). Our data was collected starting Nov 22, 2026.

## How long it takes to fill the database

With one TMDb key and one OMDb key:

| Run | What happens | Time |
| --- | --- | --- |
| Day 1 | Saves today's lists and all ~5,900 movies from TMDb (no daily limit), then rates ~1,000 on OMDb | ~30 min |
| Days 2–6 | Today's lists, a quick check for new movies, ~1,000 more OMDb ratings | ~2–5 min |

After about 6 daily runs, every movie has been checked on OMDb. Two things won't match our database exactly: trending and now-playing lists can only be pulled for the day you run the script, so your snapshots start on your first run, and counts drift a little because TMDb votes and IMDb ratings keep changing.

## Known issues

- **Rotten Tomatoes scores:** since 2026-11-23, OMDb no longer returns Rotten Tomatoes scores, even for well-known movies (confirmed on two keys on 2026-11-23 and 2026-11-24, including one that returned them on 2026-11-22; `tomatoes=true` returns `N/A` too). IMDb and Metacritic still come through. Movies looked up earlier keep their scores. For critic vs. audience comparisons, use Metascore vs. IMDb rating.

## Repo layout

```
movies_api_analysis/
├── src/                     # the pipeline scripts (in the order they run), then the dashboard
│   ├── build_database.py    # pulls both APIs into data/movies.db (today's lists + 1980-2025 history)
│   ├── clean_snapshots.py   # builds daily_snapshots_clean from daily_snapshots
│   ├── clean_movies.py      # builds movies_clean and movie_genres_clean for analysis
│   ├── quality_checks.py    # data checks, run after the cleaning scripts
│   ├── log_run.py           # logs each run to the pipeline_runs table
│   ├── load_clean_data.py   # loads the clean tables into pandas for the charts and the dashboard
│   ├── plot_overview.py     # charts: data completeness, how films changed, single-film lookup
│   ├── plot_genres_content.py   # charts: genres, MPAA ratings, languages, runtime by genre
│   ├── plot_critics_audiences.py   # charts: critics vs. audiences, biggest disagreements, Oscars by genre
│   ├── plot_box_office.py   # charts: budget vs. box office, what predicts it, blockbusters, ROI, US share, release months
│   ├── plot_trending.py     # charts: today's trending list, genres vs. history, top 10, film search
│   └── app.py               # Streamlit dashboard presenting the findings, one slide per topic
├── data/
│   └── movies.db            # the SQLite database, created by build_database.py (not committed)
├── airflow/
│   ├── dags/                # the movies_pipeline DAG and its helper functions
│   ├── Dockerfile           # Airflow 2.9.3 image with our packages
│   └── requirements.txt     # pinned packages for the Airflow image
├── docker-compose.yml       # runs Airflow (Option A)
├── requirements.txt         # pinned packages for running the scripts yourself (Option B) and the dashboard
├── .env.example             # template for your API keys
├── .env                     # your real keys (not committed)
├── .gitignore
└── README.md
```

## Team

- Manav Dixit
- Shivani Kedila
- Ayush Tharval
- Mehwish Ahmed
- Reeja Kurian
