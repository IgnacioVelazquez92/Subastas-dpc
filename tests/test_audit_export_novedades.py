from __future__ import annotations

from pathlib import Path
from queue import Queue

from app.core.engine import Engine
from app.core.events import EventType, info
from app.db.database import Database


def test_audit_records_new_offer_when_provider_or_time_changes_with_same_amount(tmp_path):
    db_path = tmp_path / "test_monitor.db"
    schema_path = Path(__file__).resolve().parents[1] / "app" / "db" / "schema.sql"

    db = Database(db_path=db_path)
    db.init_schema(schema_path)

    engine = Engine(db=db, in_q=Queue(), out_q=Queue())
    engine._handle_snapshot(
        info(
            EventType.SNAPSHOT,
            "snapshot",
            payload={
                "id_cot": "123456",
                "subasta_url": "https://example.invalid/subasta",
                "renglones": [{"value": "1", "text": "Item auditado"}],
            },
        )
    )

    base_payload = {
        "id_cot": "123456",
        "id_renglon": "1",
        "desc": "Item auditado",
        "mejor_oferta_txt": "$ 1.000,00",
        "mejor_oferta_val": 1000.0,
        "oferta_min_txt": "$ 990,00",
        "oferta_min_val": 990.0,
        "presupuesto_txt": "$ 2.000,00",
        "presupuesto_val": 2000.0,
        "mensaje": "",
        "http_status": 200,
    }

    engine._handle_update(
        info(
            EventType.UPDATE,
            "primer update",
            payload={
                **base_payload,
                "hora_ultima_oferta": "10:00:00",
                "mejor_id_proveedor": "100",
                "mejor_proveedor_txt": "Proveedor A",
            },
        )
    )
    engine._handle_update(
        info(
            EventType.UPDATE,
            "nueva oferta mismo monto",
            payload={
                **base_payload,
                "hora_ultima_oferta": "10:01:00",
                "mejor_id_proveedor": "200",
                "mejor_proveedor_txt": "Proveedor B",
            },
        )
    )
    engine._handle_update(
        info(
            EventType.UPDATE,
            "poll repetido",
            payload={
                **base_payload,
                "hora_ultima_oferta": "10:01:00",
                "mejor_id_proveedor": "200",
                "mejor_proveedor_txt": "Proveedor B",
            },
        )
    )

    rows = db.fetch_audit_export_rows(subasta_id=db.get_latest_subasta_id())

    assert len(rows) == 1
    assert rows[0]["HORA PORTAL"] == "10:01:00"
    assert rows[0]["PROVEEDOR ID"] == "200"
    assert rows[0]["MONTO OFERTADO VALOR"] == 1000.0
