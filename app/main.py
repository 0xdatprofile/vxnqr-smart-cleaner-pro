"""VXNQR Smart Cleaner Pro v5.2 — Obsidian Aurora Desktop Studio (PyWebView + React 19 + Native Engine)."""

import ctypes
import json
import os
import sys
import time
import webbrowser

if hasattr(sys.stdout, "reconfigure"):
    try:
        sys.stdout.reconfigure(encoding="utf-8")
        sys.stderr.reconfigure(encoding="utf-8")
    except Exception:
        pass

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from core import REPO_SLUG, VERSION
from core.common import (
    IS_WIN,
    SETTINGS_FILE,
    RequestStream,
    empty_recycle_bin,
    format_size,
    is_admin,
    open_path,
    query_recycle_bin,
    relaunch_as_admin,
    short_path,
)
from core.deep_disk import (
    assess_delete_batch_risks,
    build_suggestions,
    delete_deep_paths,
    inspect_folder_top_files,
    serialize_big_files,
    serialize_dir_node,
    serialize_suggestion_groups,
)
from core.hardware import get_full_hardware_snapshot, get_ram_info, get_volumes
from core.mft import mft_supported, scan_drive
from core.optimizer import OptimizerEngine
from core.quick_clean import QuickCleanerEngine
from core.shield import count_protected_md_files, run_shield_self_test
from core.uninstaller import DeepUninstallerEngine
from core.updater import check_latest_release
from core.window_fit import (
    apply_win32_window_rect,
    compute_smart_window_geometry,
    enable_per_monitor_dpi,
    get_active_monitor_info,
    get_win32_window_rect,
)

BG = {"dark": "#0c0f14", "light": "#eef2f6"}
FG = {"dark": "#f1f5f9", "light": "#0f172a"}


def _colorref(h: str) -> int:
    return int(h[5:7] + h[3:5] + h[1:3], 16)


def _load_settings() -> dict:
    try:
        with open(SETTINGS_FILE, "r", encoding="utf-8") as fh:
            d = json.load(fh)
            return d if isinstance(d, dict) else {}
    except Exception:
        return {}


def _save_settings(d: dict):
    os.makedirs(os.path.dirname(SETTINGS_FILE), exist_ok=True)
    with open(SETTINGS_FILE, "w", encoding="utf-8") as fh:
        json.dump(d, fh, ensure_ascii=False, indent=2)


class VxStudioApi:
    """JS Bridge API gắn trực tiếp cho giao diện React 19 (PyWebView)."""

    def __init__(self):
        self._win = None
        self._last_emit = 0.0
        self.stream = RequestStream(self._emit_now)
        self.quick = QuickCleanerEngine(self.stream)
        self.uninst = DeepUninstallerEngine(self.stream)
        self.opt = OptimizerEngine(self.stream)
        self._disk_tree = None
        self._disk_suggs = []
        self._stop_disk = False
        self._md_count = None

    def _emit_now(self, payload: dict):
        if not self._win:
            return
        try:
            self._win.evaluate_js(f"window.__vxEmit&&window.__vxEmit({json.dumps(payload, ensure_ascii=False)})")
        except Exception:
            pass

    def _emit_throttled(self, payload: dict, every: float = 0.1):
        now = time.monotonic()
        if every and (now - self._last_emit) < every:
            return
        self._last_emit = now
        self._emit_now(payload)

    def _hwnd(self) -> int:
        if not IS_WIN or not (self._win and getattr(self._win, "native", None)):
            return 0
        try:
            h = self._win.native.Handle
            return int(h.ToInt64()) if hasattr(h, "ToInt64") else int(h.ToInt32())
        except Exception:
            return 0

    def _apply_dwm_caption(self, theme: str):
        hwnd = self._hwnd()
        if not hwnd:
            return
        try:
            dwm = ctypes.WinDLL("dwmapi")
            for attr, val in ((20, int(theme == "dark")), (35, _colorref(BG[theme])), (36, _colorref(FG[theme]))):
                dwm.DwmSetWindowAttribute(hwnd, attr, ctypes.byref(ctypes.c_int(val)), 4)
        except Exception:
            pass

    def _apply_smart_fit(self, force_auto: bool = False) -> dict:
        hwnd = self._hwnd()
        mon = get_active_monitor_info(hwnd if hwnd else None)
        geo = compute_smart_window_geometry(mon)
        if not force_auto:
            s = _load_settings()
            saved = (s.get("win_geo") or {}).get(geo["sig"])
            if isinstance(saved, dict):
                sx, sy = int(saved.get("x", 0)), int(saved.get("y", 0))
                sw, sh = int(saved.get("w", 0)), int(saved.get("h", 0))
                wx, wy = int(mon["work_x"]), int(mon["work_y"])
                ww, wh = int(mon["work_w"]), int(mon["work_h"])
                if (
                    sw >= int(geo["min_w"] * float(geo["scale"]))
                    and sh >= int(geo["min_h"] * float(geo["scale"]))
                    and sw <= ww
                    and sh <= wh
                    and sx >= wx - 8
                    and sy >= wy - 8
                    and sx + sw <= wx + ww + 8
                    and sy + sh <= wy + wh + 8
                ):
                    geo["x"], geo["y"], geo["phys_w"], geo["phys_h"] = sx, sy, sw, sh
        if hwnd:
            apply_win32_window_rect(hwnd, int(geo["x"]), int(geo["y"]), int(geo["phys_w"]), int(geo["phys_h"]))
        return geo

    def _save_current_geometry(self):
        hwnd = self._hwnd()
        if not hwnd:
            return
        try:
            if ctypes.windll.user32.IsIconic(hwnd) or ctypes.windll.user32.IsZoomed(hwnd):
                return
            rect = get_win32_window_rect(hwnd)
            if not rect:
                return
            x, y, w, h = rect
            mon = get_active_monitor_info(hwnd)
            s = _load_settings()
            wg = s.get("win_geo")
            if not isinstance(wg, dict):
                wg = {}
            wg[str(mon["sig"])] = {"x": x, "y": y, "w": w, "h": h}
            s["win_geo"] = wg
            _save_settings(s)
        except Exception:
            pass

    # --- App Meta, Theme & Smart Window Fit ---
    def app_info(self):
        if self._md_count is None:
            self._md_count = count_protected_md_files()
        mon = get_active_monitor_info(self._hwnd() or None)
        geo = compute_smart_window_geometry(mon)
        return {
            "version": VERSION,
            "repo": REPO_SLUG,
            "admin": is_admin(),
            "md_count": self._md_count,
            "docker_vhdx": self.opt.docker_vhdx_exists(),
            "pc": os.environ.get("COMPUTERNAME", "WORKSTATION"),
            "user": os.environ.get("USERNAME", "User"),
            "screen": {
                "mon_w": geo["mon_w"],
                "mon_h": geo["mon_h"],
                "dpi_pct": int(round(float(geo["scale"]) * 100)),
                "profile": geo["profile"],
                "win_w": geo["width"],
                "win_h": geo["height"],
            },
        }

    def window_auto_fit(self):
        geo = self._apply_smart_fit(force_auto=True)
        self.stream.log(
            "CĂN KHỚP",
            f"Tự nhận diện màn hình {geo['mon_w']}×{geo['mon_h']} ({int(round(float(geo['scale'])*100))}% DPI)",
            f"{geo['width']}×{geo['height']} · {str(geo['profile']).upper()}",
            "info",
        )
        return {
            "ok": True,
            "mon_w": geo["mon_w"],
            "mon_h": geo["mon_h"],
            "dpi_pct": int(round(float(geo["scale"]) * 100)),
            "profile": geo["profile"],
            "win_w": geo["width"],
            "win_h": geo["height"],
        }

    def theme(self, value=None):
        s = _load_settings()
        if value in ("dark", "light"):
            s["theme"] = value
            _save_settings(s)
            self._apply_dwm_caption(value)
        return s.get("theme", "dark")

    def logs_recent(self):
        return self.stream.recent(250)

    def logs_clear(self):
        self.stream.clear()
        return True

    def open_path(self, path: str, select: bool = False):
        open_path(path, select=select)

    def open_url(self, url: str):
        webbrowser.open(url)

    def elevate_self(self):
        if is_admin():
            return True
        if relaunch_as_admin():
            if self._win:
                self._win.destroy()
            return True
        return False

    # --- 1. Quick Clean ---
    def quick_rules(self):
        return self.quick.get_rows_summary()

    def quick_scan(self):
        return self.quick.scan_all(
            on_status=lambda txt: self._emit_throttled({"t": "q_status", "text": txt}, 0.08),
            on_category_done=lambda row: self._emit_now({"t": "q_cat", "cat": row}),
        )

    def quick_items(self, rule_id: str):
        return self.quick.get_category_items(rule_id)

    def quick_detail(self, rule_id: str):
        return self.quick.get_category_detail(rule_id)

    def quick_clean(self, ids: list, excluded_paths: list = None):
        return self.quick.clean_selected(
            ids,
            excluded_paths=excluded_paths,
            on_progress=lambda ratio, txt: self._emit_throttled({"t": "q_prog", "ratio": ratio, "text": txt}, 0.08),
        )

    def quick_cancel(self):
        self.quick.cancel()

    # --- 2 & 3. Deep Disk ($MFT) & Folder Tree ---
    def disk_drives(self):
        return get_volumes()

    def disk_scan(self, root: str):
        self._stop_disk = False
        t0 = time.perf_counter()
        use_mft = mft_supported(root)
        unit = "bản ghi NTFS $MFT" if use_mft else "tệp"
        self.stream.log("MFT SCAN", f"Khởi chạy quét toàn ổ {root} ({'NTFS $MFT' if use_mft else 'Scandir'})", "", "info")

        def prog(path, n):
            self._emit_throttled(
                {"t": "d_status", "text": f"Đang đọc {n:,} {unit} · {time.perf_counter() - t0:.1f}s · {short_path(path)}"},
                0.12,
            )

        try:
            tree = scan_drive(root, progress=prog, cancelled=lambda: self._stop_disk)
        except InterruptedError:
            return None
        suggs = build_suggestions(tree)
        self._disk_tree = tree
        self._disk_suggs = suggs
        secs = round(time.perf_counter() - t0, 2)
        accounted = tree.scanned + tree.ntfs_meta_bytes
        self.stream.log("MFT XONG", f"Quét hoàn tất ổ {root} ({tree.engine})", f"{format_size(accounted)} thực chiếm · {secs}s", "ok")
        return {
            "root": tree.root,
            "engine": tree.engine,
            "scanned": accounted,
            "file_bytes": tree.scanned,
            "logical_scanned": tree.logical_scanned,
            "ntfs_meta": tree.ntfs_meta_bytes,
            "used": tree.used,
            "secs": secs,
            "stopped": self._stop_disk,
            "sel": {s.path: s.size for s in suggs if s.deletable and s.default},
        }

    def disk_cancel(self):
        self._stop_disk = True

    def disk_suggestions(self):
        return serialize_suggestion_groups(self._disk_suggs)

    def disk_dir(self, path: str):
        if not self._disk_tree:
            return None
        return serialize_dir_node(self._disk_tree, path)

    def disk_big_files(self):
        if not self._disk_tree:
            return []
        return serialize_big_files(self._disk_tree)

    def disk_inspect_folder(self, folder_path: str):
        return inspect_folder_top_files(folder_path)

    def disk_empty_recycle_bin(self):
        sz_before, cnt_before = query_recycle_bin()
        empty_recycle_bin()
        sz_after, _ = query_recycle_bin()
        freed = max(0, sz_before - sz_after)
        if freed > 0:
            self.stream.log("THÙNG RÁC", f"Đã dọn sạch Thùng rác ({cnt_before} mục)", f"+{format_size(freed)}", "ok")
        return {"ok": True, "freed": freed}

    def disk_risk(self, size_map: dict, use_trash: bool):
        return assess_delete_batch_risks(size_map, use_trash=use_trash)

    def disk_delete(self, paths: list, manual: bool, use_trash: bool):
        if not self._disk_tree:
            return {"done": [], "failed": paths, "stopped": False}
        self._stop_disk = False
        res = delete_deep_paths(
            self._disk_tree,
            paths,
            manual=manual,
            use_trash=use_trash,
            stop=lambda: self._stop_disk,
            on_progress=lambda i, n, p: self._emit_throttled({"t": "d_status", "text": f"Đang xử lý ({i}/{n}): {short_path(p)}"}, 0.08),
        )
        self._disk_suggs = build_suggestions(self._disk_tree)
        self.stream.log("DỌN SÂU", f"Xử lý {len(res['done'])} mục ({'Thùng rác' if use_trash else 'Vĩnh viễn'})", f"Sót: {len(res['failed'])}", "ok")
        return res

    # --- 4. 9-Scope Deep Uninstaller & Smart Path Hunter ---
    def apps_catalog(self, hide_noise: bool = True):
        return self.uninst.load_catalog(hide_noise=hide_noise)

    def apps_icons(self, ids: list):
        return self.uninst.get_icons_batch(ids)

    def apps_pick_file_trace(self):
        import webview
        if not self._win:
            return None
        picked = self._win.create_file_dialog(
            webview.FileDialog.OPEN,
            file_types=("Ứng dụng & Lối tắt (*.exe;*.lnk)", "Tất cả tệp (*.*)"),
        )
        if not picked:
            return None
        target = picked[0] if isinstance(picked, (list, tuple)) else str(picked)
        return self.uninst.trace_custom_target(target)

    def apps_pick_folder_trace(self):
        import webview
        if not self._win:
            return None
        picked = self._win.create_file_dialog(webview.FileDialog.FOLDER)
        if not picked:
            return None
        target = picked[0] if isinstance(picked, (list, tuple)) else str(picked)
        return self.uninst.trace_custom_target(target)

    def apps_scan_remnants(self, app_id: str):
        return self.uninst.scan_remnants(app_id)

    def apps_uninstall_full(self, app_id: str):
        return self.uninst.run_native_uninstall_then_scan(app_id)

    def apps_wipe_remnants(self, app_id: str, remnant_ids: list):
        return self.uninst.wipe_selected_remnants(app_id, remnant_ids)

    # --- 5. Fix Lag & RAM ---
    def ram_live(self):
        return get_ram_info()

    def lag_power_active(self):
        return self.opt.get_active_power_plan()

    def lag_ram_trim(self):
        return self.opt.ram_trim()

    def lag_net_boost(self):
        return self.opt.network_boost()

    def lag_boost_all(self):
        return self.opt.apply_safe_boost_all()

    def lag_power_plan(self, mode: str):
        return self.opt.set_power_plan(mode)

    def lag_undo(self):
        return self.opt.undo_tweaks()

    # --- 6. Startup Impact Manager ---
    def startup_list(self):
        return self.opt.list_startup_items()

    def startup_toggle(self, item_id: str, enable: bool):
        return self.opt.set_startup_state(item_id, enable)

    def startup_restore_all(self):
        return self.opt.restore_all_startup()

    # --- 7. Windows Self-Healing Doctor ---
    def doctor_network(self):
        return self.opt.doctor_network()

    def doctor_icon(self):
        return self.opt.doctor_icon_explorer()

    def doctor_wu(self):
        return self.opt.doctor_windows_update()

    def doctor_sfc(self, full_repair: bool = False):
        return self.opt.doctor_system_files(full_repair=full_repair)

    def doctor_restore_point(self):
        return self.opt.doctor_restore_point()

    def docker_compact(self):
        return self.opt.compact_docker_vhdx()

    # --- 8. Hardware S.M.A.R.T & OTA Update ---
    def hardware_snapshot(self):
        return get_full_hardware_snapshot()

    def ota_check(self):
        return check_latest_release(VERSION)


def _dist_index() -> str:
    base = getattr(sys, "_MEIPASS", os.path.dirname(os.path.abspath(__file__)))
    return os.path.join(base, "webui", "dist", "index.html")


def main():
    if "--self-test" in sys.argv:
        ok, msg = run_shield_self_test()
        print(msg)
        sys.exit(0 if ok else 1)

    if "--check-update" in sys.argv:
        res = check_latest_release(VERSION)
        print(json.dumps(res, ensure_ascii=False))
        sys.exit(0 if res.get("ok") else 1)

    # Tự động xin quyền Administrator ngay khi khởi động bản Desktop để bật MFT + S.M.A.R.T + Deep Uninstaller đầy đủ
    if IS_WIN and "--no-uac" not in sys.argv and "--dev" not in sys.argv and not is_admin():
        if relaunch_as_admin():
            sys.exit(0)

    # Bật Per-Monitor V2 DPI Awareness & đo tự động số đo màn hình đang dùng
    enable_per_monitor_dpi()
    mon = get_active_monitor_info()
    geo = compute_smart_window_geometry(mon)

    import webview
    dev = "--dev" in sys.argv
    api = VxStudioApi()
    t = api.theme()
    url = ("http://localhost:5175" if dev else _dist_index()) + "#" + t
    api._win = webview.create_window(
        f"VXNQR Smart Cleaner Pro v{VERSION}",
        url,
        js_api=api,
        width=int(geo["width"]),
        height=int(geo["height"]),
        x=int(geo["x"]),
        y=int(geo["y"]),
        min_size=(int(geo["min_w"]), int(geo["min_h"])),
        background_color=BG[t],
    )

    def _on_shown():
        api._apply_dwm_caption(api.theme())
        api._apply_smart_fit(force_auto=False)

    api._win.events.shown += _on_shown
    api._win.events.closing += lambda: api._save_current_geometry()
    webview.start(debug=dev, http_server=not dev)


if __name__ == "__main__":
    main()
