"""
API endpoints для родительского контроля
Добавьте эти endpoints в main.py
"""

from fastapi import FastAPI
from typing import Dict, List, Optional
from datetime import datetime
import sqlite3
import json

# Добавьте эти endpoints в ваш main.py

@app.get("/api/parent-control/settings")
async def get_parent_control_settings(child_device_id: str):
    """Получить настройки родительского контроля"""
    cur = conn.cursor()
    cur.execute(
        "SELECT * FROM parent_control_settings WHERE child_device_id = ?",
        (child_device_id,)
    )
    row = cur.fetchone()
    
    if not row:
        # Возвращаем настройки по умолчанию
        return {
            "ok": True,
            "settings": {
                "child_device_id": child_device_id,
                "age_profile": "teenager",
                "daily_time_limit": 300,
                "bedtime_start": "21:00",
                "bedtime_end": "07:00",
                "web_filter_enabled": False,
                "app_blocking_enabled": False,
                "location_tracking_enabled": True,
                "telegram_monitoring_enabled": True,
                "blocked_apps": [],
                "time_limits": []
            }
        }
    
    settings = dict_from_row(row)
    
    # Получаем заблокированные приложения
    cur.execute(
        "SELECT package_name FROM blocked_apps WHERE child_device_id = ?",
        (child_device_id,)
    )
    blocked_apps = [r[0] for r in cur.fetchall()]
    settings["blocked_apps"] = blocked_apps
    
    return {"ok": True, "settings": settings}


@app.post("/api/parent-control/settings")
async def update_parent_control_settings(payload: Dict):
    """Обновить настройки родительского контроля"""
    cur = conn.cursor()
    
    child_device_id = payload.get("child_device_id")
    if not child_device_id:
        return {"ok": False, "error": "child_device_id required"}
    
    cur.execute(
        """
        INSERT INTO parent_control_settings 
        (child_device_id, age_profile, daily_time_limit, bedtime_start, bedtime_end,
         web_filter_enabled, app_blocking_enabled, location_tracking_enabled,
         telegram_monitoring_enabled, updated_at)
        VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, CURRENT_TIMESTAMP)
        ON CONFLICT(child_device_id) DO UPDATE SET
            age_profile=excluded.age_profile,
            daily_time_limit=excluded.daily_time_limit,
            bedtime_start=excluded.bedtime_start,
            bedtime_end=excluded.bedtime_end,
            web_filter_enabled=excluded.web_filter_enabled,
            app_blocking_enabled=excluded.app_blocking_enabled,
            location_tracking_enabled=excluded.location_tracking_enabled,
            telegram_monitoring_enabled=excluded.telegram_monitoring_enabled,
            updated_at=CURRENT_TIMESTAMP
        """,
        (
            child_device_id,
            payload.get("age_profile", "teenager"),
            payload.get("daily_time_limit", 300),
            payload.get("bedtime_start", "21:00"),
            payload.get("bedtime_end", "07:00"),
            int(payload.get("web_filter_enabled", False)),
            int(payload.get("app_blocking_enabled", False)),
            int(payload.get("location_tracking_enabled", True)),
            int(payload.get("telegram_monitoring_enabled", True)),
        )
    )
    conn.commit()
    
    # Обновляем заблокированные приложения
    if "blocked_apps" in payload:
        cur.execute("DELETE FROM blocked_apps WHERE child_device_id = ?", (child_device_id,))
        for package_name in payload["blocked_apps"]:
            cur.execute(
                "INSERT INTO blocked_apps (child_device_id, package_name) VALUES (?, ?)",
                (child_device_id, package_name)
            )
        conn.commit()
    
    return {"ok": True, "message": "Настройки обновлены"}


@app.post("/api/parent-control/location")
async def send_location(payload: Dict):
    """Отправить текущее местоположение"""
    cur = conn.cursor()
    
    cur.execute(
        """
        INSERT INTO location_history 
        (child_device_id, latitude, longitude, accuracy, timestamp, address)
        VALUES (?, ?, ?, ?, ?, ?)
        """,
        (
            payload.get("child_device_id"),
            payload.get("latitude"),
            payload.get("longitude"),
            payload.get("accuracy"),
            payload.get("timestamp"),
            payload.get("address")
        )
    )
    conn.commit()
    
    return {"ok": True}


@app.get("/api/parent-control/location/history")
async def get_location_history(
    child_device_id: str,
    start_date: Optional[str] = None,
    end_date: Optional[str] = None
):
    """Получить историю местоположений"""
    cur = conn.cursor()
    
    if start_date and end_date:
        cur.execute(
            """
            SELECT latitude, longitude, accuracy, timestamp, address
            FROM location_history
            WHERE child_device_id = ? AND date(timestamp) BETWEEN ? AND ?
            ORDER BY timestamp DESC
            """,
            (child_device_id, start_date, end_date)
        )
    else:
        cur.execute(
            """
            SELECT latitude, longitude, accuracy, timestamp, address
            FROM location_history
            WHERE child_device_id = ?
            ORDER BY timestamp DESC
            LIMIT 100
            """,
            (child_device_id,)
        )
    
    locations = [dict_from_row(row) for row in cur.fetchall()]
    return {"ok": True, "locations": locations}


@app.post("/api/parent-control/app-usage")
async def send_app_usage(payload: Dict):
    """Отправить отчет об использовании приложений"""
    cur = conn.cursor()
    
    child_device_id = payload.get("child_device_id")
    date = payload.get("date")
    usage = payload.get("usage", [])
    
    for item in usage:
        cur.execute(
            """
            INSERT INTO app_usage_reports 
            (child_device_id, package_name, app_name, usage_time, date)
            VALUES (?, ?, ?, ?, ?)
            ON CONFLICT(child_device_id, package_name, date) DO UPDATE SET
                usage_time=excluded.usage_time,
                app_name=excluded.app_name
            """,
            (
                child_device_id,
                item.get("package_name"),
                item.get("app_name"),
                item.get("usage_time"),
                date
            )
        )
    conn.commit()
    
    return {"ok": True}


@app.get("/api/parent-control/app-usage/report")
async def get_app_usage_report(
    child_device_id: str,
    start_date: str,
    end_date: str
):
    """Получить отчет об использовании приложений"""
    cur = conn.cursor()
    
    cur.execute(
        """
        SELECT package_name, app_name, SUM(usage_time) as total_time
        FROM app_usage_reports
        WHERE child_device_id = ? AND date BETWEEN ? AND ?
        GROUP BY package_name, app_name
        ORDER BY total_time DESC
        """,
        (child_device_id, start_date, end_date)
    )
    
    usage = [dict_from_row(row) for row in cur.fetchall()]
    total_time = sum(item.get("total_time", 0) for item in usage)
    
    return {
        "ok": True,
        "report": {
            "child_device_id": child_device_id,
            "start_date": start_date,
            "end_date": end_date,
            "usage": usage,
            "total_time": total_time
        }
    }


@app.post("/api/parent-control/alerts")
async def create_alert(payload: Dict):
    """Создать уведомление"""
    cur = conn.cursor()
    
    cur.execute(
        """
        INSERT INTO alerts 
        (child_device_id, alert_type, message, severity, timestamp, metadata)
        VALUES (?, ?, ?, ?, CURRENT_TIMESTAMP, ?)
        """,
        (
            payload.get("child_device_id"),
            payload.get("alert_type"),
            payload.get("message"),
            payload.get("severity", "medium"),
            json.dumps(payload.get("metadata", {}))
        )
    )
    conn.commit()
    
    alert_id = cur.lastrowid
    return {"ok": True, "alert_id": alert_id}


@app.get("/api/parent-control/alerts")
async def get_alerts(
    child_device_id: str,
    unread_only: bool = False
):
    """Получить список уведомлений"""
    cur = conn.cursor()
    
    if unread_only:
        cur.execute(
            """
            SELECT * FROM alerts
            WHERE child_device_id = ? AND read = 0
            ORDER BY timestamp DESC
            LIMIT 50
            """,
            (child_device_id,)
        )
    else:
        cur.execute(
            """
            SELECT * FROM alerts
            WHERE child_device_id = ?
            ORDER BY timestamp DESC
            LIMIT 50
            """,
            (child_device_id,)
        )
    
    alerts = []
    for row in cur.fetchall():
        alert = dict_from_row(row)
        # Парсим metadata
        if alert.get("metadata"):
            try:
                alert["metadata"] = json.loads(alert["metadata"])
            except:
                alert["metadata"] = {}
        alerts.append(alert)
    
    return {"ok": True, "alerts": alerts}


@app.put("/api/parent-control/alerts/{alert_id}/read")
async def mark_alert_as_read(alert_id: int):
    """Отметить уведомление как прочитанное"""
    cur = conn.cursor()
    cur.execute(
        "UPDATE alerts SET read = 1 WHERE id = ?",
        (alert_id,)
    )
    conn.commit()
    return {"ok": True}


@app.post("/api/parent-control/time-request")
async def request_time(payload: Dict):
    """Обработать запрос ребенка на дополнительное время"""
    cur = conn.cursor()
    
    child_device_id = payload.get("child_device_id")
    requested_minutes = payload.get("requested_minutes", 15)
    reason = payload.get("reason")
    
    # Сохраняем запрос
    cur.execute(
        """
        INSERT INTO time_requests 
        (child_device_id, requested_minutes, reason, status)
        VALUES (?, ?, ?, 'pending')
        """,
        (child_device_id, requested_minutes, reason)
    )
    conn.commit()
    
    # TODO: Отправить уведомление родителю
    # Пока автоматически одобряем (в реальности нужно подтверждение родителя)
    request_id = cur.lastrowid
    
    # Автоматическое одобрение (для теста)
    cur.execute(
        """
        UPDATE time_requests 
        SET status = 'approved', 
            granted_minutes = ?,
            responded_at = CURRENT_TIMESTAMP
        WHERE id = ?
        """,
        (requested_minutes, request_id)
    )
    conn.commit()
    
    return {
        "ok": True,
        "approved": True,
        "granted_minutes": requested_minutes,
        "message": "Запрос одобрен"
    }

