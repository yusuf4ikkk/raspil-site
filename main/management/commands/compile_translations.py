"""
Компиляция переводов интерфейса (locale/*/LC_MESSAGES/django.po → django.mo).

    python manage.py compile_translations

Работает без GNU gettext (на Windows его обычно нет), поэтому вместо
стандартной compilemessages используйте эту команду после правки .po-файлов.
"""
import ast
import struct
from pathlib import Path

from django.conf import settings
from django.core.management.base import BaseCommand


def parse_po(path):
    """Возвращает словарь {msgid: msgstr}. Пустые и fuzzy-переводы пропускаются."""
    messages = {}
    msgid = msgstr = None
    section = None
    fuzzy = False

    def flush():
        nonlocal msgid, msgstr, fuzzy
        if msgid is not None and msgstr is not None and (msgstr or msgid == "") and not fuzzy:
            messages[msgid] = msgstr
        msgid = msgstr = None
        fuzzy = False

    for raw in Path(path).read_text(encoding="utf-8").splitlines():
        line = raw.strip()
        if not line:
            flush()
            section = None
            continue
        if line.startswith("#,") and "fuzzy" in line:
            fuzzy = True
            continue
        if line.startswith("#"):
            continue
        if line.startswith("msgid "):
            if msgid is not None and msgstr is not None:
                flush()
            msgid = ast.literal_eval(line[6:])
            section = "id"
        elif line.startswith("msgstr "):
            msgstr = ast.literal_eval(line[7:])
            section = "str"
        elif line.startswith('"'):
            value = ast.literal_eval(line)
            if section == "id":
                msgid += value
            elif section == "str":
                msgstr += value
    flush()
    return messages


def write_mo(messages, path):
    """Формат GNU .mo (little-endian), ключи отсортированы."""
    keys = sorted(messages)
    ids = [k.encode("utf-8") for k in keys]
    strs = [messages[k].encode("utf-8") for k in keys]
    n = len(keys)
    keystart = 7 * 4 + 16 * n
    id_offsets, str_offsets = [], []
    id_blob = b""
    for b in ids:
        id_offsets.append((len(b), keystart + len(id_blob)))
        id_blob += b + b"\0"
    valuestart = keystart + len(id_blob)
    str_blob = b""
    for b in strs:
        str_offsets.append((len(b), valuestart + len(str_blob)))
        str_blob += b + b"\0"
    out = struct.pack("<7I", 0x950412DE, 0, n, 7 * 4, 7 * 4 + 8 * n, 0, 0)
    for length, offset in id_offsets:
        out += struct.pack("<2I", length, offset)
    for length, offset in str_offsets:
        out += struct.pack("<2I", length, offset)
    Path(path).write_bytes(out + id_blob + str_blob)


class Command(BaseCommand):
    help = "Компилирует .po-файлы переводов в .mo без GNU gettext."

    def handle(self, *args, **options):
        found = False
        for base in settings.LOCALE_PATHS:
            for po in sorted(Path(base).glob("*/LC_MESSAGES/*.po")):
                found = True
                messages = parse_po(po)
                write_mo(messages, po.with_suffix(".mo"))
                self.stdout.write(f"  {po.relative_to(settings.BASE_DIR)}: {len(messages) - 1} строк")
        if not found:
            self.stdout.write(self.style.WARNING("Файлы .po не найдены."))
        else:
            self.stdout.write(self.style.SUCCESS("Готово."))
