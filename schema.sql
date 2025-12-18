-- Movies table
CREATE TABLE IF NOT EXISTS movies (
  movie_id        INT PRIMARY KEY,
  title           VARCHAR(255) NOT NULL,
  release_year    INT,
  imdb_id         VARCHAR(20),
  omdb_title      VARCHAR(255),
  director        VARCHAR(255),
  actors          TEXT,
  plot            TEXT,
  language        VARCHAR(100),
  country         VARCHAR(100),
  awards          TEXT,
  runtime_minutes INT,
  imdb_rating     DECIMAL(3,1),
  imdb_votes      INT,
  box_office_usd  BIGINT,
  released_date   DATE,
  created_at      DATETIME DEFAULT CURRENT_TIMESTAMP,
  updated_at      DATETIME
);

CREATE TABLE IF NOT EXISTS genres (
  genre_id   INTEGER PRIMARY KEY AUTOINCREMENT,
  genre_name VARCHAR(100) NOT NULL UNIQUE
);

CREATE TABLE IF NOT EXISTS movie_genres (
  movie_id INT NOT NULL,
  genre_id INT NOT NULL,
  PRIMARY KEY (movie_id, genre_id),
  FOREIGN KEY (movie_id) REFERENCES movies(movie_id) ON DELETE CASCADE,
  FOREIGN KEY (genre_id) REFERENCES genres(genre_id) ON DELETE CASCADE
);

CREATE TABLE IF NOT EXISTS ratings (
  user_id   INT NOT NULL,
  movie_id  INT NOT NULL,
  rating    DECIMAL(2,1) NOT NULL,
  timestamp BIGINT NOT NULL,
  PRIMARY KEY (user_id, movie_id, timestamp),
  FOREIGN KEY (movie_id) REFERENCES movies(movie_id) ON DELETE CASCADE
);

-- Indexes
CREATE INDEX IF NOT EXISTS idx_ratings_movie ON ratings(movie_id);
CREATE INDEX IF NOT EXISTS idx_movies_year ON movies(release_year);
