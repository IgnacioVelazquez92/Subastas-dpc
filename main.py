# main.py
from __future__ import annotations

import argparse
import time

from app.db.database import Database
from app.core.app_runtime import AppRuntime
from app.ui.app import App
from app.utils.audio import ensure_default_sound, play_alert_sound
from app.utils.app_paths import get_db_path, get_schema_path


def bootstrap_db() -> Database:
    db_path = get_db_path()
    schema_path = get_schema_path()

    db = Database(db_path)
    db.init_schema(schema_path)
    return db


def main():
    parser = argparse.ArgumentParser(
        description="Monitor de Subastas - Con escenarios JSON (sin datos hardcodeados)"
    )
    parser.add_argument(
        "--mode",
        type=str,
        choices=["MOCK", "PLAYWRIGHT"],
        default="PLAYWRIGHT",
        help="Modo: MOCK (simulación con JSON) o PLAYWRIGHT (navegador real)",
    )
    parser.add_argument(
        "--scenario",
        type=str,
        required=False,
        help="(Solo MOCK) Path a JSON de escenario - ej: data/test_scenarios/scenario_controlled_real.json",
    )
    parser.add_argument(
        "--headless",
        action="store_true",
        help="Ejecutar Playwright en modo headless (solo para modo PLAYWRIGHT)",
    )
    parser.add_argument(
        "--poll-seconds",
        type=float,
        default=1.0,
        help="Intervalo entre polling en segundos (default: 1.0)",
    )
    parser.add_argument(
        "--use-http-monitor",
        action="store_true",
        help="En modo PLAYWRIGHT, usa httpx directo para el polling luego de capturar la subasta",
    )
    parser.add_argument(
        "--http-concurrent-requests",
        type=int,
        default=5,
        help="Concurrencia maxima de requests en HttpMonitor (default: 5, max: 30)",
    )
    parser.add_argument(
        "--test-sound",
        action="store_true",
        help="Reproduce el sonido de alerta y cierra la app. Util para validar builds.",
    )
    args = parser.parse_args()

    if args.test_sound:
        ensure_default_sound()
        play_alert_sound()
        time.sleep(1.0)
        return

    # Validar escenario solo en modo MOCK
    scenario_path = None
    if args.mode == "MOCK":
        if not args.scenario:
            parser.error("❌ --scenario es requerido en modo MOCK")
        from pathlib import Path
        scenario_path = Path(args.scenario)
        if not scenario_path.exists():
            parser.error(f"❌ Escenario no encontrado: {scenario_path}")

    db = bootstrap_db()

    # Asegurar que el sonido de alerta exista (genera WAV por defecto si falta)
    ensure_default_sound()

    runtime = AppRuntime(
        db=db,
        mode=args.mode,
        headless=args.headless,
        poll_seconds=args.poll_seconds,
        autostart_collector=False if args.mode == "PLAYWRIGHT" else True,
        scenario_path=str(scenario_path) if scenario_path else None,
        use_http_monitor=bool(args.use_http_monitor),
        http_concurrent_requests=max(1, min(30, int(args.http_concurrent_requests))),
    )
    handles = runtime.start()

    app = App(handles=handles)

    def _on_close():
        try:
            runtime.stop()
        except Exception:
            pass
        try:
            db.close()
        except Exception:
            pass
        app.destroy()

    app.protocol("WM_DELETE_WINDOW", _on_close)
    app.mainloop()


if __name__ == "__main__":
    main()
