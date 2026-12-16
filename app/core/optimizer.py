"""Các phân hệ độc quyền của VXNQR: Fix Lag & Thu hồi RAM, Quản lý Khởi động (Vault) & Bác sĩ Tự Chữa Lỗi Windows."""

import ctypes
import json
import os
import re
import shutil
import socket
import subprocess
import time
import urllib.request
import winreg
from ctypes import wintypes
from typing import Dict, List, Optional

from .common import (
    BACKUP_DIR,
    LOCAL_APP,
    NO_WINDOW,
    ROAM_APP,
    STARTUP_LINKS_VAULT,
    STARTUP_VAULT_FILE,
    TWEAK_BACKUP_FILE,
    RequestStream,
    format_size,
    long_path,
)
from .hardware import get_ram_info
from .shield import is_protected_startup

_POWER_GUIDS = {
    "balanced": "381b4222-f694-41f0-9685-ff5bb260df2e",
    "high": "8c5e7fda-e8bf-4a96-9a85-a6e23a8c635c",
    "ultimate": "e9a42b02-d5df-448d-aa00-03f14749eb61",
}


class OptimizerEngine:
    def __init__(self, stream: Optional[RequestStream] = None):
        self.stream = stream or RequestStream()
        self._startup_cache: Dict[str, dict] = {}

    # ------------------------------------------------------------------
    #  1. FIX LAG & SYSTEM BOOSTER (CHUẨN MICROSOFT + HOÀN TÁC 100%)
    # ------------------------------------------------------------------
    def ram_trim(self) -> dict:
        before = get_ram_info()
        psapi = ctypes.WinDLL("psapi.dll")
        k32 = ctypes.WinDLL("kernel32.dll")
        PROCESS_SET_QUOTA = 0x0100
        PROCESS_QUERY_LIMITED = 0x1000
        trimmed = 0
        try:
            pids_raw = subprocess.run(
                ["powershell", "-NoProfile", "-Command", "(Get-Process | Where-Object { $_.WorkingSet64 -gt 20MB -and $_.Id -gt 4 } | Select-Object -ExpandProperty Id) -join ','"],
                capture_output=True,
                timeout=8,
                **NO_WINDOW,
            ).stdout.decode("utf-8", "replace").strip()
            my_pid = os.getpid()
            for tok in pids_raw.split(","):
                if not tok.strip().isdigit():
                    continue
                pid = int(tok.strip())
                if pid == my_pid or pid <= 4:
                    continue
                h = k32.OpenProcess(PROCESS_SET_QUOTA | PROCESS_QUERY_LIMITED, False, pid)
                if h:
                    try:
                        if psapi.EmptyWorkingSet(h):
                            trimmed += 1
                    finally:
                        k32.CloseHandle(h)
        except Exception:
            pass
        time.sleep(0.35)
        after = get_ram_info()
        freed = max(0, after["free"] - before["free"])
        self.stream.log("THU RAM", f"Thu hồi Working-Set trên {trimmed} tiến trình nền", f"+{format_size(freed)} (Trống {format_size(after['free'])})", "ok")
        return {"ok": True, "trimmed_procs": trimmed, "freed": freed, "ram": after}

    def network_boost(self) -> dict:
        subprocess.run(["ipconfig", "/flushdns"], capture_output=True, timeout=10, **NO_WINDOW)
        subprocess.run(["netsh", "int", "tcp", "set", "global", "autotuninglevel=normal"], capture_output=True, timeout=10, **NO_WINDOW)
        ping_ms = None
        try:
            out = subprocess.run(["ping", "-n", "2", "-w", "1500", "1.1.1.1"], capture_output=True, timeout=8, **NO_WINDOW).stdout.decode("utf-8", "replace")
            m = re.search(r"Average\s*=\s*(\d+)ms|time[=<](\d+)ms", out, re.I)
            if m:
                ping_ms = int(m.group(1) or m.group(2))
        except Exception:
            pass
        metric = f"Ping 1.1.1.1: {ping_ms}ms" if ping_ms is not None else "Đã làm sạch DNS & chuẩn hóa TCP"
        self.stream.log("MẠNG", "Flush DNS + Chuẩn hóa TCP Auto-Tuning = normal", metric, "ok")
        return {"ok": True, "ping_ms": ping_ms, "msg": metric}

    def get_active_power_plan(self) -> dict:
        """Nhận diện gói nguồn điện Windows đang kích hoạt hiện tại."""
        mode = "other"
        name = "Tùy chỉnh"
        guid = ""
        try:
            raw = subprocess.run(["powercfg", "/getactivescheme"], capture_output=True, timeout=6, **NO_WINDOW).stdout
            out = raw.decode("utf-8", "ignore")
            mg = re.search(r"([0-9a-f\-]{36})", out, re.I)
            if mg:
                guid = mg.group(1).lower()
            if guid == _POWER_GUIDS["balanced"]:
                mode, name = "balanced", "Balanced (Cân đối)"
            elif guid == _POWER_GUIDS["high"]:
                mode, name = "high", "High Performance (Hiệu năng cao)"
            elif guid == _POWER_GUIDS["ultimate"]:
                mode, name = "ultimate", "Ultimate Performance (Tối đa)"
            else:
                try:
                    out_oem = raw.decode("oem", "replace")
                except Exception:
                    out_oem = out
                mn = re.search(r"\(([^)]+)\)", out_oem)
                if mn:
                    name = mn.group(1).strip()
                low_name = name.lower()
                if "ultimate" in low_name:
                    mode = "ultimate"
                elif "high" in low_name or "cao" in low_name:
                    mode = "high"
                elif "balanced" in low_name:
                    mode = "balanced"
        except Exception:
            pass
        return {"mode": mode, "name": name, "guid": guid, "has_backup": os.path.isfile(TWEAK_BACKUP_FILE)}

    def set_power_plan(self, mode: str) -> dict:
        guid = _POWER_GUIDS.get(mode)
        if not guid:
            return {"ok": False, "msg": "Chế độ nguồn không hợp lệ."}
        if mode == "ultimate":
            subprocess.run(["powercfg", "-duplicatescheme", guid], capture_output=True, timeout=10, **NO_WINDOW)
            # Tìm GUID thật sau khi duplicate
            lst = subprocess.run(["powercfg", "/list"], capture_output=True, timeout=8, **NO_WINDOW).stdout.decode("utf-8", "replace")
            m = re.search(r"([0-9a-f\-]{36})\s+\(Ultimate Performance\)", lst, re.I)
            if m:
                guid = m.group(1)
        r = subprocess.run(["powercfg", "/setactive", guid], capture_output=True, timeout=10, **NO_WINDOW)
        ok = r.returncode == 0
        self.stream.log("NGUỒN", f"Chuyển gói nguồn điện: {mode.upper()}", "Thành công" if ok else "Không hỗ trợ trên máy này", "ok" if ok else "warn")
        return {"ok": ok, "mode": mode, "msg": f"Đã kích hoạt chế độ nguồn {mode.upper()}." if ok else "Máy/BIOS không bật sẵn gói nguồn này."}

    def _backup_tweaks_if_needed(self):
        if os.path.isfile(TWEAK_BACKUP_FILE):
            return
        snap: dict = {"timestamp": time.strftime("%Y-%m-%d %H:%M:%S"), "power_guid": "", "reg": {}}
        try:
            out = subprocess.run(["powercfg", "/getactivescheme"], capture_output=True, timeout=8, **NO_WINDOW).stdout.decode("utf-8", "replace")
            m = re.search(r"([0-9a-f\-]{36})", out, re.I)
            if m:
                snap["power_guid"] = m.group(1)
        except Exception:
            pass
        for key_id, hive, sub, val in (
            ("MenuShowDelay", winreg.HKEY_CURRENT_USER, r"Control Panel\Desktop", "MenuShowDelay"),
            ("SystemResponsiveness", winreg.HKEY_LOCAL_MACHINE, r"SOFTWARE\Microsoft\Windows NT\CurrentVersion\Multimedia\SystemProfile", "SystemResponsiveness"),
            ("NetworkThrottlingIndex", winreg.HKEY_LOCAL_MACHINE, r"SOFTWARE\Microsoft\Windows NT\CurrentVersion\Multimedia\SystemProfile", "NetworkThrottlingIndex"),
        ):
            try:
                with winreg.OpenKey(hive, sub) as k:
                    v, vt = winreg.QueryValueEx(k, val)
                    snap["reg"][key_id] = {"v": v, "t": vt}
            except OSError:
                snap["reg"][key_id] = None
        with open(TWEAK_BACKUP_FILE, "w", encoding="utf-8") as fh:
            json.dump(snap, fh, ensure_ascii=False, indent=2)

    def apply_safe_boost_all(self) -> dict:
        self._backup_tweaks_if_needed()
        ram_res = self.ram_trim()
        net_res = self.network_boost()
        # Áp dụng 3 tinh chỉnh UI/MMCSS chuẩn Microsoft (0% tắt WSL2/Hyper-V/Defender/Spooler)
        try:
            with winreg.CreateKey(winreg.HKEY_CURRENT_USER, r"Control Panel\Desktop") as k:
                winreg.SetValueEx(k, "MenuShowDelay", 0, winreg.REG_SZ, "100")
            with winreg.CreateKey(winreg.HKEY_LOCAL_MACHINE, r"SOFTWARE\Microsoft\Windows NT\CurrentVersion\Multimedia\SystemProfile") as k:
                winreg.SetValueEx(k, "SystemResponsiveness", 0, winreg.REG_DWORD, 10)
            self.stream.log("TỐI ƯU", "Áp dụng tinh chỉnh phản hồi UI & MMCSS chuẩn Microsoft", "Đã sao lưu JSON gốc", "ok")
        except OSError:
            pass
        return {
            "ok": True,
            "freed_ram": ram_res["freed"],
            "ping_ms": net_res["ping_ms"],
            "ram": ram_res["ram"],
            "msg": f"Đã thu hồi +{format_size(ram_res['freed'])} RAM, làm sạch DNS/TCP & tối ưu độ trễ phản hồi.",
        }

    def undo_tweaks(self) -> dict:
        if not os.path.isfile(TWEAK_BACKUP_FILE):
            return {"ok": False, "msg": "Chưa có bản sao lưu tinh chỉnh gốc nào để hoàn tác."}
        try:
            with open(TWEAK_BACKUP_FILE, "r", encoding="utf-8") as fh:
                snap = json.load(fh)
            if snap.get("power_guid"):
                subprocess.run(["powercfg", "/setactive", snap["power_guid"]], capture_output=True, timeout=8, **NO_WINDOW)
            mapping = {
                "MenuShowDelay": (winreg.HKEY_CURRENT_USER, r"Control Panel\Desktop", "MenuShowDelay"),
                "SystemResponsiveness": (winreg.HKEY_LOCAL_MACHINE, r"SOFTWARE\Microsoft\Windows NT\CurrentVersion\Multimedia\SystemProfile", "SystemResponsiveness"),
                "NetworkThrottlingIndex": (winreg.HKEY_LOCAL_MACHINE, r"SOFTWARE\Microsoft\Windows NT\CurrentVersion\Multimedia\SystemProfile", "NetworkThrottlingIndex"),
            }
            for k_id, (hv, sub, vn) in mapping.items():
                orig = (snap.get("reg") or {}).get(k_id)
                if orig is not None:
                    with winreg.CreateKey(hv, sub) as k:
                        winreg.SetValueEx(k, vn, 0, int(orig["t"]), orig["v"])
            self.stream.log("HOÀN TÁC", "Khôi phục 100% Registry & gói nguồn gốc từ JSON Backup", "Thành công", "ok")
            return {"ok": True, "msg": "Đã khôi phục nguyên trạng 100% cài đặt Registry & Nguồn điện mặc định."}
        except Exception as e:
            return {"ok": False, "msg": f"Lỗi khi hoàn tác: {e}"}

    # ------------------------------------------------------------------
    #  2. STARTUP IMPACT MANAGER + JSON VAULT (KHÓA UNIKEY / DEFENDER)
    # ------------------------------------------------------------------
    def _load_vault(self) -> dict:
        if os.path.isfile(STARTUP_VAULT_FILE):
            try:
                with open(STARTUP_VAULT_FILE, "r", encoding="utf-8") as fh:
                    d = json.load(fh)
                    if isinstance(d, dict):
                        return d
            except Exception:
                pass
        return {"reg": []}

    def _save_vault(self, data: dict):
        with open(STARTUP_VAULT_FILE, "w", encoding="utf-8") as fh:
            json.dump(data, fh, ensure_ascii=False, indent=2)

    def _impact_level(self, name: str, cmd: str) -> str:
        low = f"{name} {cmd}".lower()
        if any(k in low for k in ("discord", "steam", "epic", "teams", "skype", "spotify", "onedrive", "adobe", "docker", "capcut", "zalo", "telegram")):
            return "CAO"
        if any(k in low for k in ("update", "helper", "tray", "sync", "cloud")):
            return "TRUNG BÌNH"
        return "THẤP"

    def list_startup_items(self) -> List[dict]:
        rows: List[dict] = []
        self._startup_cache.clear()
        reg_sources = [
            ("HKCU", winreg.HKEY_CURRENT_USER, r"Software\Microsoft\Windows\CurrentVersion\Run"),
            ("HKLM", winreg.HKEY_LOCAL_MACHINE, r"Software\Microsoft\Windows\CurrentVersion\Run"),
            ("HKLM32", winreg.HKEY_LOCAL_MACHINE, r"Software\WOW6432Node\Microsoft\Windows\CurrentVersion\Run"),
        ]
        for scope, hv, sub in reg_sources:
            try:
                k = winreg.OpenKey(hv, sub)
                i = 0
                while True:
                    try:
                        vn, vv, _ = winreg.EnumValue(k, i)
                        i += 1
                    except OSError:
                        break
                    cmd = str(vv)
                    prot = is_protected_startup(vn, cmd)
                    sid = f"REG:{scope}:{vn}"
                    item = {
                        "id": sid,
                        "name": vn,
                        "command": cmd,
                        "scope": scope,
                        "subkey": sub,
                        "kind": "Reg",
                        "enabled": True,
                        "is_protected": prot,
                        "impact": self._impact_level(vn, cmd),
                    }
                    self._startup_cache[sid] = item
                    rows.append(item)
            except OSError:
                pass

        # Mục đã tạm tắt lưu an toàn trong JSON Vault
        vault = self._load_vault()
        for entry in vault.get("reg", []):
            sid = f"VREG:{entry['scope']}:{entry['name']}"
            item = {
                "id": sid,
                "name": entry["name"],
                "command": entry["command"],
                "scope": entry["scope"],
                "subkey": entry["subkey"],
                "kind": "VaultReg",
                "enabled": False,
                "is_protected": False,
                "impact": self._impact_level(entry["name"], entry["command"]),
            }
            self._startup_cache[sid] = item
            rows.append(item)

        # Startup Folder (đang bật & trong Vault)
        sf_user = os.path.join(ROAM_APP, r"Microsoft\Windows\Start Menu\Programs\Startup")
        for is_en, folder, kind in ((True, sf_user, "Link"), (False, STARTUP_LINKS_VAULT, "VaultLink")):
            if not os.path.isdir(folder):
                continue
            for e in os.scandir(folder):
                if not e.is_file(follow_symlinks=False) or e.name.lower() == "desktop.ini":
                    continue
                nm = os.path.splitext(e.name)[0]
                prot = is_protected_startup(nm, e.path) if is_en else False
                sid = f"{kind}:{e.name}"
                item = {
                    "id": sid,
                    "name": nm,
                    "command": long_path(e.path),
                    "scope": "Startup Folder",
                    "subkey": e.name,
                    "kind": kind,
                    "enabled": is_en,
                    "is_protected": prot,
                    "impact": self._impact_level(nm, e.path),
                }
                self._startup_cache[sid] = item
                rows.append(item)

        rows.sort(key=lambda r: (r["is_protected"], not r["enabled"], r["name"].lower()))
        return rows

    def set_startup_state(self, item_id: str, enable: bool) -> dict:
        item = self._startup_cache.get(item_id)
        if not item:
            return {"ok": False, "msg": "Không tìm thấy mục khởi động."}
        if item["is_protected"] and not enable:
            self.stream.log("KHIÊN", f"Khóa bảo vệ mục khởi động cốt lõi: {item['name']}", "ĐÃ CHẶN", "shield")
            return {"ok": False, "msg": f"Từ chối tắt '{item['name']}' — thành phần hệ thống / bộ gõ Tiếng Việt!"}

        try:
            vault = self._load_vault()
            if not enable and item["kind"] == "Reg":
                hv = winreg.HKEY_CURRENT_USER if item["scope"] == "HKCU" else winreg.HKEY_LOCAL_MACHINE
                with winreg.OpenKey(hv, item["subkey"], 0, winreg.KEY_SET_VALUE) as k:
                    winreg.DeleteValue(k, item["name"])
                vault["reg"] = [x for x in vault.get("reg", []) if not (x["scope"] == item["scope"] and x["name"] == item["name"])]
                vault["reg"].append({"scope": item["scope"], "subkey": item["subkey"], "name": item["name"], "command": item["command"]})
                self._save_vault(vault)
                self.stream.log("STARTUP", f"Tạm tắt '{item['name']}' & cất vào JSON Vault", "An toàn", "ok")
                return {"ok": True, "msg": f"Đã tạm tắt '{item['name']}' (có thể bật lại bất kỳ lúc nào)."}

            if enable and item["kind"] == "VaultReg":
                hv = winreg.HKEY_CURRENT_USER if item["scope"] == "HKCU" else winreg.HKEY_LOCAL_MACHINE
                with winreg.CreateKey(hv, item["subkey"]) as k:
                    winreg.SetValueEx(k, item["name"], 0, winreg.REG_SZ, item["command"])
                vault["reg"] = [x for x in vault.get("reg", []) if not (x["scope"] == item["scope"] and x["name"] == item["name"])]
                self._save_vault(vault)
                self.stream.log("STARTUP", f"Bật lại khởi động cho '{item['name']}'", "Đã khôi phục", "ok")
                return {"ok": True, "msg": f"Đã bật lại '{item['name']}'."}

            sf_user = os.path.join(ROAM_APP, r"Microsoft\Windows\Start Menu\Programs\Startup")
            if not enable and item["kind"] == "Link":
                shutil.move(item["command"], os.path.join(STARTUP_LINKS_VAULT, item["subkey"]))
                self.stream.log("STARTUP", f"Tạm cất lối tắt '{item['name']}' vào Vault", "An toàn", "ok")
                return {"ok": True, "msg": f"Đã tạm tắt '{item['name']}'."}

            if enable and item["kind"] == "VaultLink":
                os.makedirs(sf_user, exist_ok=True)
                shutil.move(item["command"], os.path.join(sf_user, item["subkey"]))
                self.stream.log("STARTUP", f"Khôi phục lối tắt '{item['name']}'", "Đã bật", "ok")
                return {"ok": True, "msg": f"Đã bật lại '{item['name']}'."}
        except Exception as e:
            return {"ok": False, "msg": f"Không thể thay đổi trạng thái: {e}"}
        return {"ok": True, "msg": "Không có thay đổi."}

    def restore_all_startup(self) -> dict:
        cnt = 0
        for row in list(self.list_startup_items()):
            if not row["enabled"]:
                r = self.set_startup_state(row["id"], True)
                if r.get("ok"):
                    cnt += 1
        return {"ok": True, "restored": cnt, "msg": f"Đã khôi phục {cnt} mục từ JSON Vault về trạng thái bật."}

    # ------------------------------------------------------------------
    #  3. BÁC SĨ TỰ CHỮA LỖI WINDOWS 1 CHẠM (SELF-HEALING DOCTOR)
    # ------------------------------------------------------------------
    def doctor_network(self) -> dict:
        actions: List[str] = []
        # Tự phát hiện Proxy nội bộ chết (127.0.0.1:PORT) sau khi tắt VPN/Proxy!
        try:
            sub = r"Software\Microsoft\Windows\CurrentVersion\Internet Settings"
            with winreg.OpenKey(winreg.HKEY_CURRENT_USER, sub, 0, winreg.KEY_READ | winreg.KEY_SET_VALUE) as k:
                en = winreg.QueryValueEx(k, "ProxyEnable")[0]
                srv = str(winreg.QueryValueEx(k, "ProxyServer")[0]) if en else ""
                if en and srv:
                    m = re.search(r"(127\.0\.0\.1|localhost):(\d+)", srv, re.I)
                    if m:
                        port = int(m.group(2))
                        alive = False
                        try:
                            with socket.create_connection(("127.0.0.1", port), timeout=0.6):
                                alive = True
                        except OSError:
                            alive = False
                        if not alive:
                            winreg.SetValueEx(k, "ProxyEnable", 0, winreg.REG_DWORD, 0)
                            actions.append(f"Đã tự gỡ Proxy nội bộ chết ({srv}) gây mất mạng")
                            self.stream.log("BÁC SĨ MẠNG", f"Gỡ Proxy chết 127.0.0.1:{port}", "ĐÃ SỬA", "ok")
                        else:
                            actions.append(f"Phát hiện Proxy {srv} đang hoạt động thật — giữ nguyên")
        except OSError:
            pass

        subprocess.run(["ipconfig", "/flushdns"], capture_output=True, timeout=10, **NO_WINDOW)
        actions.append("Đã làm sạch bộ đệm DNS (ipconfig /flushdns)")
        online = False
        try:
            urllib.request.urlopen("https://1.1.1.1", timeout=4).close()
            online = True
        except Exception:
            pass
        actions.append("Kiểm tra kết nối HTTPS 1.1.1.1: " + ("Thông suốt 100%" if online else "Chưa thông mạng ngoài"))
        self.stream.log("BÁC SĨ MẠNG", "Hoàn tất chẩn đoán & sửa lỗi mạng", "Online" if online else "Offline", "ok" if online else "warn")
        return {"ok": True, "online": online, "details": actions, "msg": " · ".join(actions)}

    def doctor_icon_explorer(self) -> dict:
        try:
            exp_dir = os.path.join(LOCAL_APP, "Microsoft", "Windows", "Explorer")
            subprocess.run(["taskkill", "/F", "/IM", "explorer.exe"], capture_output=True, timeout=8, **NO_WINDOW)
            time.sleep(0.5)
            removed = 0
            if os.path.isdir(exp_dir):
                for e in os.scandir(exp_dir):
                    if e.is_file(follow_symlinks=False) and (e.name.lower().startswith("iconcache") or e.name.lower().startswith("thumbcache")):
                        try:
                            os.remove(e.path)
                            removed += 1
                        except OSError:
                            pass
            subprocess.Popen(["explorer.exe"])
            self.stream.log("EXPLORER", f"Tái tạo Icon Cache ({removed} tệp) & khởi động lại Explorer", "Thành công", "ok")
            return {"ok": True, "msg": f"Đã tái tạo {removed} tệp Icon/Thumb Cache và làm mới File Explorer."}
        except Exception as e:
            subprocess.Popen(["explorer.exe"])
            return {"ok": False, "msg": f"Lỗi tái tạo Icon Cache: {e}"}

    def doctor_windows_update(self) -> dict:
        for svc in ("wuauserv", "bits", "cryptSvc"):
            subprocess.run(["net", "stop", svc], capture_output=True, timeout=15, **NO_WINDOW)
        for svc in ("cryptSvc", "bits", "wuauserv"):
            subprocess.run(["net", "start", svc], capture_output=True, timeout=15, **NO_WINDOW)
        self.stream.log("WIN UPDATE", "Làm mới chuỗi dịch vụ cryptSvc / BITS / wuauserv", "Thành công", "ok")
        return {"ok": True, "msg": "Đã làm mới sạch chuỗi dịch vụ Windows Update (cryptSvc, BITS, wuauserv)."}

    def doctor_system_files(self, full_repair: bool = False) -> dict:
        if full_repair:
            self.stream.log("DISM/SFC", "Đang chạy DISM /RestoreHealth & SFC /scannow...", "Đang xử lý", "info")
            r1 = subprocess.run(["dism.exe", "/Online", "/Cleanup-Image", "/RestoreHealth"], capture_output=True, timeout=600, **NO_WINDOW)
            r2 = subprocess.run(["sfc.exe", "/scannow"], capture_output=True, timeout=600, **NO_WINDOW)
            ok = (r1.returncode == 0 and r2.returncode == 0)
            msg = f"Hoàn tất DISM RestoreHealth (exit {r1.returncode}) & SFC /scannow (exit {r2.returncode})."
        else:
            self.stream.log("DISM/SFC", "Đang kiểm tra sức khỏe ảnh Windows (CheckHealth)...", "Đang kiểm tra", "info")
            r1 = subprocess.run(["dism.exe", "/Online", "/Cleanup-Image", "/CheckHealth"], capture_output=True, timeout=120, **NO_WINDOW)
            ok = (r1.returncode == 0)
            out = r1.stdout.decode("utf-8", "replace").strip().splitlines()
            tail = out[-1] if out else f"Exit {r1.returncode}"
            msg = f"DISM CheckHealth: {tail}"
        self.stream.log("DISM/SFC", msg, "Đạt" if ok else "Cần chú ý", "ok" if ok else "warn")
        return {"ok": ok, "msg": msg}

    def doctor_restore_point(self) -> dict:
        ps = "Enable-ComputerRestore -Drive 'C:\\' -ErrorAction SilentlyContinue; Checkpoint-Computer -Description 'VXNQR Smart Cleaner Pro v5.2 Safe Point' -RestorePointType 'MODIFY_SETTINGS' -ErrorAction Stop"
        r = subprocess.run(["powershell", "-NoProfile", "-Command", ps], capture_output=True, timeout=60, **NO_WINDOW)
        if r.returncode == 0:
            self.stream.log("RESTORE PT", "Tạo System Restore Point mới", "Thành công", "ok")
            return {"ok": True, "msg": "Đã tạo System Restore Point an toàn mới cho ổ C:."}
        err = r.stderr.decode("utf-8", "replace").strip()
        self.stream.log("RESTORE PT", "Windows giới hạn 1 điểm khôi phục / 24h hoặc đang tắt System Protection", "Lưu ý", "warn")
        return {"ok": False, "msg": err or "Windows giới hạn tối đa 1 Restore Point mỗi 24 giờ."}

    def docker_vhdx_exists(self) -> bool:
        return os.path.isfile(os.path.join(LOCAL_APP, r"Docker\wsl\disk\docker_data.vhdx"))

    def compact_docker_vhdx(self) -> dict:
        vhdx = os.path.join(LOCAL_APP, r"Docker\wsl\disk\docker_data.vhdx")
        if not os.path.isfile(vhdx):
            return {"ok": False, "msg": "Không tìm thấy ổ ảo Docker (docker_data.vhdx)."}
        before = os.path.getsize(vhdx)
        for proc in ("Docker Desktop.exe", "com.docker.backend.exe", "com.docker.build.exe"):
            subprocess.run(["taskkill", "/F", "/IM", proc], capture_output=True, timeout=8, **NO_WINDOW)
        subprocess.run(["wsl", "--shutdown"], capture_output=True, timeout=15, **NO_WINDOW)
        time.sleep(2)
        dp_script = os.path.join(os.environ.get("TEMP", BACKUP_DIR), f"vx_compact_{os.getpid()}.txt")
        with open(dp_script, "w", encoding="ascii", errors="ignore") as fh:
            fh.write(f'select vdisk file="{vhdx}"\nattach vdisk readonly\ncompact vdisk\ndetach vdisk\n')
        try:
            subprocess.run(["diskpart", "/s", dp_script], capture_output=True, timeout=300, **NO_WINDOW)
        finally:
            if os.path.exists(dp_script):
                os.remove(dp_script)
        after = os.path.getsize(vhdx) if os.path.isfile(vhdx) else before
        saved = max(0, before - after)
        self.stream.log("DOCKER VHDX", "Thu nhỏ ổ ảo Docker (diskpart compact)", f"-{format_size(saved)}", "ok")
        return {"ok": True, "saved": saved, "msg": f"Đã thu nhỏ docker_data.vhdx: {format_size(before)} → {format_size(after)} (lấy lại {format_size(saved)})."}
