#!/usr/bin/env python3
"""Tam 12 adet kalıcı adres kaydı üretir; harici posta kutusu açmaz."""

from __future__ import annotations

import argparse
import csv
import json
import re
import sys
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

MAX_SLOTS = 12
EMAIL_PATTERN = re.compile(
    r"^[A-Za-z0-9.!#$%&'*+/=?^`{|}~-]+@"
    r"[A-Za-z0-9](?:[A-Za-z0-9-]{0,61}[A-Za-z0-9])?"
    r"(?:\.[A-Za-z0-9](?:[A-Za-z0-9-]{0,61}[A-Za-z0-9])?)+$"
)
PREFIX_PATTERN = re.compile(r"^[A-Za-z][A-Za-z0-9_-]{0,31}$")

OUTPUT_JSON = "kalici_mailler_12.json"
OUTPUT_CSV = "kalici_mailler_12.csv"
OUTPUT_TXT = "kalici_mailler_12.txt"
CSV_FIELDS = (
    "slot", "slot_code", "email", "label", "permanent",
    "status", "mode", "created_at", "updated_at",
)


def utc_now_iso() -> str:
    """UTC saatini saniye hassasiyetinde ISO-8601 biçiminde döndürür."""
    return datetime.now(timezone.utc).isoformat(timespec="seconds").replace("+00:00", "Z")


def validate_base_email(base_email: str) -> str:
    """Temel adresi temel sözdizimi ve uzunluk kurallarıyla doğrular."""
    value = (base_email or "").strip()
    if len(value) > 254 or not EMAIL_PATTERN.fullmatch(value) or "@" not in value:
        raise ValueError("Geçersiz temel e-posta adresi. Örnek: kullanici@example.com")

    local, domain = value.rsplit("@", 1)
    if (
        len(local) > 64
        or local.startswith(".")
        or local.endswith(".")
        or ".." in local
        or any(len(label) > 63 for label in domain.split("."))
    ):
        raise ValueError(
            "Geçersiz temel e-posta adresi: yerel bölüm veya alan adı uzunluğu/biçimi uygun değil."
        )
    return value


def validate_prefix(prefix: str) -> str:
    """Adres ön ekini güvenli ASCII karakter kümesiyle doğrular."""
    value = (prefix or "").strip()
    if not PREFIX_PATTERN.fullmatch(value):
        raise ValueError(
            "Geçersiz ön ek. 1-32 karakter olmalı; harfle başlamalı ve "
            "yalnızca İngilizce harf, rakam, tire veya alt çizgi içermelidir."
        )
    return value


def load_existing_records(json_path: Path) -> list[dict[str, Any]]:
    """Önceki kayıtları yükler; yoksa boş liste döndürür."""
    if not json_path.exists():
        return []
    try:
        data = json.loads(json_path.read_text(encoding="utf-8"))
    except (json.JSONDecodeError, OSError) as exc:
        raise ValueError(f"Mevcut JSON dosyası okunamadı: {exc}") from exc

    if not isinstance(data, list):
        raise ValueError("Mevcut JSON dosyasının kök verisi bir liste olmalıdır.")
    if len(data) != MAX_SLOTS:
        raise ValueError(f"Mevcut JSON tam {MAX_SLOTS} kayıt içermelidir.")
    slots: set[int] = set()
    for item in data:
        if not isinstance(item, dict):
            raise ValueError("Mevcut JSON içindeki her kayıt bir nesne olmalıdır.")
        slot = item.get("slot")
        if isinstance(slot, bool) or not isinstance(slot, int) or not 1 <= slot <= MAX_SLOTS:
            raise ValueError("Mevcut JSON içinde geçersiz slot numarası bulundu.")
        if slot in slots:
            raise ValueError("Mevcut JSON içinde yinelenen slot numarası bulundu.")
        slots.add(slot)
        if not isinstance(item.get("email"), str) or not item["email"]:
            raise ValueError("Mevcut JSON içinde e-posta adresi eksik veya geçersiz.")
        if not isinstance(item.get("created_at"), str) or not item["created_at"]:
            raise ValueError("Mevcut JSON içinde created_at alanı eksik veya geçersiz.")
    if slots != set(range(1, MAX_SLOTS + 1)):
        raise ValueError("Mevcut JSON slotları 1'den 12'ye eksiksiz olmalıdır.")
    return data


def build_twelve_permanent_addresses(
    base_email: str,
    prefix: str = "kutu",
    mode: str = "plus_alias",
    existing_records: list[dict[str, Any]] | None = None,
) -> list[dict[str, Any]]:
    """Tam 12 adres kaydı üretir; sağlayıcı hesabı veya posta kutusu oluşturmaz."""
    base_email = validate_base_email(base_email)
    prefix = validate_prefix(prefix)
    if mode not in {"plus_alias", "domain_template"}:
        raise ValueError("Geçersiz mod. 'plus_alias' veya 'domain_template' kullanın.")

    local_part, domain = base_email.rsplit("@", 1)
    if mode == "plus_alias" and len(local_part) + 1 + len(prefix) + 3 > 64:
        raise ValueError(
            "Temel e-posta adresinin yerel bölümü bu ön ekle birlikte 64 karakter sınırını aşıyor."
        )
    old_by_slot = {
        item["slot"]: item
        for item in (existing_records or [])
        if isinstance(item, dict)
        and isinstance(item.get("slot"), int)
        and 1 <= item["slot"] <= MAX_SLOTS
    }

    now = utc_now_iso()
    records: list[dict[str, Any]] = []
    for slot in range(1, MAX_SLOTS + 1):
        slot_code = f"#{slot:02d}"
        address = (
            f"{local_part}+{prefix}-{slot:02d}@{domain}"
            if mode == "plus_alias"
            else f"{prefix}-{slot:02d}@{domain}"
        )

        previous = old_by_slot.get(slot, {})
        # Başka bir temel adres/ön ek/mod kullanıldığında eski kayıt yeni adrese taşınmaz.
        same_identity = previous.get("email") == address
        created_at = previous.get("created_at") if same_identity else None
        label = previous.get("label") if same_identity else None

        records.append({
            "slot": slot,
            "slot_code": slot_code,
            "email": address,
            "label": label or f"{prefix} {slot_code}",
            "permanent": True,
            "status": "ACTIVE",
            "mode": mode,
            "created_at": created_at or now,
            "updated_at": now,
        })

    assert len(records) == MAX_SLOTS, "Üretilen adres sayısı tam 12 olmalıdır."
    assert [r["slot"] for r in records] == list(range(1, MAX_SLOTS + 1))
    return records


def write_outputs(records: list[dict[str, Any]], out_dir: Path) -> tuple[Path, Path, Path]:
    """12 kaydı JSON, CSV ve TXT olarak geçici dosyalar üzerinden yazar."""
    if len(records) != MAX_SLOTS:
        raise ValueError(f"Tam olarak {MAX_SLOTS} kayıt yazılmalıdır; gelen: {len(records)}")
    if [r.get("slot") for r in records] != list(range(1, MAX_SLOTS + 1)):
        raise ValueError("Kayıt slotları 1'den 12'ye sıralı ve benzersiz olmalıdır.")

    out_dir.mkdir(parents=True, exist_ok=True)
    paths = (
        out_dir / OUTPUT_JSON,
        out_dir / OUTPUT_CSV,
        out_dir / OUTPUT_TXT,
    )
    json_path, csv_path, txt_path = paths
    json_tmp = json_path.with_suffix(json_path.suffix + ".tmp")
    csv_tmp = csv_path.with_suffix(csv_path.suffix + ".tmp")
    txt_tmp = txt_path.with_suffix(txt_path.suffix + ".tmp")

    json_tmp.write_text(
        json.dumps(records, ensure_ascii=False, indent=2) + "\n",
        encoding="utf-8",
    )
    with csv_tmp.open("w", encoding="utf-8-sig", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=CSV_FIELDS, extrasaction="ignore")
        writer.writeheader()
        writer.writerows(records)
    txt_tmp.write_text(
        "\n".join(str(record["email"]) for record in records) + "\n",
        encoding="utf-8",
    )

    json_tmp.replace(json_path)
    csv_tmp.replace(csv_path)
    txt_tmp.replace(txt_path)
    return paths


def parse_args(argv: list[str] | None = None) -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="Tam 12 adres kaydı oluşturur; gerçek posta kutusu açmaz."
    )
    parser.add_argument("--base-email", required=True, help="Temel e-posta adresi")
    parser.add_argument("--prefix", default="kutu", help="Adres ön eki (varsayılan: kutu)")
    parser.add_argument(
        "--mode", choices=("plus_alias", "domain_template"),
        default="plus_alias", help="Adres oluşturma yöntemi",
    )
    parser.add_argument("--out-dir", default="data", help="Çıktı dizini")
    return parser.parse_args(argv)


def main(argv: list[str] | None = None) -> int:
    try:
        args = parse_args(argv)
        out_dir = Path(args.out_dir)
        existing = load_existing_records(out_dir / OUTPUT_JSON)
        records = build_twelve_permanent_addresses(
            args.base_email, args.prefix, args.mode, existing
        )
        paths = write_outputs(records, out_dir)
        print(f"Başarılı: tam {len(records)} adres kaydı oluşturuldu.")
        for path in paths:
            print(f"Dosya: {path}")
        print("Bilgi: Bu işlem harici sağlayıcıda posta kutusu veya hesap oluşturmaz.")
        return 0
    except ValueError as exc:
        print(f"HATA: {exc}", file=sys.stderr)
        return 2
    except OSError as exc:
        print(f"HATA: Dosya işlemi başarısız: {exc}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
