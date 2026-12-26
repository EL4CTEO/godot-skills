"""Shared helpers for godot-agent-skills scripts (stdlib only, Python 3.9+).

Edit shared/_godotx.py only; tools/sync_shared.py copies it into skills/*/scripts/.
Finds the Godot executable, runs it headless, parses its error output, prints compact JSON.
"""
import glob
import json
import os
import pathlib
import re
import shutil
import subprocess
import sys

TARGET = (4, 8)  # skills are written for Godot 4.8.x
ERR_RE = re.compile(r"^(SCRIPT ERROR|ERROR|WARNING|USER ERROR|USER WARNING|SCRIPT WARNING):\s*(.*)$")
AT_RE = re.compile(r"^\s+at:\s*(.*?)\s*\((.*?):(\d+)\)\s*$")
FRAME_RE = re.compile(r"^\s+\[\d+\]\s.*\((.+?):(\d+)\)\s*$")  # "[0] _ready (res://main.gd:7)" in a script backtrace


def emit(obj, code=None):
    """Print one compact JSON object and optionally exit."""
    print(json.dumps(obj, separators=(",", ":"), ensure_ascii=False, default=str))
    if code is not None:
        sys.exit(code)


def _candidates():
    for k in ("GODOT_EXE", "GODOT", "GODOT_BIN"):
        if os.environ.get(k):
            yield os.environ[k]
    for n in ("godot-mono", "godot4-mono", "godot", "godot4"):
        p = shutil.which(n)
        if p:
            yield p
    home = pathlib.Path.home()
    pats = []
    if os.name == "nt":
        la = os.environ.get("LOCALAPPDATA", str(home / "AppData/Local"))
        for base in (f"{la}/Programs/Godot", f"{la}/Godot", "C:/Program Files/Godot", "C:/Godot",
                     str(home / "Godot"), str(home / "Downloads"), str(home / "Desktop"),
                     "C:/Program Files (x86)/Steam/steamapps/common/Godot Engine"):
            # shallow patterns only: recursive globs over Desktop/Downloads can take minutes
            pats += [f"{base}/Godot_v4*.exe", f"{base}/*/Godot_v4*.exe", f"{base}/*/*/Godot_v4*.exe"]
    elif sys.platform == "darwin":
        pats += ["/Applications/Godot*.app/Contents/MacOS/Godot",
                 str(home / "Applications/Godot*.app/Contents/MacOS/Godot")]
    else:
        pats += [str(home / ".local/bin/Godot_v4*"), str(home / "bin/Godot_v4*"), "/opt/godot*/Godot_v4*",
                 str(home / ".local/share/godot/*/Godot_v4*")]
    found = []
    for pat in pats:
        found += glob.glob(pat)
    # newest version first, mono and console builds preferred
    def key(p):
        v = re.findall(r"v(\d+)\.(\d+)(?:\.(\d+))?", p)
        ver = tuple(int(x or 0) for x in v[-1]) if v else (0, 0, 0)
        return (ver, "mono" in p.lower(), "console" in p.lower())
    for p in sorted(found, key=key, reverse=True):
        if "template" not in p.lower():
            yield p


def find_godot():
    """Return the path of a Godot 4 executable, or None. GODOT_EXE overrides discovery."""
    for p in _candidates():
        if p and os.path.isfile(p):
            p = os.path.normpath(p)
            if os.name == "nt" and not p.lower().endswith("_console.exe"):
                con = p[:-4] + "_console.exe"
                if os.path.isfile(con):
                    return con  # console build: stdout is captured reliably
            return p
    return None


def godot_or_exit():
    exe = find_godot()
    if not exe:
        emit({"ok": False, "error": "Godot not found; set GODOT_EXE to the Godot 4.8 executable (the .NET build for C# projects)"}, 2)
    return exe


def version(exe):
    out = subprocess.run([exe, "--version"], capture_output=True, text=True, timeout=60,
                         encoding="utf-8", errors="replace").stdout.strip().splitlines()
    return out[-1] if out else ""


def is_mono(exe):
    return "mono" in version(exe) or "mono" in os.path.basename(exe).lower()


def find_project(start="."):
    """Walk up from start to the folder holding project.godot."""
    p = pathlib.Path(start).resolve()
    if p.is_file():
        p = p.parent
    for d in (p, *p.parents):
        if (d / "project.godot").is_file():
            return d
    return None


def project_or_exit(start="."):
    d = find_project(start)
    if not d:
        emit({"ok": False, "error": f"no project.godot at or above {start}"}, 2)
    return d


def run(args, project=None, timeout=600, headless=True, exe=None):
    """Run Godot. Returns dict(rc, out, err). Adds --headless and --path <project>."""
    exe = exe or godot_or_exit()
    cmd = [exe] + (["--headless"] if headless else []) + (["--path", str(project)] if project else []) + list(args)
    try:
        # stdin=DEVNULL: a "-d" debugger prompt or any read can never block an agent's run
        p = subprocess.run(cmd, capture_output=True, text=True, timeout=timeout, encoding="utf-8", errors="replace",
                           stdin=subprocess.DEVNULL)
        return {"rc": p.returncode, "out": p.stdout, "err": p.stderr, "cmd": cmd}
    except subprocess.TimeoutExpired as e:
        return {"rc": -1, "out": (e.stdout or b"").decode("utf-8", "replace") if isinstance(e.stdout, bytes) else (e.stdout or ""),
                "err": f"timeout after {timeout}s", "cmd": cmd}


def _is_script(path):
    return path.startswith(("res://", "user://")) or path.endswith((".gd", ".cs", ".tscn", ".tres"))


def parse_messages(text, keep_engine=False):
    """Parse Godot's 'ERROR: msg' + '   at: func (file:line)' pairs into dicts.

    Errors raised inside the engine (push_error, a missing node, ...) point at C++ sources: they are
    relocated to the first script frame of their backtrace. keep_engine=False drops the ones that
    have no script frame and don't name a project file. Identical messages are merged ("count").
    """
    msgs, cur, last = [], None, None
    for line in text.splitlines():
        m = ERR_RE.match(line)
        if m:
            cur = {"type": m.group(1).lower().replace(" ", "_"), "msg": m.group(2).strip()}
            msgs.append(cur)
            last = cur
            continue
        f = FRAME_RE.match(line)
        if f:
            if last is not None and _is_script(f.group(1)) and not _is_script(last.get("file", "")):
                last["file"], last["line"] = f.group(1), int(f.group(2))
            continue
        a = AT_RE.match(line)
        if a and cur is not None and "file" not in cur:
            cur["file"], cur["line"] = a.group(2), int(a.group(3))
            cur = None
        elif cur is not None and line.strip() and not line.startswith(("[", " ")) and len(cur["msg"]) < 600:
            cur["msg"] += " | " + line.strip()  # multi-line message (e.g. export configuration errors)
    if not keep_engine:
        msgs = [m for m in msgs if "file" not in m or _is_script(m["file"]) or "res://" in m["msg"]]
    seen, out = {}, []
    for m in msgs:
        k = (m.get("file"), m.get("line"), m["type"])
        k = k if m["type"] == "script_error" else (*k, m["msg"])
        if k not in seen:
            seen[k] = m
            out.append(m)
        elif m["msg"] == seen[k]["msg"]:  # e.g. the same error every frame
            seen[k]["count"] = seen[k].get("count", 1) + 1
        # else: a parse error that Godot repeats with different wording
    return out


def import_needed(root):
    """True when the global class cache is missing or doesn't match the class_name lines on disk.

    Lets callers skip the slow --import after edits that don't add, rename, move or remove a class.
    """
    root = pathlib.Path(root)
    cache = root / ".godot" / "global_script_class_cache.cfg"
    if not cache.is_file():
        return True
    text, stamp, known = cache.read_text("utf-8", "replace"), cache.stat().st_mtime, {}
    for entry in re.findall(r"\{(.*?)\}", text, re.S):
        name, path = re.search(r'"class": &"(\w+)"', entry), re.search(r'"path": "([^"]+)"', entry)
        if name and path:
            known[path.group(1)] = name.group(1)
    if any(not (root / p[len("res://"):]).is_file() for p in known):
        return True
    for dp, dns, fns in os.walk(root):
        dns[:] = [] if ".gdignore" in fns else [d for d in dns if not d.startswith(".")]
        for fn in fns:
            f = pathlib.Path(dp) / fn
            if fn.endswith(".gd") and ".gdignore" not in fns:
                res = "res://" + f.relative_to(root).as_posix()
                if res in known and f.stat().st_mtime <= stamp:
                    continue
                m = re.search(r"^(?:@\w+(?:\(.*?\))?\s+)*class_name\s+(\w+)", f.read_text("utf-8", "replace"), re.M)
                if (m.group(1) if m else None) != known.get(res):
                    return True
    return False


def cache_dir():
    base = os.environ.get("GODOT_SKILLS_CACHE")
    if not base:
        if os.name == "nt":
            base = os.path.join(os.environ.get("LOCALAPPDATA", str(pathlib.Path.home())), "godot-agent-skills")
        else:
            base = os.path.join(os.environ.get("XDG_CACHE_HOME", str(pathlib.Path.home() / ".cache")), "godot-agent-skills")
    os.makedirs(base, exist_ok=True)
    return pathlib.Path(base)


def res_path(project, path):
    """Absolute/relative file path -> res:// path (unchanged if already res://)."""
    if str(path).startswith("res://"):
        return str(path)
    rel = pathlib.Path(path).resolve().relative_to(pathlib.Path(project).resolve())
    return "res://" + rel.as_posix()


def runner(script_file, name):
    """Absolute path of a GDScript helper shipped next to script_file (pass __file__)."""
    return str(pathlib.Path(script_file).resolve().parent / name)
