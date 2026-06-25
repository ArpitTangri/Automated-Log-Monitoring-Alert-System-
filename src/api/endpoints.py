# src/api/endpoints.py
"""
FastAPI app for the Log Monitor System.

Wires together:
- A background LogWatcher thread (reads the log file)
- ContinuousSimulator (optional) for generating fake logs
- LogAnalyzer (in-memory hourly stats)
- SQLite persistence (LogEntry, AlertRecord)
- HTTP endpoints for the frontend
"""
from __future__ import annotations

import os
import sys
import threading
import time
import logging
from collections import Counter, defaultdict
from datetime import datetime, timedelta
from pathlib import Path
from typing import List, Optional

from fastapi import FastAPI, HTTPException, Query
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse, JSONResponse
from fastapi.staticfiles import StaticFiles

# Make the project root importable so config + src resolve correctly
PROJECT_ROOT = Path(__file__).resolve().parent.parent.parent
sys.path.insert(0, str(PROJECT_ROOT))

from src.database.connection import (  # noqa: E402
    init_database,
    create_tables,
    get_session,
    session_scope,
)
from src.database.models import LogEntry, AlertRecord  # noqa: E402
from src.monitor.watcher import LogWatcher  # noqa: E402
from src.monitor.patterns import PatternDetector  # noqa: E402
from src.alerts.manager import AlertManager, AlertSeverity  # noqa: E402
from src.alerts.rules import AlertRules  # noqa: E402
from src.analytics.analyzer import LogAnalyzer  # noqa: E402
from src.simulator.continuous_simulator import ContinuousSimulator  # noqa: E402

log = logging.getLogger("log_monitor.api")

DEFAULT_LOG_FILE = os.environ.get("LOG_FILE", "logs/app.log")
FRONTEND_DIR = PROJECT_ROOT / "frontend"

app = FastAPI(title="Log Monitor API", version="1.0.0")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# ---- Runtime state (process-wide) -----------------------------------------
state = {
    "watcher": None,         # LogWatcher instance
    "watcher_thread": None,  # Thread running watcher.start()
    "simulator": None,       # ContinuousSimulator instance
    "analyzer": None,        # LogAnalyzer instance
    "detector": None,        # PatternDetector instance
    "alert_manager": None,   # AlertManager instance
    "alert_rules": None,     # AlertRules instance
    "log_file": DEFAULT_LOG_FILE,
    "started_at": None,      # datetime the server booted
    "last_log_ts": None,     # most recent timestamp seen
    "total_log_lines": 0,    # cumulative counter
    "level_counts": Counter(),  # overall level counts since start
    "lock": threading.Lock(),
}


# ---- Bootstrap -------------------------------------------------------------
def _init_app_state():
    """Initialize DB and start the LogWatcher background thread."""
    with state["lock"]:
        if state["analyzer"] is not None:
            return  # already initialized

        log_file = state["log_file"]
        Path(log_file).parent.mkdir(parents=True, exist_ok=True)
        if not Path(log_file).exists():
            Path(log_file).touch()

        init_database()
        create_tables()

        state["analyzer"] = LogAnalyzer()
        state["detector"] = PatternDetector()
        state["alert_manager"] = AlertManager()
        state["alert_rules"] = AlertRules()
        state["started_at"] = datetime.utcnow()

        # Seed totals from the DB so the dashboard is useful on first load
        try:
            with session_scope() as s:
                rows = s.query(LogEntry.level, LogEntry.id).all()
                for lvl, _ in rows:
                    if lvl:
                        state["level_counts"][lvl.upper()] += 1
                state["total_log_lines"] = sum(state["level_counts"].values())
        except Exception as e:
            log.warning("Could not seed counts from DB: %s", e)

        watcher = LogWatcher(log_file, poll_interval=0.5)
        watcher.register_callback(_on_log_entries)
        state["watcher"] = watcher

        t = threading.Thread(target=watcher.start, name="LogWatcher", daemon=True)
        t.start()
        state["watcher_thread"] = t
        log.info("LogWatcher started on %s", log_file)


def _on_log_entries(parsed_lines):
    """Callback invoked by LogWatcher with new parsed log dicts."""
    analyzer: LogAnalyzer = state["analyzer"]
    detector: PatternDetector = state["detector"]
    alert_manager: AlertManager = state["alert_manager"]
    alert_rules: AlertRules = state["alert_rules"]

    error_count = 0
    warning_count = 0
    newest_ts = state.get("last_log_ts")

    for entry in parsed_lines:
        if not entry:
            continue
        level = (entry.get("level") or "UNKNOWN").upper()
        message = entry.get("message") or ""
        ts = entry.get("timestamp")
        if isinstance(ts, datetime) and (newest_ts is None or ts > newest_ts):
            newest_ts = ts

        # 1) persist
        try:
            with session_scope() as session:
                session.add(LogEntry(
                    timestamp=ts or datetime.utcnow(),
                    level=level,
                    message=message,
                    source=state["log_file"],
                    line_number=entry.get("line_number"),
                ))
        except Exception as e:
            log.warning("Failed to persist log entry: %s", e)

        # 2) analytics (in-memory)
        try:
            analyzer.process_log_entry(entry)
        except Exception as e:
            log.warning("Analyzer failed: %s", e)

        # 3) counters
        with state["lock"]:
            state["level_counts"][level] += 1
            state["total_log_lines"] += 1
            if level in ("ERROR", "CRITICAL", "FATAL"):
                error_count += 1
            elif level == "WARNING":
                warning_count += 1

        # 4) pattern detector -> alert (wrapped — a single bad pattern must not stop the loop)
        try:
            matches = detector.detect(message)
            for m in matches:
                sev_str = m.get("alert_level", "MEDIUM")
                try:
                    sev = AlertSeverity(sev_str.lower())
                except ValueError:
                    sev = AlertSeverity.MEDIUM
                alert_manager.trigger_alert(
                    alert_type=m.get("name", "pattern"),
                    message=f"{m.get('description', 'Pattern matched')}: {message[:200]}",
                    severity=sev,
                    source="log_monitor",
                    details={"category": m.get("category"), "level": level},
                    store_db=True,
                )
        except Exception as e:
            log.warning("Pattern detector failed: %s", e)

    if newest_ts:
        state["last_log_ts"] = newest_ts

    # 5) Rate-based rules (errors/warnings per minute)
    if error_count or warning_count:
        try:
            current_metrics = {
                "error_count": error_count,
                "warning_count": warning_count,
            }
            triggered = alert_rules.evaluate_rules(current_metrics)
            for rule in triggered:
                threshold = rule.thresholds[0] if rule.thresholds else None
                sev = (threshold.severity if threshold else AlertSeverity.MEDIUM)
                alert_manager.trigger_alert(
                    alert_type=rule.alert_type,
                    message=f"{rule.description} (errors={error_count}, warnings={warning_count})",
                    severity=sev,
                    source="log_monitor",
                    store_db=True,
                )
        except Exception as e:
            log.warning("Rule evaluation failed: %s", e)


# ---- Helpers ---------------------------------------------------------------
def _serialize_log(log: LogEntry) -> dict:
    return {
        "id": log.id,
        "timestamp": log.timestamp.isoformat() if log.timestamp else None,
        "level": log.level,
        "message": log.message,
        "source": log.source,
        "line_number": log.line_number,
    }


def _serialize_alert(a: AlertRecord) -> dict:
    return {
        "id": a.id,
        "timestamp": a.timestamp.isoformat() if a.timestamp else None,
        "alert_type": a.alert_type,
        "message": a.message,
        "severity": a.severity,
        "resolved": bool(a.resolved),
    }


# ---- API routes ------------------------------------------------------------
@app.on_event("startup")
def _startup():
    _init_app_state()


@app.get("/")
def root():
    """Serve the dashboard if frontend files exist, else API info."""
    index = FRONTEND_DIR / "index.html"
    if index.exists():
        return FileResponse(str(index))
    return {"message": "Log Monitor API", "version": "1.0.0", "status": "running"}


@app.get("/api")
def api_info():
    return {"message": "Log Monitor API", "version": "1.0.0", "status": "running"}


@app.get("/health")
def health_check():
    return {
        "status": "healthy",
        "timestamp": datetime.utcnow().isoformat(),
        "watcher_running": bool(state["watcher"] and state["watcher"]._running),
        "simulator_running": bool(state["simulator"] and state["simulator"].is_running()),
    }


@app.get("/logs")
def get_logs(
    level: Optional[str] = Query(None, description="Filter by log level (case-insensitive)"),
    search: Optional[str] = Query(None, description="Substring search in message"),
    limit: int = Query(100, ge=1, le=1000),
    offset: int = Query(0, ge=0),
):
    session = get_session()
    try:
        q = session.query(LogEntry)
        if level:
            q = q.filter(LogEntry.level == level.upper())
        if search:
            like = f"%{search}%"
            q = q.filter(LogEntry.message.ilike(like))
        total = q.count()
        rows = q.order_by(LogEntry.timestamp.desc(), LogEntry.id.desc()) \
                .offset(offset).limit(limit).all()
        return {
            "total": total,
            "limit": limit,
            "offset": offset,
            "logs": [_serialize_log(r) for r in rows],
        }
    finally:
        session.close()


@app.get("/logs/stats")
def get_log_stats(hours: int = Query(24, ge=1, le=168)):
    analyzer: LogAnalyzer = state.get("analyzer")
    if not analyzer:
        return {"error": "Analytics not initialized"}
    summary = analyzer.get_hourly_summary()
    error_rate = analyzer.get_error_rate(minutes=hours * 60)
    spike = analyzer.detect_traffic_spike()
    return {
        "period_hours": hours,
        "error_rate_percent": round(error_rate, 2),
        "traffic_spike": spike,
        "hourly_breakdown": summary[-hours:] if len(summary) > hours else summary,
    }


@app.get("/alerts")
def get_alerts(
    severity: Optional[str] = Query(None),
    resolved: Optional[bool] = Query(None),
    limit: int = Query(50, ge=1, le=500),
    offset: int = Query(0, ge=0),
):
    session = get_session()
    try:
        q = session.query(AlertRecord)
        if severity:
            q = q.filter(AlertRecord.severity == severity.lower())
        if resolved is not None:
            q = q.filter(AlertRecord.resolved == (1 if resolved else 0))
        total = q.count()
        rows = q.order_by(AlertRecord.timestamp.desc(), AlertRecord.id.desc()) \
                .offset(offset).limit(limit).all()
        return {
            "total": total,
            "limit": limit,
            "offset": offset,
            "alerts": [_serialize_alert(r) for r in rows],
        }
    finally:
        session.close()


@app.get("/reports/summary")
def get_summary_report(days: int = Query(7, ge=1, le=30)):
    session = get_session()
    try:
        cutoff = datetime.utcnow() - timedelta(days=days)
        logs = session.query(LogEntry).filter(LogEntry.timestamp >= cutoff).all()

        by_level: Counter = Counter()
        hour_counts: Counter = Counter()
        for l in logs:
            if l.level:
                by_level[l.level.upper()] += 1
            if l.timestamp:
                hour_counts[l.timestamp.strftime("%Y-%m-%d %H:00")] += 1

        peak_hour, peak_count = ("", 0)
        if hour_counts:
            peak_hour, peak_count = max(hour_counts.items(), key=lambda x: x[1])

        total = sum(by_level.values())
        return {
            "total_logs": total,
            "by_level": dict(by_level),
            "peak_hour": peak_hour,
            "peak_count": peak_count,
            "period_days": days,
        }
    finally:
        session.close()


@app.post("/alerts/{alert_id}/resolve")
def resolve_alert(alert_id: int):
    session = get_session()
    try:
        alert = session.query(AlertRecord).filter(AlertRecord.id == alert_id).first()
        if not alert:
            raise HTTPException(status_code=404, detail="Alert not found")
        alert.resolved = 1
        session.commit()
        return {"message": "Alert resolved", "alert_id": alert_id}
    finally:
        session.close()


@app.get("/dashboard/overview")
def dashboard_overview():
    """One-shot payload for the dashboard's first paint."""
    session = get_session()
    try:
        with state["lock"]:
            level_counts = dict(state["level_counts"])
            total = state["total_log_lines"]
            last_log_ts = state["last_log_ts"].isoformat() if state["last_log_ts"] else None

        recent_logs = session.query(LogEntry) \
            .order_by(LogEntry.timestamp.desc(), LogEntry.id.desc()) \
            .limit(15).all()
        recent_alerts = session.query(AlertRecord) \
            .order_by(AlertRecord.timestamp.desc(), AlertRecord.id.desc()) \
            .limit(10).all()

        # error rate over last 60 min
        error_rate = 0.0
        analyzer: LogAnalyzer = state.get("analyzer")
        if analyzer:
            error_rate = analyzer.get_error_rate(minutes=60)

        return {
            "total_logs": total,
            "level_counts": level_counts,
            "last_log_timestamp": last_log_ts,
            "error_rate_60m": round(error_rate, 2),
            "started_at": state["started_at"].isoformat() if state["started_at"] else None,
            "watcher_running": bool(state["watcher"] and state["watcher"]._running),
            "simulator_running": bool(state["simulator"] and state["simulator"].is_running()),
            "recent_logs": [_serialize_log(l) for l in recent_logs],
            "recent_alerts": [_serialize_alert(a) for a in recent_alerts],
        }
    finally:
        session.close()


# ---- Simulator control -----------------------------------------------------
@app.post("/simulator/start")
def simulator_start(rate: float = Query(2.0, ge=0.1, le=100.0)):
    """Start generating fake logs in the background."""
    with state["lock"]:
        if state["simulator"] and state["simulator"].is_running():
            return {"status": "already_running", "rate": rate}
        sim = ContinuousSimulator(log_file=state["log_file"], rate=rate)
        sim.start()
        state["simulator"] = sim
    return {"status": "started", "rate": rate}


@app.post("/simulator/stop")
def simulator_stop():
    with state["lock"]:
        sim = state["simulator"]
        if not sim or not sim.is_running():
            return {"status": "not_running"}
        sim.stop()
        state["simulator"] = None
    return {"status": "stopped"}


@app.post("/simulator/burst")
def simulator_burst(count: int = Query(20, ge=1, le=500)):
    """Write N synthetic lines to the log file in one go."""
    rate = float(count)
    sim = ContinuousSimulator(log_file=state["log_file"], rate=max(rate, 50.0))
    # generate immediately then stop
    from src.simulator.log_generator import LogGenerator
    gen = LogGenerator()
    with open(state["log_file"], "a", encoding="utf-8") as f:
        for _ in range(count):
            f.write(gen.generate_log_line())
    return {"status": "burst_written", "count": count}


# ---- Static frontend mount (must come AFTER routes) -----------------------
if FRONTEND_DIR.exists():
    app.mount(
        "/static",
        StaticFiles(directory=str(FRONTEND_DIR)),
        name="static",
    )

    # SPA fallback: any unknown GET returns index.html
    @app.get("/{full_path:path}")
    def spa_fallback(full_path: str):
        # only for non-API paths
        if full_path.startswith("api") or full_path.startswith("docs") \
                or full_path.startswith("openapi") or full_path.startswith("redoc"):
            raise HTTPException(status_code=404, detail="Not found")
        target = FRONTEND_DIR / full_path
        if target.is_file():
            return FileResponse(str(target))
        index = FRONTEND_DIR / "index.html"
        if index.exists():
            return FileResponse(str(index))
        raise HTTPException(status_code=404, detail="Frontend not built")
