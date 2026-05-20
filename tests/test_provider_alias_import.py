from __future__ import annotations

from pathlib import Path

from openpyxl import Workbook

from app.db.database import Database
from app.excel.excel_io import import_provider_aliases_from_excel


def test_import_provider_aliases_from_excel_accepts_id_and_nombre(tmp_path):
    path = tmp_path / "proveedores.xlsx"
    wb = Workbook()
    ws = wb.active
    ws.append(["ID PROVEEDOR", "NOMBRE", "NOTAS", "ACTIVO"])
    ws.append([30718165, "Empresa Uno", "principal", "SI"])
    ws.append([91764, "Empresa Dos", None, "NO"])
    wb.save(path)

    rows = import_provider_aliases_from_excel(file_path=str(path))

    assert rows == [
        {
            "id_proveedor": "30718165",
            "alias": "Empresa Uno",
            "notas": "principal",
            "activo": True,
        },
        {
            "id_proveedor": "91764",
            "alias": "Empresa Dos",
            "notas": None,
            "activo": False,
        },
    ]


def test_imported_provider_aliases_can_be_saved_to_database(tmp_path):
    excel_path = tmp_path / "proveedores.xlsx"
    db_path = tmp_path / "monitor.db"
    schema_path = Path(__file__).resolve().parents[1] / "app" / "db" / "schema.sql"

    wb = Workbook()
    ws = wb.active
    ws.append(["PROVEEDOR ID", "ALIAS"])
    ws.append(["30842904", "Empresa Tres"])
    wb.save(excel_path)

    db = Database(db_path=db_path)
    db.init_schema(schema_path)

    for row in import_provider_aliases_from_excel(file_path=str(excel_path)):
        db.upsert_provider_alias(
            id_proveedor=row["id_proveedor"],
            alias=row["alias"],
            notas=row.get("notas"),
            activo=bool(row.get("activo", True)),
        )

    assert db.get_provider_alias(id_proveedor="30842904") == "Empresa Tres"
