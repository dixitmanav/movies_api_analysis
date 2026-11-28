"""
movies_pipeline: builds and updates movies.db (today's trending and now-playing lists,
the most-voted movies of 1980-2025, and OMDb ratings).

    check_keys -> build_database -> clean_snapshots -> clean_omdb -> clean_movie_genre
               -> clean_movies -> quality_checks -> log_run

Runs only when triggered (ad hoc). To run it every day instead, change SCHEDULE below,
e.g. SCHEDULE = "0 9 * * *" runs at 9 AM Chicago time.
"""

from datetime import timedelta

import pendulum
from airflow import DAG
from airflow.operators.bash import BashOperator
from airflow.operators.python import PythonOperator
from airflow.utils.trigger_rule import TriggerRule

from pipeline_tasks import check_keys, finish_run, run_script

SCHEDULE = None   # None = only when triggered in the Airflow UI

with DAG(
    dag_id="movies_pipeline",
    description="TMDb lists + 1980-2025 history + OMDb ratings into movies.db",
    schedule=SCHEDULE,
    start_date=pendulum.datetime(2026, 11, 1, tz="America/Chicago"),
    catchup=False,
    max_active_runs=1,   # never two runs writing to movies.db at once
    default_args={"owner": "movies-team", "retries": 0},
    tags=["movies"],
    doc_md=__doc__,
) as dag:

    keys = PythonOperator(
        task_id="check_keys",
        python_callable=check_keys,
    )

    build = BashOperator(
        task_id="build_database",
        bash_command=run_script("build_database.py"),
        retries=1,                          # safe to rerun: no duplicates, picks up where it stopped
        retry_delay=timedelta(minutes=5),
        execution_timeout=timedelta(hours=2),   # the first run takes ~30 min
    )

    # cleaning, in this order: clean_movie_genre needs daily_snapshots_clean
    clean_snapshots = BashOperator(
        task_id="clean_snapshots",
        bash_command=run_script("clean_snapshots.py"),
    )

    clean_omdb = BashOperator(
        task_id="clean_omdb",
        bash_command=run_script("clean_omdb.py"),
    )

    clean_movie_genre = BashOperator(
        task_id="clean_movie_genre",
        bash_command=run_script("clean_movie_genre.py"),
    )

    clean_movies = BashOperator(
        task_id="clean_movies",
        bash_command=run_script("clean_movies.py"),
    )

    quality = BashOperator(
        task_id="quality_checks",
        bash_command=run_script("quality_checks.py"),
    )

    log = PythonOperator(
        task_id="log_run",
        python_callable=finish_run,
        trigger_rule=TriggerRule.ALL_DONE,  # log failed runs too
    )

    keys >> build >> clean_snapshots >> clean_omdb >> clean_movie_genre >> clean_movies >> quality >> log
