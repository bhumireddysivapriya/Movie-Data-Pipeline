SELECT
  m.title,
  ROUND(AVG(r.rating), 3) AS avg_rating,
  COUNT(*) AS num_ratings
FROM ratings r
JOIN movies m ON m.movie_id = r.movie_id
GROUP BY m.movie_id, m.title
HAVING COUNT(*) >= 5  -- optional: reduce noise from very few ratings
ORDER BY avg_rating DESC, num_ratings DESC
LIMIT 1;

SELECT
  g.genre_name,
  ROUND(AVG(r.rating), 3) AS avg_rating,
  COUNT(*) AS num_ratings
FROM ratings r
JOIN movie_genres mg ON mg.movie_id = r.movie_id
JOIN genres g ON g.genre_id = mg.genre_id
GROUP BY g.genre_name
HAVING COUNT(*) >= 50  -- optional threshold
ORDER BY avg_rating DESC, num_ratings DESC
LIMIT 5;


SELECT
  director,
  COUNT(*) AS movie_count
FROM movies
WHERE director IS NOT NULL AND director <> 'N/A'
GROUP BY director
ORDER BY movie_count DESC
LIMIT 1;


SELECT
  m.release_year,
  ROUND(AVG(r.rating), 3) AS avg_rating,
  COUNT(*) AS num_ratings
FROM ratings r
JOIN movies m ON m.movie_id = r.movie_id
WHERE m.release_year IS NOT NULL
GROUP BY m.release_year
ORDER BY m.release_year;

