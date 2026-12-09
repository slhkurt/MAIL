"""12 adres kayıt sistemi için otomatik testler."""

import csv
import json
import tempfile
import unittest
from pathlib import Path

from scripts.generate_12_mails import (
    MAX_SLOTS,
    build_twelve_permanent_addresses,
    main,
    load_existing_records,
    validate_base_email,
    validate_prefix,
    write_outputs,
)


class KaliciMailUreticiTestleri(unittest.TestCase):
    def test_plus_alias_tam_12_slot_ve_durum_uretimi(self):
        records = build_twelve_permanent_addresses("ornek@example.com", "kutu", "plus_alias")
        self.assertEqual(len(records), 12)
        self.assertEqual([r["slot_code"] for r in records], [f"#{i:02d}" for i in range(1, 13)])
        self.assertEqual(records[0]["email"], "ornek+kutu-01@example.com")
        self.assertEqual(records[-1]["email"], "ornek+kutu-12@example.com")
        self.assertTrue(all(r["permanent"] is True and r["status"] == "ACTIVE" for r in records))

    def test_domain_template_tam_12_slot_uretimi(self):
        records = build_twelve_permanent_addresses("ornek@example.com", "arsiv", "domain_template")
        self.assertEqual(len(records), MAX_SLOTS)
        self.assertEqual(records[0]["email"], "arsiv-01@example.com")
        self.assertEqual(records[-1]["email"], "arsiv-12@example.com")

    def test_ayni_adres_tekrarinda_created_at_ve_label_korunur(self):
        old = build_twelve_permanent_addresses("ornek@example.com")
        old[0]["created_at"] = "2020-01-01T00:00:00Z"
        old[0]["updated_at"] = "2020-01-01T00:00:00Z"
        old[0]["label"] = "Özel etiket"
        new = build_twelve_permanent_addresses("ornek@example.com", existing_records=old)
        self.assertEqual(new[0]["created_at"], "2020-01-01T00:00:00Z")
        self.assertEqual(new[0]["label"], "Özel etiket")
        self.assertNotEqual(new[0]["updated_at"], "2020-01-01T00:00:00Z")

    def test_kimlik_degisince_eski_olusturma_tarihi_tasinmaz(self):
        old = build_twelve_permanent_addresses("ornek@example.com")
        old[0]["created_at"] = "2020-01-01T00:00:00Z"
        new = build_twelve_permanent_addresses("baska@example.com", existing_records=old)
        self.assertNotEqual(new[0]["created_at"], "2020-01-01T00:00:00Z")
        self.assertEqual(new[0]["email"], "baska+kutu-01@example.com")

    def test_gecersiz_eposta_ve_prefix_value_error_uret(self):
        for address in ("hatalı", ".nokta@example.com", "a..b@example.com", "x@y"):
            with self.subTest(address=address), self.assertRaises(ValueError):
                validate_base_email(address)
        for prefix in ("", "boşluk içerir", "1ilebaşlar", "şapkalı"):
            with self.subTest(prefix=prefix), self.assertRaises(ValueError):
                validate_prefix(prefix)

    def test_main_json_csv_txt_dosyalarini_12_kayitla_olusturur(self):
        with tempfile.TemporaryDirectory() as temp_dir:
            out = Path(temp_dir) / "data"
            code = main([
                "--base-email", "ornek@example.com", "--prefix", "kutu",
                "--mode", "plus_alias", "--out-dir", str(out),
            ])
            self.assertEqual(code, 0)
            records = json.loads((out / "kalici_mailler_12.json").read_text(encoding="utf-8"))
            with (out / "kalici_mailler_12.csv").open(encoding="utf-8-sig", newline="") as f:
                csv_records = list(csv.DictReader(f))
            txt_records = (out / "kalici_mailler_12.txt").read_text(encoding="utf-8").splitlines()
            self.assertEqual((len(records), len(csv_records), len(txt_records)), (12, 12, 12))

    def test_gecersiz_girdi_main_icin_sifirdan_farkli_kod(self):
        with tempfile.TemporaryDirectory() as temp_dir:
            self.assertEqual(main(["--base-email", "hatalı", "--out-dir", temp_dir]), 2)

    def test_plus_alias_64_karakter_sinirini_kontrol_eder(self):
        long_local = "a" * 30
        with self.assertRaises(ValueError):
            build_twelve_permanent_addresses(
                f"{long_local}@example.com", prefix="p" * 32, mode="plus_alias"
            )

    def test_yazici_12den_farkli_kaydi_reddeder(self):
        with tempfile.TemporaryDirectory() as temp_dir:
            with self.assertRaises(ValueError):
                write_outputs([], Path(temp_dir))

    def test_yazici_siralanmamis_slotlari_reddeder(self):
        records = build_twelve_permanent_addresses("ornek@example.com")
        records[0], records[1] = records[1], records[0]
        with tempfile.TemporaryDirectory() as temp_dir:
            with self.assertRaises(ValueError):
                write_outputs(records, Path(temp_dir))

    def test_bozuk_mevcut_json_kokunu_reddeder(self):
        with tempfile.TemporaryDirectory() as temp_dir:
            path = Path(temp_dir) / "kalici_mailler_12.json"
            path.write_text('{"yanlis": true}', encoding="utf-8")
            with self.assertRaises(ValueError):
                load_existing_records(path)

    def test_bozuk_mevcut_json_syntaxini_reddeder(self):
        with tempfile.TemporaryDirectory() as temp_dir:
            path = Path(temp_dir) / "kalici_mailler_12.json"
            path.write_text('[bozuk json', encoding="utf-8")
            with self.assertRaises(ValueError):
                load_existing_records(path)

    def test_eksik_mevcut_kayitlari_reddeder(self):
        with tempfile.TemporaryDirectory() as temp_dir:
            path = Path(temp_dir) / "kalici_mailler_12.json"
            path.write_text("[]", encoding="utf-8")
            with self.assertRaises(ValueError):
                load_existing_records(path)

    def test_tekrarlanan_slotlari_olan_mevcut_kayitlari_reddeder(self):
        records = build_twelve_permanent_addresses("ornek@example.com")
        records[1]["slot"] = records[0]["slot"]
        with tempfile.TemporaryDirectory() as temp_dir:
            path = Path(temp_dir) / "kalici_mailler_12.json"
            path.write_text(json.dumps(records), encoding="utf-8")
            with self.assertRaises(ValueError):
                load_existing_records(path)

    def test_mevcut_kayitta_eposta_eksikse_reddeder(self):
        records = build_twelve_permanent_addresses("ornek@example.com")
        records[0]["email"] = ""
        with tempfile.TemporaryDirectory() as temp_dir:
            path = Path(temp_dir) / "kalici_mailler_12.json"
            path.write_text(json.dumps(records), encoding="utf-8")
            with self.assertRaises(ValueError):
                load_existing_records(path)

    def test_mevcut_kayitta_bool_slot_reddedilir(self):
        records = build_twelve_permanent_addresses("ornek@example.com")
        records[0]["slot"] = True
        with tempfile.TemporaryDirectory() as temp_dir:
            path = Path(temp_dir) / "kalici_mailler_12.json"
            path.write_text(json.dumps(records), encoding="utf-8")
            with self.assertRaises(ValueError):
                load_existing_records(path)


if __name__ == "__main__":
    unittest.main()
