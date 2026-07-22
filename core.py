# -*- coding: utf-8 -*-
"""
core.py
Logic inti aplikasi Rekap Stok — dipisah dari UI supaya gampang dites & dipelihara.
Tidak ada print/input di sini, semua fungsi return data / True-False.
"""

import os
import csv
import json
import shutil
from datetime import datetime


class RekapCore:
    def __init__(self, data_dir):
        """data_dir = folder tempat semua file data disimpan
        (di Android akan diarahkan ke App.user_data_dir)."""
        self.data_dir = data_dir
        os.makedirs(data_dir, exist_ok=True)

        self.DB_FILE    = os.path.join(data_dir, "barang.json")
        self.REKAP_FILE = os.path.join(data_dir, "rekap.json")
        self.LOG_FILE   = os.path.join(data_dir, "log_transaksi.json")
        self.EXPORT_PNG = os.path.join(data_dir, "rekap.png")
        self.EXPORT_CSV = os.path.join(data_dir, "rekap.csv")
        self.BACKUP_DIR = os.path.join(data_dir, "backup")

    # ---------- util ----------
    @staticmethod
    def now_str():
        return datetime.now().strftime("%d-%m-%Y %H:%M:%S")

    @staticmethod
    def now_file():
        return datetime.now().strftime("%Y%m%d_%H%M%S")

    @staticmethod
    def safe_int(x, default=0):
        try:
            return int(str(x).replace(".", "").replace(",", ""))
        except Exception:
            return default

    @staticmethod
    def rupiah(n):
        try:
            n = int(n)
        except Exception:
            n = 0
        return "Rp{:,.0f}".format(n).replace(",", ".")

    # ---------- json handler ----------
    def _load_json(self, file, default):
        if not os.path.exists(file):
            self._save_json(file, default)
            return default
        try:
            with open(file, "r", encoding="utf-8") as f:
                return json.load(f)
        except (json.JSONDecodeError, OSError):
            return default

    def _save_json(self, file, data):
        with open(file, "w", encoding="utf-8") as f:
            json.dump(data, f, indent=2, ensure_ascii=False)

    # ---------- database barang ----------
    def db_load(self):
        return self._load_json(self.DB_FILE, {})

    def db_save(self, db):
        self._save_json(self.DB_FILE, db)

    def db_add_or_update(self, bc, nama, harga):
        db = self.db_load()
        db[bc] = {"nama": nama, "harga": int(harga)}
        self.db_save(db)

    def db_get(self, bc):
        return self.db_load().get(bc)

    def db_delete(self, bc):
        db = self.db_load()
        item = db.get(bc)
        if not item:
            return None
        del db[bc]
        self.db_save(db)
        self.log_add("HAPUS", bc, 0, item["nama"])
        return item

    def db_list(self, filter_kw=None):
        db = self.db_load()
        rows = sorted(
            [{"bc": bc, "nama": d["nama"], "harga": d["harga"]} for bc, d in db.items()],
            key=lambda x: x["bc"],
        )
        if filter_kw:
            kw = filter_kw.lower()
            rows = [r for r in rows if kw in r["bc"].lower() or kw in r["nama"].lower()]
        return rows

    # ---------- log transaksi ----------
    def log_load(self):
        return self._load_json(self.LOG_FILE, [])

    def log_add(self, action, bc, qty, nama="", note=""):
        log = self.log_load()
        log.append({
            "waktu": self.now_str(),
            "action": action,
            "bc": bc,
            "nama": nama,
            "qty": qty,
            "note": note,
        })
        if len(log) > 500:
            log = log[-500:]
        self._save_json(self.LOG_FILE, log)

    def log_recent(self, n=20):
        log = self.log_load()
        return log[-n:][::-1]

    # ---------- backup ----------
    def backup_files(self, label="manual"):
        os.makedirs(self.BACKUP_DIR, exist_ok=True)
        ts = self.now_file()
        backed = []
        for src in [self.DB_FILE, self.REKAP_FILE, self.LOG_FILE]:
            if os.path.exists(src):
                base = os.path.splitext(os.path.basename(src))[0]
                ext = os.path.splitext(src)[1]
                dst = os.path.join(self.BACKUP_DIR, f"{base}_{label}_{ts}{ext}")
                shutil.copy2(src, dst)
                backed.append(dst)
        return backed

    def list_backups(self):
        if not os.path.isdir(self.BACKUP_DIR):
            return []
        files = sorted(os.listdir(self.BACKUP_DIR), reverse=True)
        result = []
        for f in files:
            path = os.path.join(self.BACKUP_DIR, f)
            result.append({
                "name": f,
                "size": os.path.getsize(path),
                "mtime": datetime.fromtimestamp(os.path.getmtime(path)).strftime("%d-%m-%Y %H:%M"),
            })
        return result

    # ---------- rekap ----------
    def rekap_load(self):
        return self._load_json(self.REKAP_FILE, {})

    def rekap_save(self, r):
        self._save_json(self.REKAP_FILE, r)

    def rekap_reset(self):
        self.backup_files("pre-reset")
        self.log_add("RESET", "-", 0, note="Rekap direset")
        if os.path.exists(self.REKAP_FILE):
            os.remove(self.REKAP_FILE)

    def rekap_add(self, bc, qty=1, force=False):
        """Return dict {ok, msg, need_confirm, item, current_qty}"""
        qty = int(qty)
        item = self.db_get(bc)
        if not item:
            return {"ok": False, "msg": "Barcode tidak ada di database.", "need_confirm": False}

        rekap = self.rekap_load()
        if bc in rekap and rekap[bc]["qty"] > 0 and not force:
            return {
                "ok": False,
                "need_confirm": True,
                "item": item,
                "current_qty": rekap[bc]["qty"],
                "msg": f"{item['nama']} sudah ada di rekap (qty: {rekap[bc]['qty']}).",
            }

        if bc not in rekap:
            rekap[bc] = {"qty": 0}
        rekap[bc]["qty"] += qty
        self.rekap_save(rekap)
        self.log_add("IN", bc, qty, item["nama"])
        return {
            "ok": True,
            "need_confirm": False,
            "item": item,
            "total_qty": rekap[bc]["qty"],
            "msg": f"{item['nama']} +{qty} unit → total {rekap[bc]['qty']} unit",
        }

    def rekap_kurangi(self, bc, kurang):
        rekap = self.rekap_load()
        db = self.db_load()
        if bc not in rekap:
            return {"ok": False, "msg": "Barcode tidak ada di rekap."}
        cur_qty = rekap[bc]["qty"]
        nama = db.get(bc, {}).get("nama", bc)
        if kurang <= 0 or kurang > cur_qty:
            return {"ok": False, "msg": f"Jumlah tidak valid (stok rekap: {cur_qty})."}

        rekap[bc]["qty"] -= kurang
        deleted = False
        if rekap[bc]["qty"] == 0:
            del rekap[bc]
            deleted = True
        self.rekap_save(rekap)
        self.log_add("OUT", bc, kurang, nama)
        return {"ok": True, "deleted": deleted, "nama": nama,
                "sisa": 0 if deleted else rekap[bc]["qty"]}

    def rekap_hapus_item(self, bc):
        rekap = self.rekap_load()
        db = self.db_load()
        if bc not in rekap:
            return {"ok": False, "msg": "Barcode tidak ada di rekap."}
        nama = db.get(bc, {}).get("nama", bc)
        qty = rekap[bc]["qty"]
        del rekap[bc]
        self.rekap_save(rekap)
        self.log_add("OUT", bc, qty, nama, note="Hapus dari rekap")
        return {"ok": True, "nama": nama}

    def build_rows(self):
        """Baris rekap gabungan dengan data barang. Return (rows, total)"""
        rekap = self.rekap_load()
        db = self.db_load()
        rows = []
        total = 0
        for bc, r in sorted(rekap.items()):
            qty = r.get("qty", 0)
            info = db.get(bc, {})
            nama = info.get("nama", "UNKNOWN")
            harga = info.get("harga", 0)
            subtotal = qty * harga
            total += subtotal
            rows.append({"bc": bc, "nama": nama, "qty": qty, "harga": harga, "subtotal": subtotal})
        return rows, total

    # ---------- export ----------
    def export_csv(self):
        rows, total = self.build_rows()
        if not rows:
            return {"ok": False, "msg": "Rekap kosong."}
        with open(self.EXPORT_CSV, "w", newline="", encoding="utf-8-sig") as f:
            writer = csv.writer(f)
            writer.writerow(["BARCODE", "NAMA", "QTY", "HARGA", "SUBTOTAL"])
            for r in rows:
                writer.writerow([r["bc"], r["nama"], r["qty"], r["harga"], r["subtotal"]])
            writer.writerow([])
            writer.writerow(["", "TOTAL", sum(r["qty"] for r in rows), "", total])
        return {"ok": True, "path": self.EXPORT_CSV, "rows": len(rows)}

    def export_png(self):
        try:
            from PIL import Image, ImageDraw, ImageFont
        except ImportError:
            return {"ok": False, "msg": "Pillow belum terinstall."}

        rows, total = self.build_rows()
        if not rows:
            return {"ok": False, "msg": "Rekap kosong."}

        WIDTH = 1000
        PAD = 20
        HDR_H = 80
        COL_HDR_H = 34
        ROW_H = 40
        FOOTER_H = 46
        n_rows = len(rows)
        HEIGHT = HDR_H + COL_HDR_H + n_rows * ROW_H + FOOTER_H + 10

        X_BC, X_NAMA, X_QTY, X_HARGA, X_SUB = PAD, PAD + 150, WIDTH - 320, WIDTH - 260, WIDTH - 140

        img = Image.new("RGB", (WIDTH, HEIGHT), (240, 243, 250))
        draw = ImageDraw.Draw(img)

        try:
            font_title = ImageFont.truetype("/system/fonts/DroidSans-Bold.ttf", 22)
            font_bold = ImageFont.truetype("/system/fonts/DroidSans-Bold.ttf", 14)
            font_base = ImageFont.truetype("/system/fonts/DroidSans.ttf", 13)
        except Exception:
            font_title = font_bold = font_base = ImageFont.load_default()

        draw.rectangle([0, 0, WIDTH, HDR_H], fill=(18, 26, 56))
        draw.text((PAD, 18), "REKAP BARANG MASUK", fill=(200, 220, 255), font=font_title)
        draw.text((PAD, 50), f"Dicetak: {self.now_str()}", fill=(140, 160, 200), font=font_base)

        y = HDR_H
        draw.rectangle([0, y, WIDTH, y + COL_HDR_H], fill=(38, 50, 90))
        for cx, label in [(X_BC, "BARCODE"), (X_NAMA, "NAMA"), (X_QTY, "QTY"), (X_HARGA, "HARGA"), (X_SUB, "SUBTOTAL")]:
            draw.text((cx, y + 8), label, fill=(210, 230, 255), font=font_bold)

        y += COL_HDR_H
        for i, r in enumerate(rows):
            bg = (245, 248, 255) if i % 2 == 0 else (255, 255, 255)
            draw.rectangle([0, y, WIDTH, y + ROW_H], fill=bg)
            draw.text((X_BC, y + 10), r["bc"], fill=(20, 20, 40), font=font_base)
            nm = r["nama"] if len(r["nama"]) <= 22 else r["nama"][:21] + "…"
            draw.text((X_NAMA, y + 10), nm, fill=(20, 20, 40), font=font_base)
            draw.text((X_QTY, y + 10), str(r["qty"]), fill=(20, 20, 40), font=font_bold)
            draw.text((X_HARGA, y + 10), self.rupiah(r["harga"]), fill=(100, 110, 130), font=font_base)
            draw.text((X_SUB, y + 10), self.rupiah(r["subtotal"]), fill=(30, 120, 60), font=font_bold)
            y += ROW_H

        draw.rectangle([0, y, WIDTH, y + FOOTER_H], fill=(20, 100, 40))
        total_qty = sum(r["qty"] for r in rows)
        draw.text((PAD, y + 12), f"TOTAL: {self.rupiah(total)}   |   {total_qty} pcs",
                   fill=(210, 255, 220), font=font_bold)

        img.save(self.EXPORT_PNG, dpi=(150, 150))
        return {"ok": True, "path": self.EXPORT_PNG}
