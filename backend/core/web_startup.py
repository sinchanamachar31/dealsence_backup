"""Local FastAPI bootstrap. Never initialize or migrate the integration pair."""
import os
import sqlite3
from contextlib import closing

from sqlalchemy.engine import make_url
from backend.core.config import PROJECT_ROOT, settings

PAIR = PROJECT_ROOT / ".local/audience-development/integration"
KEY = PROJECT_ROOT / ".local/startup-private/audience.key"
ORIGINS = ",".join(f"http://{host}:{port}" for port in (3000, 3001)
                   for host in ("localhost", "127.0.0.1"))


def project_path(value):
    return (PROJECT_ROOT / value).resolve()


def database_path(url):
    parsed = make_url(url)
    if parsed.drivername != "sqlite" or not parsed.database or parsed.database.startswith("file:"):
        raise RuntimeError("Integration requires a plain SQLite file URL.")
    return project_path(parsed.database)


def configure_web():
    env = os.environ
    if env.get("DEALSENSE_DB_MODE", "sqlite") != "sqlite":
        return
    keys = ("SIM_DATABASE_URL", "DEALSENSE_DATABASE_URL", "CORE_DATABASE_URL")
    configured = any(env.get(k) for k in keys)
    if not configured and not env.get("DEALSENSE_AUDIENCE_DB"):
        env["DEALSENSE_AUDIENCE_DB"] = str(PAIR / "sim.sqlite")
    raw = env.get("DEALSENSE_AUDIENCE_DB")
    if not raw:
        if any(env.get(k,"").startswith("sqlite:///") and
               database_path(env[k]).parent == PAIR.resolve() for k in keys):
            raise RuntimeError("Integration requires DEALSENSE_AUDIENCE_DB. Use start-dealsense-complete.ps1.")
        return
    sim = project_path(raw)
    env["DEALSENSE_AUDIENCE_DB"] = str(sim)
    for k in keys:
        path = sim if k == keys[0] else sim.with_name("core.sqlite")
        if env.get(k) and database_path(env[k]) != path:
            raise RuntimeError(f"{k} does not match the audience database pair.")
        env[k] = "sqlite:///" + path.as_posix()
    if sim == (PAIR / "sim.sqlite").resolve():
        env.setdefault("CORS_ORIGINS", ORIGINS)
        env.setdefault("DEALSENSE_AUDIENCE_ORIGINS", ORIGINS)
        env.setdefault("DEALSENSE_AUDIENCE_HTTP", "loopback")
        settings.cors_origins = [x.strip() for x in env["CORS_ORIGINS"].split(",") if x.strip()]
        settings.sim_database_url = env["SIM_DATABASE_URL"]


def validate_pair(folder):
    for name, tables in (("sim.sqlite", ("sim_creators","core_accounts","creator_authorizations")),
                         ("core.sqlite", ("enterprises","deals_promotions","campaign_invitations"))):
        path = folder / name
        if not path.is_file() or not path.stat().st_size:
            raise RuntimeError(f"Missing or empty SQLite file {path} (parent exists={folder.is_dir()}). "
                               "Restore the prepared pair. No database was created.")
        try:
            with closing(sqlite3.connect(path.as_uri()+"?mode=rw", uri=True)) as db:
                for table in tables:
                    db.execute(f"SELECT 1 FROM {table} LIMIT 1")
        except sqlite3.Error as exc:
            raise RuntimeError(f"Cannot open prepared SQLite database {path}: {exc}") from exc


def preflight():
    if os.environ.get("DEALSENSE_AUDIENCE_DB") == str((PAIR / "sim.sqlite").resolve()):
        validate_pair(PAIR)
        if not os.environ.get("DEALSENSE_AUDIENCE_SECRET") and KEY.is_file():
            os.environ["DEALSENSE_AUDIENCE_SECRET"] = KEY.read_text(encoding="ascii").strip()
        if len(os.environ.get("DEALSENSE_AUDIENCE_SECRET","")) < 32:
            raise RuntimeError("Provide DEALSENSE_AUDIENCE_SECRET or run scripts/start-dealsense-complete.ps1.")
