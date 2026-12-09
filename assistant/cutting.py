"""Расчёт раскроя листового материала (ЛДСП, МДФ, ДВП, фанера).

Гильотинная укладка: каждый рез проходит через весь кусок насквозь — так режет
форматно-раскроечный станок. Алгоритм — «лучшее совпадение по короткой стороне»
со свободными прямоугольниками (Jylänki, 2010). Результат — оценка, а не карта
для станка: оператор может разложить детали плотнее вручную.

Модуль ничего не знает о Django и сети — его используют и калькулятор на сайте,
и ИИ-консультант (как инструмент calculate_cutting).
"""
from __future__ import annotations

from dataclasses import dataclass, field

# Стандартные форматы листов, которые чаще всего встречаются на рынке Бишкека.
# Длина × ширина, мм. Владелец может поменять список в settings.CUTTING_SHEET_FORMATS.
DEFAULT_SHEET_FORMATS = [
    {"key": "2800x2070", "length": 2800, "width": 2070},
    {"key": "2750x1830", "length": 2750, "width": 1830},
    {"key": "3500x1750", "length": 3500, "width": 1750},
    {"key": "2440x1220", "length": 2440, "width": 1220},
]
DEFAULT_KERF_MM = 4      # ширина пропила пилы
DEFAULT_TRIM_MM = 10     # обрезка заводской кромки листа с каждой стороны

MAX_PART_TYPES = 60
MAX_TOTAL_PARTS = 1000
MAX_SHEETS_IN_LAYOUT = 40
MIN_PART_MM = 20
MAX_SHEET_MM = 6000


class CuttingError(ValueError):
    """Некорректные входные данные — текст можно показать пользователю."""


@dataclass
class Part:
    index: int          # номер строки во входном списке (для цвета на схеме)
    name: str
    length: int
    width: int
    qty: int
    can_rotate: bool = True
    edge_long: int = 0
    edge_short: int = 0


@dataclass
class _Rect:
    x: int
    y: int
    w: int
    h: int


@dataclass
class _Sheet:
    free: list = field(default_factory=list)
    placed: list = field(default_factory=list)
    cut_mm: int = 0


def _to_int(value, name, minimum, maximum):
    try:
        number = float(value)
    except (TypeError, ValueError):
        raise CuttingError(f"{name}: нужно число") from None
    if number != number or number < minimum or number > maximum:  # NaN или вне диапазона
        raise CuttingError(f"{name}: допустимо от {minimum} до {maximum}")
    return int(round(number))


def parse_parts(raw_parts) -> list[Part]:
    if not isinstance(raw_parts, list) or not raw_parts:
        raise CuttingError("Список деталей пуст")
    if len(raw_parts) > MAX_PART_TYPES:
        raise CuttingError(f"Не больше {MAX_PART_TYPES} видов деталей за один расчёт")
    parts = []
    total = 0
    for i, raw in enumerate(raw_parts):
        if not isinstance(raw, dict):
            raise CuttingError("Каждая деталь — объект с размерами")
        label = f"Деталь {i + 1}"
        length = _to_int(raw.get("length_mm", raw.get("length")), f"{label}, длина", MIN_PART_MM, MAX_SHEET_MM)
        width = _to_int(raw.get("width_mm", raw.get("width")), f"{label}, ширина", MIN_PART_MM, MAX_SHEET_MM)
        qty = _to_int(raw.get("qty", 1), f"{label}, количество", 1, MAX_TOTAL_PARTS)
        if width > length:
            length, width = width, length
        total += qty
        if total > MAX_TOTAL_PARTS:
            raise CuttingError(f"Не больше {MAX_TOTAL_PARTS} деталей за один расчёт")
        name = str(raw.get("name") or "").strip()[:40]
        parts.append(Part(
            index=i,
            name=name,
            length=length,
            width=width,
            qty=qty,
            can_rotate=raw.get("can_rotate", True) is not False,
            edge_long=_to_int(raw.get("edge_long", 0), f"{label}, кромка по длине", 0, 2),
            edge_short=_to_int(raw.get("edge_short", 0), f"{label}, кромка по ширине", 0, 2),
        ))
    return parts


def _place(sheet: _Sheet, w: int, h: int, allow_rotate: bool):
    """Ищет свободный прямоугольник: возвращает (оценка, индекс, повернуть?) или None."""
    best = None
    for i, r in enumerate(sheet.free):
        for rotated in ((False, True) if allow_rotate and w != h else (False,)):
            pw, ph = (h, w) if rotated else (w, h)
            if pw <= r.w and ph <= r.h:
                score = (min(r.w - pw, r.h - ph), max(r.w - pw, r.h - ph))
                if best is None or score < best[0]:
                    best = (score, i, rotated)
    return best


def _split(sheet: _Sheet, i: int, pw: int, ph: int):
    """Кладёт деталь в угол свободного куска и режет остаток двумя гильотинными резами."""
    r = sheet.free.pop(i)
    right_w, top_h = r.w - pw, r.h - ph
    # Первый рез — по короткому остатку: остаётся более крупный цельный кусок.
    if right_w < top_h:
        # Рез поперёк всего куска, затем отрезаем деталь от полосы.
        if top_h > 0:
            sheet.free.append(_Rect(r.x, r.y + ph, r.w, top_h))
            sheet.cut_mm += r.w
        if right_w > 0:
            sheet.free.append(_Rect(r.x + pw, r.y, right_w, ph))
            sheet.cut_mm += ph
    else:
        if right_w > 0:
            sheet.free.append(_Rect(r.x + pw, r.y, right_w, r.h))
            sheet.cut_mm += r.h
        if top_h > 0:
            sheet.free.append(_Rect(r.x, r.y + ph, pw, top_h))
            sheet.cut_mm += pw
    return r.x, r.y


def calculate(parts_raw, sheet_length=2800, sheet_width=2070, kerf=DEFAULT_KERF_MM, trim=DEFAULT_TRIM_MM) -> dict:
    """Раскладывает детали по листам. Размеры — в миллиметрах.

    Пропил учитывается так: каждая деталь занимает (размер + пропил), а рабочее поле
    листа увеличено на один пропил — последней детали у края пропил не нужен.
    """
    sheet_length = _to_int(sheet_length, "Длина листа", 300, MAX_SHEET_MM)
    sheet_width = _to_int(sheet_width, "Ширина листа", 300, MAX_SHEET_MM)
    if sheet_width > sheet_length:
        sheet_length, sheet_width = sheet_width, sheet_length
    kerf = _to_int(kerf, "Пропил", 0, 10)
    trim = _to_int(trim, "Обрезка кромки", 0, 50)
    parts = parse_parts(parts_raw)

    usable_l = sheet_length - 2 * trim
    usable_w = sheet_width - 2 * trim
    unfit = []
    queue = []
    for p in parts:
        fits = (p.length <= usable_l and p.width <= usable_w) or (
            p.can_rotate and p.length <= usable_w and p.width <= usable_l
        )
        if not fits:
            unfit.append({"index": p.index, "name": p.name, "length": p.length, "width": p.width, "qty": p.qty})
            continue
        queue.extend([p] * p.qty)
    # Сначала крупные детали: так меньше обрезков.
    queue.sort(key=lambda p: (p.length * p.width, p.length), reverse=True)

    sheets: list[_Sheet] = []
    for p in queue:
        w, h = p.length + kerf, p.width + kerf
        choice = None
        for sheet in sheets:
            found = _place(sheet, w, h, p.can_rotate)
            if found and (choice is None or found[0] < choice[0]):
                choice = (found[0], sheet, found[1], found[2])
        if choice is None:
            sheet = _Sheet(free=[_Rect(0, 0, usable_l + kerf, usable_w + kerf)])
            sheets.append(sheet)
            found = _place(sheet, w, h, p.can_rotate)
            choice = (found[0], sheet, found[1], found[2])
        _, sheet, i, rotated = choice
        pw, ph = (h, w) if rotated else (w, h)
        x, y = _split(sheet, i, pw, ph)
        sheet.placed.append({
            "x": x + trim, "y": y + trim,
            "w": pw - kerf, "h": ph - kerf,
            "part": p.index, "rotated": rotated,
        })

    parts_area = sum(p.length * p.width * p.qty for p in parts if not any(u["index"] == p.index for u in unfit))
    sheet_area = sheet_length * sheet_width
    used_sheets = len(sheets)
    utilization = round(100 * parts_area / (sheet_area * used_sheets), 1) if used_sheets else 0.0
    # Резы: внутренние гильотинные + обрезка кромок листа (4 стороны).
    cut_mm = sum(s.cut_mm for s in sheets) + used_sheets * (2 * sheet_length + 2 * sheet_width if trim else 0)
    edge_mm = sum(p.qty * (p.edge_long * p.length + p.edge_short * p.width) for p in parts if not any(u["index"] == p.index for u in unfit))
    placed_count = sum(len(s.placed) for s in sheets)

    return {
        "sheet": {"length": sheet_length, "width": sheet_width, "kerf": kerf, "trim": trim},
        "sheets_needed": used_sheets,
        "parts_total": placed_count,
        "parts_area_m2": round(parts_area / 1e6, 2),
        "material_area_m2": round(sheet_area * used_sheets / 1e6, 2),
        "utilization_percent": utilization,
        "cut_length_m": round(cut_mm / 1000, 1),
        "edge_banding_m": round(edge_mm / 1000, 1),
        "last_sheet_fill_percent": _fill(sheets[-1], sheet_area) if sheets else 0,
        "unfit_parts": unfit,
        "parts": [
            {"index": p.index, "name": p.name, "length": p.length, "width": p.width, "qty": p.qty}
            for p in parts
        ],
        "layout": [{"parts": s.placed} for s in sheets[:MAX_SHEETS_IN_LAYOUT]],
    }


def _fill(sheet: _Sheet, sheet_area: int) -> float:
    return round(100 * sum(r["w"] * r["h"] for r in sheet.placed) / sheet_area, 1)


def summary_for_model(result: dict) -> dict:
    """Короткая версия результата для ИИ — без координат деталей."""
    return {k: v for k, v in result.items() if k not in ("layout", "parts")}
