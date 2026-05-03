from fastapi import APIRouter, HTTPException
from athena import run_query

router = APIRouter(prefix="/api/analytics", tags=["Analytics"])


@router.get(
    "/top-books-by-category",
    summary="Libros mas solicitados por categoria",
)
def top_books_by_category(limit: int = 10):
    sql = f"""
        SELECT
            c.name          AS category,
            b.title         AS book_title,
            b.author        AS author,
            COUNT(s._id)    AS total_requests
        FROM ms2_books        b
        JOIN ms2_categories   c ON b.category_id = c.id
        JOIN ms3_solicitudes  s ON s.book_id = CAST(b.id AS VARCHAR)
        GROUP BY c.name, b.title, b.author
        ORDER BY total_requests DESC
        LIMIT {limit}
    """
    try:
        return run_query(sql)
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@router.get(
    "/top-users-by-transactions",
    summary="Usuarios con mas transacciones completadas",
)
def top_users_by_transactions(limit: int = 10):
    sql = f"""
        SELECT
            u.id            AS user_id,
            u.name          AS user_name,
            u.email         AS email,
            COUNT(t.id)     AS total_transactions
        FROM ms1_users        u
        JOIN ms2_transactions t
          ON t.buyer_id  = CAST(u.id AS VARCHAR)
          OR t.seller_id = CAST(u.id AS VARCHAR)
        GROUP BY u.id, u.name, u.email
        ORDER BY total_transactions DESC
        LIMIT {limit}
    """
    try:
        return run_query(sql)
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@router.get(
    "/price-distribution-by-category",
    summary="Distribucion de precios por categoria",
)
def price_distribution_by_category():
    sql = """
          SELECT
              c.name                          AS category,
              COUNT(b.id)                     AS total_books,
              AVG(CAST(b.price AS DOUBLE))    AS avg_price,
              MIN(CAST(b.price AS DOUBLE))    AS min_price,
              MAX(CAST(b.price AS DOUBLE))    AS max_price
          FROM ms2_books      b
                   JOIN ms2_categories c ON b.category_id = c.id
          WHERE b.price IS NOT NULL
            AND b.price != ''
          AND b.active = 'true'
          GROUP BY c.name
          ORDER BY avg_price DESC \
          """
    try:
        return run_query(sql)
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@router.get(
    "/avg-rating-by-zone",
    summary="Rating promedio de usuarios por zona",
)
def avg_rating_by_zone():
    sql = """
          SELECT
              z.name                          AS zone,
            COUNT(r._id)                    AS total_reviews,
            AVG(CAST(r.rating AS DOUBLE))   AS avg_rating
          FROM ms1_users   u
              JOIN ms1_zones   z ON u.zone_id = CAST(z.id AS VARCHAR)
              JOIN ms3_reviews r ON r.target_user_id = CAST(u.id AS VARCHAR)
          GROUP BY z.name
          ORDER BY avg_rating DESC \
          """
    try:
        return run_query(sql)
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@router.get(
    "/active-listings",
    summary="Vista: libros activos con detalle",
)
def active_listings(limit: int = 50):
    sql = f"SELECT * FROM v_active_listings ORDER BY created_at DESC LIMIT {limit}"
    try:
        return run_query(sql)
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@router.get(
    "/user-activity",
    summary="Vista: actividad por usuario",
)
def user_activity(limit: int = 50):
    sql = f"SELECT * FROM v_user_activity ORDER BY total_transactions DESC LIMIT {limit}"
    try:
        return run_query(sql)
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))