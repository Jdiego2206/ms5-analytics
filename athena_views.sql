-- Ejecutar estas queries en la consola de AWS Athena
-- Base de datos: readme_analytics

CREATE OR REPLACE VIEW v_active_listings AS
SELECT
    b.id            AS book_id,
    b.title         AS title,
    b.author        AS author,
    c.name          AS category,
    b.price         AS price,
    u.name          AS seller_name,
    u.email         AS seller_email,
    z.name          AS seller_zone,
    b.created_at    AS created_at
FROM ms2_books      b
         JOIN ms2_categories c ON b.category_id = c.id
         JOIN ms1_users      u ON b.user_id = CAST(u.id AS VARCHAR)
         LEFT JOIN ms1_zones z ON u.zone_id = CAST(z.id AS VARCHAR)
WHERE b.available = 'true'
  AND b.active    = 'true';


CREATE OR REPLACE VIEW v_user_activity AS
SELECT
    u.id                        AS user_id,
    u.name                      AS user_name,
    u.email                     AS email,
    z.name                      AS zone,
    COUNT(DISTINCT b.id)        AS books_published,
    COUNT(DISTINCT t.id)        AS total_transactions,
    COUNT(DISTINCT r._id)       AS total_reviews_received,
    AVG(CAST(r.rating AS DOUBLE)) AS avg_rating
FROM ms1_users u
    LEFT JOIN ms1_zones        z ON u.zone_id      = CAST(z.id AS VARCHAR)
    LEFT JOIN ms2_books        b ON b.user_id      = CAST(u.id AS VARCHAR)
    LEFT JOIN ms2_transactions t
    ON t.buyer_id  = CAST(u.id AS VARCHAR)
    OR t.seller_id = CAST(u.id AS VARCHAR)
    LEFT JOIN ms3_reviews      r ON r.target_user_id = CAST(u.id AS VARCHAR)
GROUP BY u.id, u.name, u.email, z.name;