#!/usr/bin/env python3
"""Lint skills against the Agent Skills spec + this repo's token budgets.

Checks: frontmatter (name/description rules, name == dir), SKILL.md <= 500 lines and
token budget, references <= ~3k tokens (split by topic), relative links resolve, scripts compile with a Usage docstring, every
reference file is linked from its SKILL.md, _godotx copies in sync.
Usage: python tools/validate_skills.py [--strict]   (--strict: warnings fail too)
"""
import ast
import pathlib
import re
import sys

ROOT = pathlib.Path(__file__).resolve().parent.parent
NAME_RE = re.compile(r"^[a-z0-9]+(-[a-z0-9]+)*$")
DESC_TARGET, DESC_MAX = 400, 1024
TOK_WARN, TOK_MAX, LINES_MAX = 3000, 5000, 500
REF_WARN = 3000  # agents read a reference whole: split bigger ones by topic
LINK_RE = re.compile(r"\]\(([^)#\s]+)(?:#[^)]*)?\)")
QUOTED_SCALAR = r""""(?:[^"\\]|\\.)*"|'(?:[^']|'')*'"""
FIELD_RE = re.compile(rf"^({QUOTED_SCALAR}|[\w.-]+)[ \t]*:[ \t]*(.*)$")
QUOTED_VALUE_RE = re.compile(rf"({QUOTED_SCALAR})(?:[ \t]+#.*)?")
BLOCK_HEADER_RE = re.compile(r"[>|](?:[+-][1-9]?|[1-9][+-]?)?(?:[ \t]+#.*)?")
PLAIN_SCALAR_TRAP_RE = re.compile(r"^#|:[ \t]|:$|[ \t]#")


def tokens(text):
    return len(text) // 4  # rough, model-agnostic


def frontmatter(text, *, unsafe_plain_fields=None):
    if not text.startswith("---\n"):
        return None, text
    end = text.find("\n---", 4)
    if end < 0:
        return None, text
    fm, body = {}, text[end + 4:].lstrip("\n")
    key = mode = None
    for line in text[4:end].splitlines():
        m = FIELD_RE.match(line)
        if m:
            key, val = m.group(1).strip("\"'"), m.group(2).strip()
            fm[key] = ""
        elif mode is not None and key != "metadata" and line.startswith(" "):
            val = line.strip()
            if mode == "plain" and val.startswith("#"):
                continue
        else:
            continue

        if m or (mode == "plain" and not fm[key]):
            quoted = QUOTED_VALUE_RE.fullmatch(val)
            if quoted:
                mode, val = None, quoted.group(1)[1:-1]
            elif val.startswith(('"', "'")):
                mode = "quoted_dq" if val.startswith('"') else "quoted_sq"
                val = val[1:]
            elif BLOCK_HEADER_RE.fullmatch(val):
                mode, val = "block", ""
            elif val.startswith(("[", "{")):
                mode = "flow"
            elif key == "metadata" and (not val or val.startswith("#")):
                mode, val = None, ""
            else:
                mode = "plain"
        elif mode in ("quoted_dq", "quoted_sq"):
            # Reuse the one-line escape rules to detect a closing quote on this line.
            quote = '"' if mode == "quoted_dq" else "'"
            quoted = QUOTED_VALUE_RE.fullmatch(quote + val)
            if quoted:
                mode, val = None, quoted.group(1)[1:-1]

        if mode == "plain":
            if (unsafe_plain_fields is not None and PLAIN_SCALAR_TRAP_RE.search(val)
                    and key not in unsafe_plain_fields):
                unsafe_plain_fields.append(key)
            if val.startswith("#"):
                mode, val = None, ""
        fm[key] = (fm[key] + " " + val).strip() if fm[key] else val
    return fm, body


def check_skill(d, errs, warns):
    rel = d.relative_to(ROOT)
    md = d / "SKILL.md"
    if not md.exists():
        errs.append(f"{rel}: missing SKILL.md")
        return
    text = md.read_text("utf-8")
    unsafe_plain_fields = []
    fm, body = frontmatter(text, unsafe_plain_fields=unsafe_plain_fields)
    if fm is None:
        errs.append(f"{rel}: no YAML frontmatter")
        return
    name, desc = fm.get("name", ""), fm.get("description", "")
    if not NAME_RE.match(name) or len(name) > 64:
        errs.append(f"{rel}: invalid name {name!r}")
    if name != d.name:
        errs.append(f"{rel}: name {name!r} != dir {d.name!r}")
    for key in unsafe_plain_fields:
        errs.append(f"{rel}: {key} has an unsafe YAML plain scalar "
                    "(quote values that start with '#', contain ': ' or ' #', or end with ':')")
    if not 1 <= len(desc) <= DESC_MAX:
        errs.append(f"{rel}: description length {len(desc)} (1-{DESC_MAX})")
    elif len(desc) > DESC_TARGET:
        warns.append(f"{rel}: description {len(desc)} chars > target {DESC_TARGET}")
    n_lines, n_tok = body.count("\n") + 1, tokens(body)
    if n_lines > LINES_MAX:
        errs.append(f"{rel}: SKILL.md body {n_lines} lines > {LINES_MAX}")
    if n_tok > TOK_MAX:
        errs.append(f"{rel}: SKILL.md ~{n_tok} tokens > {TOK_MAX}")
    elif n_tok > TOK_WARN:
        warns.append(f"{rel}: SKILL.md ~{n_tok} tokens > {TOK_WARN}")
    for f in [md, *d.glob("references/*.md")]:
        for link in LINK_RE.findall(f.read_text("utf-8")):
            if "://" in link or link.startswith("mailto:"):
                continue
            if not (f.parent / link).resolve().exists():
                errs.append(f"{f.relative_to(ROOT)}: broken link {link}")
    for py in d.glob("scripts/*.py"):
        src = py.read_text("utf-8")
        try:
            tree = ast.parse(src)
        except SyntaxError as e:
            errs.append(f"{py.relative_to(ROOT)}: syntax error {e}")
            continue
        if py.name == "_godotx.py":
            continue
        doc = ast.get_docstring(tree) or ""
        if "Usage" not in doc:
            errs.append(f"{py.relative_to(ROOT)}: docstring lacks 'Usage'")
        if "_godotx" in src and not (py.parent / "_godotx.py").exists():
            errs.append(f"{py.relative_to(ROOT)}: imports _godotx but no copy (run tools/sync_shared.py)")
    skill_text = md.read_text("utf-8")
    for ref in d.glob("references/*.md"):
        if f"references/{ref.name}" not in skill_text:
            warns.append(f"{ref.relative_to(ROOT)}: not linked from SKILL.md (agents won't find it)")
        n_ref = tokens(ref.read_text("utf-8"))
        if n_ref > REF_WARN:
            warns.append(f"{ref.relative_to(ROOT)}: ~{n_ref} tokens > {REF_WARN} (split it by topic)")
    return n_tok


def main():
    errs, warns, rows = [], [], []
    # a folder that only holds __pycache__ is what git leaves behind when a skill is removed
    skills = sorted(p for p in (ROOT / "skills").iterdir() if p.is_dir()
                    and any(f.is_file() and f.parent.name != "__pycache__" for f in p.rglob("*")))
    for d in skills:
        rows.append((d.name, check_skill(d, errs, warns)))
    shared = (ROOT / "shared" / "_godotx.py").read_bytes()
    for c in (ROOT / "skills").glob("*/scripts/_godotx.py"):
        if c.read_bytes() != shared:
            errs.append(f"{c.relative_to(ROOT)}: out of sync (run tools/sync_shared.py)")
    total = sum(t or 0 for _, t in rows)
    print(f"{len(skills)} skills, SKILL.md bodies ~{total} tokens total")
    for n, t in rows:
        print(f"  {n:<32} ~{t} tok")
    for w in warns:
        print("WARN ", w)
    for e in errs:
        print("ERROR", e)
    fail = errs or ("--strict" in sys.argv and warns)
    print("FAIL" if fail else "OK")
    return 1 if fail else 0


if __name__ == "__main__":
    sys.exit(main())
