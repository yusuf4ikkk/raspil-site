"""Проверка файлов, прикреплённых к заявке."""
import os

from django.conf import settings
from django.core.exceptions import ValidationError
from django.utils.translation import gettext as _

# расширение -> тип проверки содержимого
ALLOWED_EXTENSIONS = {
    ".pdf": "pdf",
    ".dwg": "dwg",
    ".dxf": "text",
    ".txt": "text",
    ".csv": "text",
    ".jpg": "image",
    ".jpeg": "image",
    ".png": "image",
    ".webp": "image",
    ".heic": "heic",
    ".xlsx": "zip",
    ".docx": "zip",
    ".ods": "zip",
    ".odt": "zip",
    ".xls": "ole",
    ".doc": "ole",
}

ACCEPT_ATTR = ",".join(sorted(ALLOWED_EXTENSIONS))
EXTENSIONS_HUMAN = "PDF, DWG, DXF, JPG, PNG, WEBP, HEIC, XLS/XLSX, DOC/DOCX, ODS/ODT, CSV, TXT"


def _head(uploaded, size=8192):
    uploaded.seek(0)
    data = uploaded.read(size)
    uploaded.seek(0)
    return data


def validate_order_file(uploaded):
    max_mb = getattr(settings, "ORDER_FILE_MAX_MB", 15)
    if uploaded.size > max_mb * 1024 * 1024:
        raise ValidationError(_("Файл слишком большой. Максимальный размер — %(mb)s МБ.") % {"mb": max_mb})
    if uploaded.size == 0:
        raise ValidationError(_("Файл пустой."))

    ext = os.path.splitext(uploaded.name)[1].lower()
    kind = ALLOWED_EXTENSIONS.get(ext)
    if not kind:
        raise ValidationError(_("Этот тип файла не поддерживается. Подойдут: %(ext)s.") % {"ext": EXTENSIONS_HUMAN})

    head = _head(uploaded)
    ok = True
    if kind == "pdf":
        ok = head.lstrip()[:5] == b"%PDF-"
    elif kind == "dwg":
        ok = head[:4] == b"AC10"
    elif kind == "zip":
        ok = head[:4] == b"PK\x03\x04"
    elif kind == "ole":
        ok = head[:8] == bytes.fromhex("D0CF11E0A1B11AE1")
    elif kind == "heic":
        ok = head[4:8] == b"ftyp"
    elif kind == "text":
        ok = b"\x00" not in head
    elif kind == "image":
        from PIL import Image, UnidentifiedImageError

        try:
            uploaded.seek(0)
            with Image.open(uploaded) as img:
                img.verify()
        except (UnidentifiedImageError, OSError, SyntaxError, ValueError):
            ok = False
        finally:
            uploaded.seek(0)

    if not ok:
        raise ValidationError(_("Содержимое файла не соответствует его расширению или файл повреждён."))
