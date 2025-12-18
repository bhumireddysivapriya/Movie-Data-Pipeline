# etl.py (skeleton)
import os
import re
import time
import json
import logging
from datetime import datetime, timezone

import pandas as pd
import requests
from sqlalchemy import create_engine, text
from dotenv import load_dotenv

load_dotenv()

DB_URL = os.getenv("DB_URL", "sqlite:///movies.db")
OMDB_API_KEY = os.getenv("OMDB_API_KEY")

MOVIES_CSV = "data/movies.csv"
RATINGS_CSV = "data/ratings.csv"

logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(message)s")

def parse_title_year(raw_title: str):
    # MovieLens format usually: "Toy Story (1995)"
    m = re.match(r"^(.*)\s+\((\d{4})\)\s*$", raw_title)
    if m:
        return m.group(1).strip(), int(m.group(2))
    return raw_title.strip(), None

def to_int_or_none(x):
    try:
        return int(x)
    except Exception:
        return None

def parse_box_office_usd(box_office: str):
    # Example: "$373,554,033"
    if not box_office or box_office == "N/A":
        return None
    digits = re.sub(r"[^\d]", "", box_office)
    return int(digits) if digits else None

def parse_runtime_minutes(runtime: str):
    # Example: "81 min"
    if not runtime or runtime == "N/A":
        return None
    digits = re.sub(r"[^\d]", "", runtime)
    return int(digits) if digits else None

def fetch_omdb(title: str, year, cache: dict):
    key = f"{title}::{year or ''}"
    if key in cache:
        return cache[key]

    if not OMDB_API_KEY:
        raise RuntimeError("Missing OMDB_API_KEY in environment (.env).")

    params = {"apikey": OMDB_API_KEY, "t": title}
    if year:
        params["y"] = year

    try:
        resp = requests.get("http://www.omdbapi.com/", params=params, timeout=15)
        data = resp.json()
    except Exception as e:
        logging.warning("OMDb call failed for %s (%s): %s", title, year, e)
        data = {"Response": "False"}

    cache[key] = data
    time.sleep(0.15)  # be polite to API
    return data

def upsert_movies(conn, movies_df: pd.DataFrame):
    # SQLite-friendly UPSERT (Postgres uses ON CONFLICT too)
    sql = """
    INSERT INTO movies (
        movie_id, title, release_year, omdb_title, director, actors, plot,
        language, country, awards, runtime_minutes, imdb_rating, imdb_votes,
        box_office_usd, released_date, updated_at
    ) VALUES (
        :movie_id, :title, :release_year, :omdb_title, :director, :actors, :plot,
        :language, :country, :awards, :runtime_minutes, :imdb_rating, :imdb_votes,
        :box_office_usd, :released_date, :updated_at
    )
    ON CONFLICT(movie_id) DO UPDATE SET
        title=excluded.title,
        release_year=excluded.release_year,
        omdb_title=excluded.omdb_title,
        director=excluded.director,
        actors=excluded.actors,
        plot=excluded.plot,
        language=excluded.language,
        country=excluded.country,
        awards=excluded.awards,
        runtime_minutes=excluded.runtime_minutes,
        imdb_rating=excluded.imdb_rating,
        imdb_votes=excluded.imdb_votes,
        box_office_usd=excluded.box_office_usd,
        released_date=excluded.released_date,
        updated_at=excluded.updated_at
    """
    conn.execute(text(sql), movies_df.to_dict(orient="records"))

def load_genres_and_bridge(conn, movie_genres_rows):
    # 1) Insert genres (dedupe by UNIQUE)
    conn.execute(
        text("INSERT OR IGNORE INTO genres(genre_name) VALUES (:genre_name)"),
        [{"genre_name": r["genre_name"]} for r in movie_genres_rows]
    )

    # 2) Map genre_name -> genre_id
    rows = conn.execute(text("SELECT genre_id, genre_name FROM genres")).fetchall()
    genre_map = {genre_name: genre_id for genre_id, genre_name in rows}

    # 3) Insert bridge table
    bridge = [
        {"movie_id": r["movie_id"], "genre_id": genre_map[r["genre_name"]]}
        for r in movie_genres_rows
        if r["genre_name"] in genre_map
    ]
    conn.execute(
        text("INSERT OR IGNORE INTO movie_genres(movie_id, genre_id) VALUES (:movie_id, :genre_id)"),
        bridge
    )

def load_ratings(conn, ratings_df: pd.DataFrame):
    conn.execute(
        text("INSERT OR IGNORE INTO ratings(user_id, movie_id, rating, timestamp) VALUES (:user_id, :movie_id, :rating, :timestamp)"),
        ratings_df.to_dict(orient="records")
    )

def main():
    engine = create_engine(DB_URL)

    # 1) Create schema
    with engine.begin() as conn:
        schema_sql = open("schema.sql", "r", encoding="utf-8").read()
        # Split by semicolon and execute each statement individually for SQLite compatibility
        statements = [stmt.strip() for stmt in schema_sql.split(";") if stmt.strip()]
        for statement in statements:
            conn.exec_driver_sql(statement)

    # 2) Extract CSVs
    movies = pd.read_csv(MOVIES_CSV)
    ratings = pd.read_csv(RATINGS_CSV)

    # 3) Transform + enrich movies
    cache_file = "omdb_cache.json"
    cache = json.load(open(cache_file, "r", encoding="utf-8")) if os.path.exists(cache_file) else {}

    enriched_rows = []
    movie_genres_rows = []

    for row in movies.itertuples(index=False):
        movie_id = int(row.movieId)
        raw_title = str(row.title)
        title, year = parse_title_year(raw_title)
        print(title)

        omdb = fetch_omdb(title, year, cache)

        # Prepare movie record
        record = {
            "movie_id": movie_id,
            "title": raw_title,
            "release_year": year,
            "omdb_title": None,
            "director": None,
            "actors": None,
            "plot": None,
            "language": None,
            "country": None,
            "awards": None,
            "runtime_minutes": None,
            "imdb_rating": None,
            "imdb_votes": None,
            "box_office_usd": None,
            "released_date": None,
            "updated_at": datetime.now(timezone.utc).isoformat(timespec="seconds")
        }

        if omdb.get("Response") == "True":
            record.update({
                "omdb_title": omdb.get("Title"),
                "director": omdb.get("Director"),
                "actors": omdb.get("Actors"),
                "plot": omdb.get("Plot"),
                "language": omdb.get("Language"),
                "country": omdb.get("Country"),
                "awards": omdb.get("Awards"),
                "runtime_minutes": parse_runtime_minutes(omdb.get("Runtime")),
                "imdb_rating": float(omdb["imdbRating"]) if omdb.get("imdbRating") not in (None, "N/A") else None,
                "imdb_votes": to_int_or_none(re.sub(r"[^\d]", "", omdb.get("imdbVotes", ""))),
                "box_office_usd": parse_box_office_usd(omdb.get("BoxOffice")),
                "released_date": omdb.get("Released") if omdb.get("Released") not in (None, "N/A") else None,
            })

        enriched_rows.append(record)

        # Normalize genres
        if pd.notna(row.genres):
            for g in str(row.genres).split("|"):
                g = g.strip()
                if g and g != "(no genres listed)":
                    movie_genres_rows.append({"movie_id": movie_id, "genre_name": g})

    json.dump(cache, open(cache_file, "w", encoding="utf-8"), indent=2)

    # 4) Transform ratings
    ratings_df = ratings.rename(columns={"userId": "user_id", "movieId": "movie_id"})
    ratings_df["user_id"] = ratings_df["user_id"].astype(int)
    ratings_df["movie_id"] = ratings_df["movie_id"].astype(int)
    ratings_df["rating"] = ratings_df["rating"].astype(float)
    ratings_df["timestamp"] = ratings_df["timestamp"].astype(int)

    # 5) Load (idempotent)
    with engine.begin() as conn:
        upsert_movies(conn, pd.DataFrame(enriched_rows))
        load_genres_and_bridge(conn, movie_genres_rows)
        load_ratings(conn, ratings_df)

    logging.info("ETL completed successfully.")

if __name__ == "__main__":
    main()

