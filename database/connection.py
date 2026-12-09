"""
Database Connection Manager
Provides thread-safe connection management and query execution.
Supports:
  - TiDB Cloud / MySQL 8+ over TLS (via PyMySQL) when DB_CONNECTION=mysql
  - SQLite (zero-dependency local fallback) when DB_CONNECTION=sqlite
"""
from datetime import date, datetime
from decimal import Decimal
import os
import re
import sqlite3
import ssl
import threading
from typing import Any, Dict, List, Optional, Tuple

BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DB_PATH = os.path.join(BASE_DIR, "database", "alumni.sqlite")

_ISO_TS_RE = re.compile(
    r"^(\d{4}-\d{2}-\d{2})T(\d{2}:\d{2}:\d{2})(?:\.\d+)?(?:Z|[+-]\d{2}:\d{2})?$"
)


def parse_env() -> Dict[str, str]:
    """Reads .env file and overlays real os.environ (environment variables win)."""
    env: Dict[str, str] = {}
    env_file = os.path.join(BASE_DIR, ".env")
    if os.path.exists(env_file):
        try:
            with open(env_file, "r", encoding="utf-8") as f:
                for line in f:
                    line = line.strip()
                    if line and not line.startswith("#") and "=" in line:
                        k, v = line.split("=", 1)
                        env[k.strip()] = v.strip().strip('"').strip("'")
        except Exception:
            pass
    # Real environment variables (e.g. Render.com env vars) take precedence
    for k, v in os.environ.items():
        if k.startswith(("DB_", "TIDB_", "MYSQL_", "APP_", "PORT")):
            env[k] = v
    return env


def _translate_placeholders_to_mysql(query: str) -> str:
    """Safely converts SQLite '?' parameter placeholders to PyMySQL '%s' outside string literals."""
    out = []
    in_single = False
    in_double = False
    i = 0
    n = len(query)
    while i < n:
        ch = query[i]
        if ch == "'" and not in_double:
            in_single = not in_single
            out.append(ch)
        elif ch == '"' and not in_single:
            in_double = not in_double
            out.append(ch)
        elif ch == "?" and not in_single and not in_double:
            out.append("%s")
        elif ch == "%" and not in_single and not in_double:
            # Escape literal % (e.g. LIKE '%foo%') for PyMySQL formatting
            out.append("%%")
        else:
            out.append(ch)
        i += 1
    return "".join(out)


def _normalize_mysql_params(params: Tuple) -> Tuple:
    """Converts ISO-8601 UTC strings ('...T...+00:00') to MySQL 'YYYY-MM-DD HH:MM:SS'."""
    if not params:
        return params
    normalized = []
    for p in params:
        if isinstance(p, str):
            m = _ISO_TS_RE.match(p.strip())
            if m:
                normalized.append(f"{m.group(1)} {m.group(2)}")
                continue
        normalized.append(p)
    return tuple(normalized)


def _serialize_row(row: Optional[Dict[str, Any]]) -> Optional[Dict[str, Any]]:
    """Converts datetime/date/Decimal values from MySQL into JSON-safe Python primitives."""
    if row is None:
        return None
    clean: Dict[str, Any] = {}
    for k, v in dict(row).items():
        if isinstance(v, datetime):
            clean[k] = v.strftime("%Y-%m-%d %H:%M:%S")
        elif isinstance(v, date):
            clean[k] = v.isoformat()
        elif isinstance(v, Decimal):
            clean[k] = float(v)
        elif isinstance(v, (bytes, bytearray)):
            clean[k] = v.decode("utf-8", errors="ignore")
        else:
            clean[k] = v
    return clean


class Database:
    """Thread-safe Database Connection & Query Executor supporting TiDB Cloud MySQL and SQLite."""
    _local = threading.local()

    @classmethod
    def get_db_config(cls) -> Dict[str, Any]:
        env = parse_env()
        driver = (env.get("DB_CONNECTION") or "sqlite").strip().lower()
        host = (env.get("DB_HOST") or env.get("TIDB_HOST") or "").strip()
        port_raw = (env.get("DB_PORT") or env.get("TIDB_PORT") or "4000").strip()
        try:
            port = int(port_raw)
        except ValueError:
            port = 4000
        database = (env.get("DB_DATABASE") or env.get("DB_NAME") or "alumni_db").strip()
        username = (env.get("DB_USERNAME") or env.get("DB_USER") or "root").strip()
        password = (env.get("DB_PASSWORD") or "").strip()
        ssl_raw = (env.get("DB_SSL") or ("true" if "tidbcloud.com" in host else "false")).strip().lower()
        use_ssl = ssl_raw in ("1", "true", "yes", "on", "required")
        return {
            "driver": "mysql" if driver in ("mysql", "tidb", "mariadb") and bool(host) else "sqlite",
            "host": host,
            "port": port,
            "database": database,
            "username": username,
            "password": password,
            "use_ssl": use_ssl,
        }

    @classmethod
    def is_mysql(cls) -> bool:
        return cls.get_db_config()["driver"] == "mysql"

    @classmethod
    def _build_ssl_context(cls) -> ssl.SSLContext:
        try:
            import certifi
            ctx = ssl.create_default_context(cafile=certifi.where())
        except Exception:
            ctx = ssl.create_default_context()
        ctx.check_hostname = True
        ctx.verify_mode = ssl.CERT_REQUIRED
        return ctx

    @classmethod
    def _connect_mysql(cls, include_database: bool = True):
        import pymysql
        import pymysql.cursors

        cfg = cls.get_db_config()
        kwargs: Dict[str, Any] = {
            "host": cfg["host"],
            "port": cfg["port"],
            "user": cfg["username"],
            "password": cfg["password"],
            "charset": "utf8mb4",
            "cursorclass": pymysql.cursors.DictCursor,
            "autocommit": False,
            "connect_timeout": 15,
            "read_timeout": 30,
            "write_timeout": 30,
        }
        if include_database and cfg["database"]:
            kwargs["database"] = cfg["database"]
        if cfg["use_ssl"]:
            kwargs["ssl"] = cls._build_ssl_context()
        conn = pymysql.connect(**kwargs)
        with conn.cursor() as cur:
            try:
                cur.execute("SET SESSION sql_mode = CONCAT(@@sql_mode, ',PIPES_AS_CONCAT')")
            except Exception:
                pass
        return conn

    @classmethod
    def reset_connection(cls) -> None:
        conn = getattr(cls._local, "conn", None)
        if conn is not None:
            try:
                conn.close()
            except Exception:
                pass
            cls._local.conn = None
            cls._local.driver = None

    @classmethod
    def get_connection(cls):
        """Returns thread-local database connection (TiDB Cloud MySQL or SQLite)."""
        cfg = cls.get_db_config()
        driver = cfg["driver"]

        if driver == "mysql":
            conn = getattr(cls._local, "conn", None)
            if conn is None or getattr(cls._local, "driver", None) != "mysql":
                conn = cls._connect_mysql(include_database=True)
                cls._local.conn = conn
                cls._local.driver = "mysql"
            else:
                try:
                    conn.ping(reconnect=True)
                except Exception:
                    conn = cls._connect_mysql(include_database=True)
                    cls._local.conn = conn
                    cls._local.driver = "mysql"
            return conn

        # Default: local SQLite
        if not hasattr(cls._local, "conn") or cls._local.conn is None or getattr(cls._local, "driver", None) != "sqlite":
            os.makedirs(os.path.dirname(DB_PATH), exist_ok=True)
            conn = sqlite3.connect(DB_PATH, check_same_thread=False, timeout=20.0)
            conn.row_factory = sqlite3.Row
            conn.execute("PRAGMA foreign_keys = ON;")
            conn.execute("PRAGMA journal_mode = WAL;")
            cls._local.conn = conn
            cls._local.driver = "sqlite"
        return cls._local.conn

    @classmethod
    def _prepare(cls, query: str, params: Tuple) -> Tuple[str, Tuple]:
        if cls.is_mysql():
            return _translate_placeholders_to_mysql(query), _normalize_mysql_params(params)
        return query, params

    @classmethod
    def execute(cls, query: str, params: Tuple = ()) -> int:
        """Executes INSERT/UPDATE/DELETE query and returns affected rows count."""
        conn = cls.get_connection()
        sql, bound = cls._prepare(query, params)
        cursor = conn.cursor()
        try:
            cursor.execute(sql, bound)
            conn.commit()
            return cursor.rowcount
        except Exception:
            try:
                conn.rollback()
            except Exception:
                pass
            raise
        finally:
            try:
                cursor.close()
            except Exception:
                pass

    @classmethod
    def insert(cls, query: str, params: Tuple = ()) -> int:
        """Executes INSERT query and returns last inserted row ID."""
        conn = cls.get_connection()
        sql, bound = cls._prepare(query, params)
        cursor = conn.cursor()
        try:
            cursor.execute(sql, bound)
            conn.commit()
            return cursor.lastrowid
        except Exception:
            try:
                conn.rollback()
            except Exception:
                pass
            raise
        finally:
            try:
                cursor.close()
            except Exception:
                pass

    @classmethod
    def fetch_all(cls, query: str, params: Tuple = ()) -> List[Dict[str, Any]]:
        """Executes SELECT query and returns list of JSON-safe dictionaries."""
        conn = cls.get_connection()
        sql, bound = cls._prepare(query, params)
        cursor = conn.cursor()
        try:
            cursor.execute(sql, bound)
            rows = cursor.fetchall()
            return [_serialize_row(r) for r in rows if r is not None]
        finally:
            try:
                cursor.close()
            except Exception:
                pass

    @classmethod
    def fetch_one(cls, query: str, params: Tuple = ()) -> Optional[Dict[str, Any]]:
        """Executes SELECT query and returns a single JSON-safe dictionary or None."""
        conn = cls.get_connection()
        sql, bound = cls._prepare(query, params)
        cursor = conn.cursor()
        try:
            cursor.execute(sql, bound)
            row = cursor.fetchone()
            return _serialize_row(row) if row is not None else None
        finally:
            try:
                cursor.close()
            except Exception:
                pass

    @classmethod
    def get_info(cls) -> Dict[str, Any]:
        """Returns connection metadata for health checks and views."""
        cfg = cls.get_db_config()
        if cfg["driver"] == "mysql":
            label = "TiDB Cloud (MySQL)" if "tidbcloud.com" in cfg["host"] else "MySQL"
            return {
                "driver": f"{label} ({cfg['database']})",
                "host": cfg["host"],
                "port": cfg["port"],
                "ssl": cfg["use_ssl"],
                "status": "Connected",
            }
        return {
            "driver": "SQLite (Persistent)",
            "file": os.path.basename(DB_PATH),
            "status": "Connected",
        }
