

from flask import Flask, jsonify, request
from flask_cors import CORS
import psutil
import os
import subprocess
import shutil
import winreg
import getpass
import ctypes
import time

app = Flask(__name__)
# CORS allows your local HTML file to securely request data from this Python server
CORS(app)

# Advanced Keyword Mapping for instant suggestions
COMMON_KEYWORDS = {
    "browser": ["chrome.exe", "msedge.exe", "firefox.exe", "brave.exe", "opera.exe"],
    "internet": ["chrome.exe", "msedge.exe", "firefox.exe"],
    "editor": ["notepad.exe", "code.exe", "notepad++.exe", "sublime_text.exe"],
    "code": ["code.exe", "devenv.exe", "pycharm.exe", "idea64.exe"],
    "word": ["winword.exe", "write.exe", "wordpad.exe"],
    "excel": ["excel.exe"],
    "powerpoint": ["powerpnt.exe"],
    "office": ["winword.exe", "excel.exe", "powerpnt.exe", "outlook.exe"],
    "music": ["spotify.exe", "itunes.exe", "wmplayer.exe"],
    "audio": ["spotify.exe", "itunes.exe"],
    "video": ["vlc.exe", "mpc-hc.exe"],
    "media": ["vlc.exe", "spotify.exe"],
    "mail": ["outlook.exe", "mail.exe"],
    "email": ["outlook.exe", "mail.exe"],
    "terminal": ["cmd.exe", "powershell.exe", "wt.exe"],
    "command": ["cmd.exe", "powershell.exe", "wt.exe"],
    "task": ["taskmgr.exe"],
    "calc": ["calc.exe"],
    "calculator": ["calc.exe"],
    "paint": ["mspaint.exe"],
    "image": ["mspaint.exe", "photoshop.exe"],
    "photo": ["mspaint.exe", "photoshop.exe"],
    "game": ["steam.exe", "epicgameslauncher.exe", "riotclient.exe"],
}


def is_admin():
    """Checks if the script is running with Administrator privileges."""
    try:
        return ctypes.windll.shell32.IsUserAnAdmin() != 0
    except Exception:
        return False


def find_in_registry_partial(search_targets):
    """Instantly finds installed apps using Windows Registry App Paths with partial matching."""
    found_paths = []
    paths_to_check = [
        (
            winreg.HKEY_LOCAL_MACHINE,
            r"SOFTWARE\Microsoft\Windows\CurrentVersion\App Paths",
        ),
        (
            winreg.HKEY_CURRENT_USER,
            r"Software\Microsoft\Windows\CurrentVersion\App Paths",
        ),
    ]

    for hkey, key_path in paths_to_check:
        try:
            with winreg.OpenKey(hkey, key_path) as key:
                num_subkeys = winreg.QueryInfoKey(key)[0]
                for i in range(num_subkeys):
                    subkey_name = winreg.EnumKey(key, i)
                    if any(
                        t.replace(".exe", "") in subkey_name.lower()
                        for t in search_targets
                    ):
                        try:
                            with winreg.OpenKey(key, subkey_name) as subkey:
                                filepath, _ = winreg.QueryValueEx(subkey, "")
                                if os.path.exists(filepath):
                                    found_paths.append(filepath)
                        except OSError:
                            pass
        except OSError:
            continue
    return found_paths


@app.route("/api/info")
def get_info():
    """Returns system and user status for Dashboard configuration."""
    return jsonify({"is_admin": is_admin(), "current_user": getpass.getuser()})


@app.route("/api/processes")
def get_processes():
    processes = []

    # Iterate over all running Windows processes in real-time
    for proc in psutil.process_iter(["pid", "name", "cpu_percent", "memory_info"]):
        try:
            info = proc.info
            # Calculate memory in Megabytes (MB)
            mem_mb = (
                info["memory_info"].rss / (1024 * 1024) if info["memory_info"] else 0
            )

            # Extract Process Owner/Username
            try:
                username = proc.username()
                if username:
                    username = username.split("\\")[-1]  # Remove domain/PC name
                else:
                    username = "system"
            except (psutil.NoSuchProcess, psutil.AccessDenied):
                username = "system"

            # Only include valid named processes that are using some memory
            if info["name"] and mem_mb > 0:
                processes.append(
                    {
                        "pid": info["pid"],
                        "name": info["name"].lower(),
                        "cpu": round(info["cpu_percent"], 1),
                        "memory": round(mem_mb, 1),
                        "username": username,
                    }
                )
        except (psutil.NoSuchProcess, psutil.AccessDenied, psutil.ZombieProcess):
            # Skip system processes we don't have permission to read
            continue

    # Sort the processes by the ones using the most memory first
    processes = sorted(processes, key=lambda x: x["memory"], reverse=True)

    return jsonify(processes)


@app.route("/api/launch", methods=["POST"])
def launch_process():
    """Launches an application on the Windows host."""
    data = request.json
    target_path = data.get("target", "")

    try:
        if os.path.exists(target_path):
            os.startfile(target_path)
            return jsonify({"status": "success", "message": f"Launched {target_path}"})
        subprocess.Popen(target_path)
        return jsonify(
            {"status": "success", "message": f"Launched command {target_path}"}
        )
    except Exception as e:
        return jsonify({"status": "error", "message": str(e)}), 400


@app.route("/api/stop", methods=["POST"])
def stop_process():
    """Stops/kills an application on the Windows host by PID or Name."""
    data = request.json
    target_pid = data.get("pid")
    target_name = data.get("name")

    try:
        killed_any = False

        if target_pid:
            proc = psutil.Process(target_pid)
            proc.kill()
            killed_any = True

        elif target_name:
            for proc in psutil.process_iter(["pid", "name"]):
                try:
                    if (
                        proc.info["name"]
                        and proc.info["name"].lower() == target_name.lower()
                    ):
                        proc.kill()
                        killed_any = True
                except (psutil.NoSuchProcess, psutil.AccessDenied):
                    continue

        if killed_any:
            return jsonify(
                {"status": "success", "message": "Process terminated successfully"}
            )
        return jsonify(
            {
                "status": "warning",
                "message": "No matching process found to terminate",
            }
        )

    except psutil.NoSuchProcess:
        return (
            jsonify(
                {
                    "status": "error",
                    "message": "Process does not exist or already closed",
                }
            ),
            404,
        )
    except psutil.AccessDenied:
        return (
            jsonify(
                {
                    "status": "error",
                    "message": "Access denied. You may need Administrator privileges.",
                }
            ),
            403,
        )
    except Exception as e:
        return jsonify({"status": "error", "message": str(e)}), 400


@app.route("/api/search", methods=["GET"])
def search_processes():
    """Smart, fast search endpoint capable of scanning all drives."""
    query = request.args.get("q", "").lower().strip()
    role = request.args.get("role", "user")
    current_user = request.args.get("user", "")

    if not query:
        return jsonify([])

    results = []
    seen_paths = set()
    start_time = time.time()

    def add_result(name, path, alias=None):
        if path and path.lower() not in seen_paths:
            seen_paths.add(path.lower())
            results.append(
                {
                    "id": str(len(results) + 1),
                    "name": name.lower(),
                    "alias": alias or name.replace(".exe", "").title(),
                    "path": path,
                    "icon": "activity",
                }
            )

    if os.path.exists(query) and query.endswith(".exe"):
        add_result(os.path.basename(query), query)

    # 1. Map keywords to targets
    search_targets = [query]
    for keyword, exes in COMMON_KEYWORDS.items():
        if query in keyword or keyword in query:
            search_targets.extend(exes)

    search_targets = list(dict.fromkeys(search_targets))

    # 2. Check Windows Registry (Extremely Fast)
    reg_paths = find_in_registry_partial(search_targets)
    for reg_path in reg_paths:
        add_result(os.path.basename(reg_path), reg_path)

    # 3. Check currently running processes (Extremely Fast)
    for proc in psutil.process_iter(["name", "exe"]):
        try:
            name = proc.info.get("name")
            if name:
                name_lower = name.lower()
                if any(t.replace(".exe", "") in name_lower for t in search_targets):
                    exe_path = proc.info.get("exe")
                    if exe_path:
                        add_result(name, exe_path)
        except (psutil.NoSuchProcess, psutil.AccessDenied, psutil.ZombieProcess):
            continue

    # 4. Check system PATH via shutil (Exact matching)
    for target in search_targets:
        target_no_ext = target.replace(".exe", "")
        for ext in ["", ".exe"]:
            found_path = shutil.which(target_no_ext + ext)
            if found_path:
                add_result(os.path.basename(found_path), found_path)

    # 4.5 Fast Partial Check of System Directories (Instantly catch 'notepad', 'calc', 'cmd')
    sys_dirs = [os.environ.get("WINDIR", "C:\\Windows"), os.path.join(os.environ.get("WINDIR", "C:\\Windows"), "System32")]
    for sys_dir in sys_dirs:
        if os.path.exists(sys_dir):
            try:
                for f in os.listdir(sys_dir):
                    f_lower = f.lower()
                    if f_lower.endswith(".exe") and any(t.replace(".exe", "") in f_lower for t in search_targets):
                        add_result(f, os.path.join(sys_dir, f))
                        if len(results) >= 15:
                            break
            except Exception:
                pass
        if len(results) >= 15:
            break

    # 5. Dynamic Drive Scanning (Breadth-First Search)
    if len(results) < 10:
        try:
            drives = [
                p.mountpoint
                for p in psutil.disk_partitions()
                if "cdrom" not in p.opts and p.fstype
            ]
        except Exception:
            drives = ["C:\\", "D:\\"]

        # Priority locations across ALL drives
        priority_dirs = []
        for drive in drives:
            priority_dirs.extend(
                [
                    os.path.join(drive, "Program Files"),
                    os.path.join(drive, "Program Files (x86)"),
                    os.path.join(drive, "Games"),
                    os.path.join(drive, "Riot Games"),
                    os.path.join(drive, "Epic Games"),
                    os.path.join(drive, "SteamLibrary", "steamapps", "common"),
                    os.path.join(drive, "XboxGames"),
                ]
            )

        # User-specific locations based on Frontend Role Context
        if role == "admin":
            try:
                for user_dir in os.listdir("C:\\Users"):
                    user_path = os.path.join("C:\\Users", user_dir)
                    if os.path.isdir(user_path):
                        priority_dirs.append(
                            os.path.join(user_path, "AppData", "Local", "Programs")
                        )
                        priority_dirs.append(os.path.join(user_path, "Desktop"))
            except Exception:
                pass
        else:
            if current_user:
                priority_dirs.append(
                    os.path.join(
                        "C:\\Users", current_user, "AppData", "Local", "Programs"
                    )
                )
                priority_dirs.append(os.path.join("C:\\Users", current_user, "Desktop"))

        # Add roots of all drives to priority list to begin crawl
        priority_dirs.extend(drives)

        # Queue for Time-Boxed BFS Crawl
        dirs_to_search = priority_dirs.copy()

        # Max search time is heavily reduced to 0.4 seconds to guarantee frontend responsiveness
        while dirs_to_search and time.time() - start_time < 0.4 and len(results) < 15:
            current_dir = dirs_to_search.pop(0)

            # Skip heavy Windows directory to save crawl time (we checked System32 above)
            if "Windows" in current_dir and len(current_dir) <= 12:
                continue

            if not os.path.exists(current_dir):
                continue

            try:
                for entry in os.scandir(current_dir):
                    if time.time() - start_time > 0.4 or len(results) >= 15:
                        break

                    if entry.is_file() and entry.name.lower().endswith(".exe"):
                        if any(
                            t.replace(".exe", "") in entry.name.lower()
                            for t in search_targets
                        ):
                            add_result(entry.name, entry.path)
                    elif entry.is_dir():
                        # Exclude hidden or system folders from the crawl
                        if not entry.name.startswith("$") and not entry.name.startswith(
                            "."
                        ):
                            dir_name_lower = entry.name.lower()

                            # SMART JUMP: If directory matches search query (e.g. searching 'localsend' sees 'D:\LocalSend')
                            # Push it to the FRONT of the queue to search it immediately!
                            if any(
                                t.replace(".exe", "") in dir_name_lower
                                or dir_name_lower in t.replace(".exe", "")
                                for t in search_targets
                            ):
                                dirs_to_search.insert(0, entry.path)
                            # Otherwise, just add it to the back of the queue to scan later if time permits
                            elif len(dirs_to_search) < 200:  # Prevent memory bloat
                                dirs_to_search.append(entry.path)
            except (PermissionError, FileNotFoundError):
                continue

    return jsonify(results[:15])


if __name__ == "__main__":
    print("=====================================================")
    print("📡 Windows Live System Monitor Bridge is RUNNING!")
    print(f"👤 Administrator Mode: {'YES' if is_admin() else 'NO'}")
    print("Feeding real Windows application data on port 5000...")
    print("Leave this window open and open your HTML file.")
    print("=====================================================")
    app.run(port=5000)