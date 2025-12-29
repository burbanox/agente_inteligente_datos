import psycopg2
import pandas as pd
from app.config import DB_HOST, DB_PORT, DB_NAME, DB_USER, DB_PASSWORD

def run_sql_query(query: str) -> pd.DataFrame:
    """
    Ejecuta una consulta SQL sobre la BD de ventas y devuelve un DataFrame.
    """
    conn = psycopg2.connect(
        host=DB_HOST,
        port=DB_PORT,
        dbname=DB_NAME,
        user=DB_USER,
        password=DB_PASSWORD,
    )
    try:
        df = pd.read_sql_query(query, conn)
    finally:
        conn.close()
    return df
