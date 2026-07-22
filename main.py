# -*- coding: utf-8 -*-
from kivy.app import App
from kivy.uix.screenmanager import ScreenManager, Screen, SlideTransition
from kivy.uix.boxlayout import BoxLayout
from kivy.uix.gridlayout import GridLayout
from kivy.uix.label import Label
from kivy.uix.popup import Popup
from kivy.uix.scrollview import ScrollView
from kivy.metrics import dp
from kivy.lang import Builder
from kivy.clock import Clock
import os

from core import RekapCore

Builder.load_file("rekap.kv")


def show_popup(title, msg, on_dismiss=None):
    content = BoxLayout(orientation="vertical", spacing=dp(10), padding=dp(10))
    content.add_widget(Label(text=msg))
    from kivy.uix.button import Button
    btn = Button(text="OK", size_hint_y=None, height=dp(44))
    content.add_widget(btn)
    popup = Popup(title=title, content=content, size_hint=(0.85, 0.4))
    btn.bind(on_release=popup.dismiss)
    if on_dismiss:
        popup.bind(on_dismiss=lambda *a: on_dismiss())
    popup.open()
    return popup


def confirm_popup(title, msg, on_yes):
    from kivy.uix.button import Button
    content = BoxLayout(orientation="vertical", spacing=dp(10), padding=dp(10))
    content.add_widget(Label(text=msg))
    row = BoxLayout(size_hint_y=None, height=dp(44), spacing=dp(10))
    btn_yes = Button(text="Ya")
    btn_no = Button(text="Batal")
    row.add_widget(btn_no)
    row.add_widget(btn_yes)
    content.add_widget(row)
    popup = Popup(title=title, content=content, size_hint=(0.85, 0.4))
    btn_yes.bind(on_release=lambda *a: (popup.dismiss(), on_yes()))
    btn_no.bind(on_release=popup.dismiss)
    popup.open()


# ===============================
# MENU UTAMA
# ===============================
class MenuScreen(Screen):
    pass


# ===============================
# INPUT MANUAL
# ===============================
class InputScreen(Screen):
    def submit(self):
        app = App.get_running_app()
        core = app.core
        bc = self.ids.bc_input.text.strip()
        qty_str = self.ids.qty_input.text.strip()

        if not bc:
            show_popup("Error", "Barcode tidak boleh kosong.")
            return

        item = core.db_get(bc)
        if not item:
            self._prompt_new_item(bc, qty_str)
            return

        qty = core.safe_int(qty_str, 1)
        self._do_add(bc, qty)

    def _do_add(self, bc, qty, force=False):
        app = App.get_running_app()
        core = app.core
        res = core.rekap_add(bc, qty, force=force)
        if res.get("need_confirm"):
            confirm_popup(
                "Sudah ada di rekap",
                res["msg"] + "\nTetap tambah?",
                lambda: self._do_add(bc, qty, force=True),
            )
            return
        if res["ok"]:
            show_popup("Berhasil", res["msg"])
            self.ids.bc_input.text = ""
            self.ids.qty_input.text = ""
        else:
            show_popup("Gagal", res["msg"])

    def _prompt_new_item(self, bc, qty_str):
        app = App.get_running_app()
        core = app.core

        content = BoxLayout(orientation="vertical", spacing=dp(8), padding=dp(10))
        content.add_widget(Label(text=f"Barcode '{bc}' belum ada.\nDaftarkan barang baru:",
                                  size_hint_y=None, height=dp(50)))
        from kivy.uix.textinput import TextInput
        from kivy.uix.button import Button
        nama_in = TextInput(hint_text="Nama barang", multiline=False, size_hint_y=None, height=dp(44))
        harga_in = TextInput(hint_text="Harga", multiline=False, input_filter="int",
                              size_hint_y=None, height=dp(44))
        content.add_widget(nama_in)
        content.add_widget(harga_in)
        row = BoxLayout(size_hint_y=None, height=dp(44), spacing=dp(10))
        btn_ok = Button(text="Simpan")
        btn_cancel = Button(text="Batal")
        row.add_widget(btn_cancel)
        row.add_widget(btn_ok)
        content.add_widget(row)

        popup = Popup(title="Barang Baru", content=content, size_hint=(0.9, 0.55))

        def save(*a):
            nama = nama_in.text.strip()
            harga = core.safe_int(harga_in.text.strip(), 0)
            if not nama:
                return
            core.db_add_or_update(bc, nama, harga)
            core.log_add("EDIT", bc, 0, nama, note="Barang baru didaftarkan")
            popup.dismiss()
            qty = core.safe_int(qty_str, 1)
            self._do_add(bc, qty)

        btn_ok.bind(on_release=save)
        btn_cancel.bind(on_release=popup.dismiss)
        popup.open()


# ===============================
# LIHAT REKAP
# ===============================
class RekapScreen(Screen):
    def on_pre_enter(self, *a):
        self.refresh()

    def refresh(self):
        core = App.get_running_app().core
        rows, total = core.build_rows()
        box = self.ids.rekap_list
        box.clear_widgets()

        if not rows:
            box.add_widget(Label(text="Rekap masih kosong.", size_hint_y=None, height=dp(44)))
            self.ids.total_label.text = ""
            return

        for r in rows:
            line = f"[b]{r['nama']}[/b]  ({r['bc']})\nQty: {r['qty']}  x {core.rupiah(r['harga'])} = {core.rupiah(r['subtotal'])}"
            lbl = Label(text=line, markup=True, size_hint_y=None, height=dp(60),
                        halign="left", valign="middle")
            lbl.bind(size=lambda w, *a: setattr(w, "text_size", (w.width, None)))
            box.add_widget(lbl)

        total_qty = sum(r["qty"] for r in rows)
        self.ids.total_label.text = f"Total: {len(rows)} item · {total_qty} pcs · {core.rupiah(total)}"

    def export_csv(self):
        core = App.get_running_app().core
        res = core.export_csv()
        if res["ok"]:
            show_popup("Sukses", f"CSV tersimpan:\n{res['path']}")
        else:
            show_popup("Gagal", res["msg"])

    def export_png(self):
        core = App.get_running_app().core
        res = core.export_png()
        if res["ok"]:
            show_popup("Sukses", f"PNG tersimpan:\n{res['path']}")
        else:
            show_popup("Gagal", res["msg"])

    def reset_rekap(self):
        core = App.get_running_app().core

        def do_reset():
            core.rekap_reset()
            self.refresh()
            show_popup("Selesai", "Rekap sudah direset (backup otomatis dibuat).")

        confirm_popup("Reset Rekap", "Ini akan menghapus semua rekap!\nYakin?", do_reset)


# ===============================
# DATABASE BARANG
# ===============================
class DbScreen(Screen):
    def on_pre_enter(self, *a):
        self.refresh()

    def refresh(self, filter_kw=None):
        core = App.get_running_app().core
        rows = core.db_list(filter_kw)
        box = self.ids.db_list
        box.clear_widgets()

        if not rows:
            box.add_widget(Label(text="Tidak ada data.", size_hint_y=None, height=dp(44)))
            return

        for r in rows:
            line = f"[b]{r['nama']}[/b]\n{r['bc']}  ·  {core.rupiah(r['harga'])}"
            lbl = Label(text=line, markup=True, size_hint_y=None, height=dp(56),
                        halign="left", valign="middle")
            lbl.bind(size=lambda w, *a: setattr(w, "text_size", (w.width, None)))
            box.add_widget(lbl)

    def search(self):
        kw = self.ids.search_input.text.strip()
        self.refresh(kw or None)


# ===============================
# LOG TRANSAKSI
# ===============================
class LogScreen(Screen):
    def on_pre_enter(self, *a):
        self.refresh()

    def refresh(self):
        core = App.get_running_app().core
        entries = core.log_recent(30)
        box = self.ids.log_list
        box.clear_widgets()

        if not entries:
            box.add_widget(Label(text="Log kosong.", size_hint_y=None, height=dp(44)))
            return

        for e in entries:
            line = f"[b]{e.get('action')}[/b]  {e.get('nama','')} ({e.get('bc','')})  qty:{e.get('qty')}\n{e.get('waktu')}"
            lbl = Label(text=line, markup=True, size_hint_y=None, height=dp(56),
                        halign="left", valign="middle")
            lbl.bind(size=lambda w, *a: setattr(w, "text_size", (w.width, None)))
            box.add_widget(lbl)


# ===============================
# BACKUP
# ===============================
class BackupScreen(Screen):
    def on_pre_enter(self, *a):
        self.refresh()

    def refresh(self):
        core = App.get_running_app().core
        backups = core.list_backups()
        box = self.ids.backup_list
        box.clear_widgets()
        if not backups:
            box.add_widget(Label(text="Belum ada backup.", size_hint_y=None, height=dp(44)))
            return
        for b in backups:
            line = f"{b['name']}\n{b['size']} B · {b['mtime']}"
            lbl = Label(text=line, size_hint_y=None, height=dp(50), halign="left", valign="middle")
            lbl.bind(size=lambda w, *a: setattr(w, "text_size", (w.width, None)))
            box.add_widget(lbl)

    def do_backup(self):
        core = App.get_running_app().core
        backed = core.backup_files("manual")
        if backed:
            show_popup("Sukses", f"{len(backed)} file dibackup.")
        else:
            show_popup("Info", "Tidak ada file untuk dibackup.")
        self.refresh()


class RekapApp(App):
    def build(self):
        self.core = RekapCore(self.user_data_dir)
        sm = ScreenManager(transition=SlideTransition())
        sm.add_widget(MenuScreen(name="menu"))
        sm.add_widget(InputScreen(name="input"))
        sm.add_widget(RekapScreen(name="rekap"))
        sm.add_widget(DbScreen(name="db"))
        sm.add_widget(LogScreen(name="log"))
        sm.add_widget(BackupScreen(name="backup"))
        return sm


if __name__ == "__main__":
    RekapApp().run()
