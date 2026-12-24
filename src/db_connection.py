"""NovaMart MySQL connection; never commit credentials."""
import os
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
DATABASE = "NovaMart_ETL_DB"

def connect_database(env_config=None, *, database=True):
    """env_config may be the shared database_env mapping or actual settings."""
    import mysql.connector
    from dotenv import load_dotenv
    load_dotenv(ROOT / ".env", override=False)
    defaults = {"host":"MYSQL_HOST", "port":"MYSQL_PORT", "database":"MYSQL_DATABASE",
                "user":"MYSQL_USER", "password":"MYSQL_PASSWORD"}
    values = {"host":"127.0.0.1","port":"3306","database":DATABASE}
    for k, var in defaults.items():
        v = (env_config or {}).get(k, var)
        values[k] = os.getenv(v, values.get(k)) if v == var else v
    if not values.get("user") or values["database"] != DATABASE:
        raise ValueError("Set MYSQL_USER and MYSQL_DATABASE=NovaMart_ETL_DB locally.")
    if values.get("password") is None:
        raise ValueError("Set MYSQL_PASSWORD locally (empty only if deliberately configured).")
    options = dict(host=values["host"],port=int(values["port"]),user=values["user"],
                   password=values["password"],connection_timeout=8,autocommit=False)
    if database: options["database"] = DATABASE
    try:
        return mysql.connector.connect(**options)
    except mysql.connector.Error as exc:
        raise RuntimeError(f"MySQL connection failed (error {exc.errno}); check service and local .env settings.") from None

def create_tables(connection):
    """Run reviewed local DDL; call before any data transaction."""
    cur = connection.cursor()
    try:
        for filename in ("create_database.sql","create_tables.sql","create_staging_tables.sql"):
            for statement in (ROOT/"sql"/filename).read_text().split(";"):
                if statement.strip(): cur.execute(statement)
        connection.commit()
    finally:
        cur.close()
