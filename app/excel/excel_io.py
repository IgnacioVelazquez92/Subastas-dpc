# app/excel/excel_io.py
"""
Excel import/export helpers.
"""

from __future__ import annotations

import unicodedata
from typing import Iterable

from openpyxl import Workbook, load_workbook
from openpyxl.utils import get_column_letter
from openpyxl.worksheet.table import Table, TableStyleInfo

COLUMNS = [
    "ID SUBASTA",
    "ITEM",
    "DESCRIPCION",
    "UNIDAD DE MEDIDA",
    "CANTIDAD",
    "ITEMS POR RENGLON",
    "MARCA",
    "OBS USUARIO",
    "CONVERSIÓN USD",
    "COSTO UNIT USD",
    "COSTO TOTAL USD",
    "COSTO UNIT ARS",
    "COSTO TOTAL ARS",
    "RENTA MINIMA %",
    "PRECIO UNIT ACEPTABLE",
    "PRECIO TOTAL ACEPTABLE",
    "PRESUPUESTO OFICIAL",
    "PRECIO DE REFERENCIA",
    "RENTA REFERENCIA %",
    "MEJOR OFERTA ACTUAL",
    "ULTIMO OFERENTE ID",
    "ULTIMO OFERENTE ALIAS",
    "ULTIMO OFERENTE PORTAL",
    "OFERTA PARA MEJORAR",
    "PRECIO UNIT MEJORA",
    "RENTA PARA MEJORAR %",
    "OBS / CAMBIO",
]

USER_FIELDS = {
    "UNIDAD DE MEDIDA",
    "MARCA",
    "OBS USUARIO",
    "CONVERSIÓN USD",
    "COSTO UNIT ARS",
    "COSTO TOTAL ARS",
    "RENTA MINIMA %",
}

CALC_FIELDS = {
    "COSTO UNIT USD",
    "COSTO TOTAL USD",
    "PRECIO UNIT ACEPTABLE",
    "PRECIO TOTAL ACEPTABLE",
    "PRECIO DE REFERENCIA",
    "RENTA REFERENCIA %",
    "PRECIO UNIT MEJORA",
    "RENTA PARA MEJORAR %",
}

PLAYWRIGHT_FIELDS = {
    "ID SUBASTA",
    "ITEM",
    "DESCRIPCION",
    "CANTIDAD",
    "ITEMS POR RENGLON",
    "PRESUPUESTO OFICIAL",
    "MEJOR OFERTA ACTUAL",
    "ULTIMO OFERENTE ID",
    "ULTIMO OFERENTE ALIAS",
    "ULTIMO OFERENTE PORTAL",
    "OFERTA PARA MEJORAR",
    "OBS / CAMBIO",
}

OBS_FIELDS = {
    "ID SUBASTA",
    "ITEM",
    "DESCRIPCION",
    "SUBTOTAL PARA MEJORAR",
    "Precio referencia",
}

TABLE_NAME = "T_Subastas"
SHEET_NAME = "Subastas"
AUDIT_SHEET_NAME = "Auditoria"
AUDIT_TABLE_NAME = "T_Auditoria"

MONEY_COLS = {
    "COSTO UNIT USD",
    "COSTO TOTAL USD",
    "COSTO UNIT ARS",
    "COSTO TOTAL ARS",
    "PRECIO UNIT ACEPTABLE",
    "PRECIO TOTAL ACEPTABLE",
    "PRESUPUESTO OFICIAL",
    "PRECIO DE REFERENCIA",
    "PRECIO UNIT MEJORA",
    "OFERTA PARA MEJORAR",
}

PERCENT_COLS = {
    "RENTA MINIMA %",
    "RENTA REFERENCIA %",
    "RENTA PARA MEJORAR %",
}

AUDIT_COLUMNS = [
    "FECHA DETECCION",
    "HORA PORTAL",
    "ID SUBASTA",
    "ITEM",
    "DESCRIPCION",
    "PROVEEDOR ID",
    "PROVEEDOR ALIAS",
    "PROVEEDOR PORTAL",
    "MONTO OFERTADO TXT",
    "MONTO OFERTADO VALOR",
    "NUEVO MINIMO TXT",
    "NUEVO MINIMO VALOR",
    "FUE OUTBID",
    "MI ID SUPERADO",
]

AUDIT_MONEY_COLS = {
    "MONTO OFERTADO VALOR",
    "NUEVO MINIMO VALOR",
}

PROVIDER_ID_HEADERS = {
    "ID",
    "ID PROVEEDOR",
    "ID_PROVEEDOR",
    "PROVEEDOR ID",
    "ID PORTAL",
    "ID PROVEEDOR PORTAL",
}

PROVIDER_ALIAS_HEADERS = {
    "ALIAS",
    "NOMBRE",
    "NOMBRE PROVEEDOR",
    "PROVEEDOR",
    "EMPRESA",
    "RAZON SOCIAL",
    "RAZON SOCIAL NOMBRE",
}

PROVIDER_NOTES_HEADERS = {
    "NOTAS",
    "OBS",
    "OBSERVACIONES",
}

PROVIDER_ACTIVE_HEADERS = {
    "ACTIVO",
    "HABILITADO",
}

# Se mantiene por referencia conceptual, no se usa para escribir fórmulas
FORMULAS = {
    "COSTO UNIT USD": "=[@[COSTO UNIT ARS]]/[@[CONVERSIÓN USD]]",
    "COSTO TOTAL USD": "=[@[COSTO TOTAL ARS]]/[@[CONVERSIÓN USD]]",
    "PRECIO UNIT ACEPTABLE": "=(1+[@[RENTA MINIMA %]])*[@[COSTO UNIT ARS]]",
    "PRECIO TOTAL ACEPTABLE": "=(1+[@[RENTA MINIMA %]])*[@[COSTO TOTAL ARS]]",
    "PRECIO DE REFERENCIA": "=[@[PRESUPUESTO OFICIAL]]*[@[ITEMS POR RENGLON]]/[@[CANTIDAD]]",
    "RENTA REFERENCIA %": "=([@[PRESUPUESTO OFICIAL]]/[@[COSTO TOTAL ARS]])-1",
    "PRECIO UNIT MEJORA": "=[@[OFERTA PARA MEJORAR]]*[@[ITEMS POR RENGLON]]/[@[CANTIDAD]]",
    "RENTA PARA MEJORAR %": "=([@[OFERTA PARA MEJORAR]]/[@[COSTO TOTAL ARS]])-1",
}


def _normalize_header(name: str) -> str:
    text = str(name or "").strip()
    if not text:
        return ""
    text = unicodedata.normalize("NFKD", text)
    text = "".join(ch for ch in text if not unicodedata.combining(ch))
    text = text.replace("\u00a0", " ")
    text = " ".join(text.split())
    return text.upper()


def _cell_to_text(value) -> str:
    if value is None:
        return ""
    if isinstance(value, float) and value.is_integer():
        return str(int(value))
    return str(value).strip()


def _provider_active_value(value) -> bool:
    if value is None:
        return True
    text = _normalize_header(value)
    if not text:
        return True
    return text not in {"0", "NO", "N", "FALSE", "FALSO", "INACTIVO"}


def export_subasta_to_excel(*, rows: Iterable[dict], out_path: str) -> None:
    """
    Exporta filas a Excel creando una tabla con formato y fórmulas.
    El archivo queda completamente editable (sin protección).
    """
    rows = list(rows)

    wb = Workbook()
    ws = wb.active
    ws.title = SHEET_NAME

    # Header
    ws.append(COLUMNS)

    # Data
    if rows:
        for row in rows:
            ws.append([row.get(col) for col in COLUMNS])
    else:
        # Fila vacía para que existan tabla y fórmulas
        ws.append([None for _ in COLUMNS])

    max_row = ws.max_row
    max_col = ws.max_column

    # Tabla
    ref = f"{ws.cell(row=1, column=1).coordinate}:{ws.cell(row=max_row, column=max_col).coordinate}"
    table = Table(displayName=TABLE_NAME, ref=ref)
    style = TableStyleInfo(
        name="TableStyleMedium9",
        showRowStripes=True,
        showColumnStripes=False,
    )
    table.tableStyleInfo = style
    ws.add_table(table)

    # Índices y letras
    header_index = {name: i + 1 for i, name in enumerate(COLUMNS)}
    header_letter = {name: get_column_letter(i) for name, i in header_index.items()}

    # Formatos
    for col_name, col_idx in header_index.items():
        if col_name in MONEY_COLS:
            for r in range(2, max_row + 1):
                ws.cell(row=r, column=col_idx).number_format = "$ #.##0,00"
        if col_name == "RENTA MINIMA %":
            for r in range(2, max_row + 1):
                ws.cell(row=r, column=col_idx).number_format = "0,00"
        elif col_name in PERCENT_COLS:
            for r in range(2, max_row + 1):
                ws.cell(row=r, column=col_idx).number_format = "0,00%"

    wb.save(out_path)


def import_excel_to_rows(*, file_path: str) -> list[dict]:
    wb = load_workbook(file_path, data_only=False)
    ws = wb[SHEET_NAME] if SHEET_NAME in wb.sheetnames else wb.active

    headers = [c.value for c in ws[1]]
    header_map = {_normalize_header(h): h for h in headers if h}
    
    # Requeridas (sin acentos, consistente con _normalize_header)
    required = {
        "ID SUBASTA",
        "ITEM",
        "UNIDAD DE MEDIDA",
        "MARCA",
        "OBS USUARIO",
        "CONVERSION USD",
        "COSTO UNIT ARS",
        "COSTO TOTAL ARS",
        "RENTA MINIMA %",
    }
    if not required.issubset(set(header_map.keys())):
        missing = sorted(required - set(header_map.keys()))
        raise ValueError(f"Faltan columnas requeridas: {missing}")

    header_index = {
        _normalize_header(name): i for i, name in enumerate(headers) if name
    }
    reverse_headers = {
        _normalize_header(name): name for name in COLUMNS
    }

    rows: list[dict] = []
    for r in ws.iter_rows(min_row=2, values_only=True):
        if all(v is None for v in r):
            continue
        
        # Construir fila solo con USER_FIELDS (ignorar valores calculados y de Playwright)
        row_raw = {
            reverse_headers.get(norm, norm): r[idx] if idx < len(r) else None
            for norm, idx in header_index.items()
        }
        
        # Filtrar: solo incluir ID, ITEM (para identificación) + USER_FIELDS
        row = {}
        for name in ["ID SUBASTA", "ITEM"]:
            if name in row_raw:
                row[name] = row_raw[name]
        
        for name in USER_FIELDS:
            if name in row_raw:
                row[name] = row_raw[name]
        
        rows.append(row)

    return rows


def import_provider_aliases_from_excel(*, file_path: str) -> list[dict]:
    wb = load_workbook(file_path, data_only=True)
    ws = wb.active

    headers = [c.value for c in ws[1]]
    header_index = {
        _normalize_header(name): i for i, name in enumerate(headers) if name
    }

    id_col = next((h for h in PROVIDER_ID_HEADERS if h in header_index), None)
    alias_col = next((h for h in PROVIDER_ALIAS_HEADERS if h in header_index), None)
    notes_col = next((h for h in PROVIDER_NOTES_HEADERS if h in header_index), None)
    active_col = next((h for h in PROVIDER_ACTIVE_HEADERS if h in header_index), None)

    missing = []
    if id_col is None:
        missing.append("ID PROVEEDOR")
    if alias_col is None:
        missing.append("NOMBRE/ALIAS")
    if missing:
        raise ValueError(f"Faltan columnas requeridas: {missing}")

    rows: list[dict] = []
    for r in ws.iter_rows(min_row=2, values_only=True):
        if all(v is None for v in r):
            continue

        provider_id = _cell_to_text(r[header_index[id_col]] if header_index[id_col] < len(r) else None)
        alias = _cell_to_text(r[header_index[alias_col]] if header_index[alias_col] < len(r) else None)
        if not provider_id and not alias:
            continue
        if not provider_id or not alias:
            raise ValueError("Hay filas de proveedores con ID o nombre vacio")

        notes = None
        if notes_col is not None:
            notes = _cell_to_text(r[header_index[notes_col]] if header_index[notes_col] < len(r) else None) or None

        active = True
        if active_col is not None:
            active = _provider_active_value(r[header_index[active_col]] if header_index[active_col] < len(r) else None)

        rows.append(
            {
                "id_proveedor": provider_id,
                "alias": alias,
                "notas": notes,
                "activo": active,
            }
        )

    return rows


def export_audit_to_excel(*, rows: Iterable[dict], out_path: str) -> None:
    rows = list(rows)

    wb = Workbook()
    ws = wb.active
    ws.title = AUDIT_SHEET_NAME
    ws.append(AUDIT_COLUMNS)

    if rows:
        for row in rows:
            ws.append([row.get(col) for col in AUDIT_COLUMNS])
    else:
        ws.append([None for _ in AUDIT_COLUMNS])

    max_row = ws.max_row
    max_col = ws.max_column
    ref = f"{ws.cell(row=1, column=1).coordinate}:{ws.cell(row=max_row, column=max_col).coordinate}"
    table = Table(displayName=AUDIT_TABLE_NAME, ref=ref)
    table.tableStyleInfo = TableStyleInfo(
        name="TableStyleMedium2",
        showRowStripes=True,
        showColumnStripes=False,
    )
    ws.add_table(table)

    header_index = {name: i + 1 for i, name in enumerate(AUDIT_COLUMNS)}
    for col_name, col_idx in header_index.items():
        if col_name in AUDIT_MONEY_COLS:
            for r in range(2, max_row + 1):
                ws.cell(row=r, column=col_idx).number_format = "$ #.##0,00"

    wb.save(out_path)
