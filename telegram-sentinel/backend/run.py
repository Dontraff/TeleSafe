#!/usr/bin/env python3
"""
Запуск бэкенда TeleSafe
"""
import uvicorn

if __name__ == "__main__":
    uvicorn.run(
        "main:app",
        host="0.0.0.0",
        port=8020,
        reload=True,  # Автоперезагрузка при изменении кода
        log_level="info"
    )

