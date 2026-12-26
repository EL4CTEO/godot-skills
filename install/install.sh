#!/usr/bin/env bash
# Install godot-agent-skills for your AI agent(s).
#   ./install/install.sh [--agent claude|agents|codex|opencode|gemini|copilot|cursor|all]...
#                        [--scope user|project] [--project DIR] [--copy] [--uninstall] [--skills a,b]
# Defaults: --agent claude --agent agents  --scope user  (symlinks; --copy to copy)
# "agents" = ~/.agents/skills, read by Codex, OpenCode, Gemini CLI, GitHub Copilot and Cursor.
set -euo pipefail
ROOT="$(cd "$(dirname "$0")/.." && pwd)"
AGENTS=() SCOPE=user PROJECT="$PWD" MODE=link UNINSTALL=0 ONLY=""
# skills removed or merged in 2.0: cleaned up on a full install or uninstall
RETIRED="godot-xr godot-3d-rendering godot-3d-gameplay godot-editor-tooling godot-export-ci godot-mobile-web"
while [ $# -gt 0 ]; do
  case "$1" in
    --agent) AGENTS+=("$2"); shift 2 ;;
    --scope) SCOPE="$2"; shift 2 ;;
    --project) mkdir -p "$2"; PROJECT="$(cd "$2" && pwd)"; SCOPE=project; shift 2 ;;
    --copy) MODE=copy; shift ;;
    --uninstall) UNINSTALL=1; shift ;;
    --skills) ONLY="$2"; shift 2 ;;
    -h|--help) sed -n '2,6p' "$0"; exit 0 ;;
    *) echo "unknown arg $1"; exit 1 ;;
  esac
done
[ ${#AGENTS[@]} -eq 0 ] && AGENTS=(claude agents)
[[ " ${AGENTS[*]} " == *" all "* ]] && AGENTS=(claude agents opencode gemini copilot cursor)

target() {  # $1 agent -> skills dir
  local u="$HOME" p="$PROJECT"
  case "$1:$SCOPE" in
    claude:user) echo "$u/.claude/skills" ;;      claude:project) echo "$p/.claude/skills" ;;
    agents:user|codex:user) echo "$u/.agents/skills" ;; agents:project|codex:project) echo "$p/.agents/skills" ;;
    opencode:user) echo "$u/.config/opencode/skills" ;; opencode:project) echo "$p/.opencode/skills" ;;
    gemini:user) echo "$u/.gemini/skills" ;;      gemini:project) echo "$p/.gemini/skills" ;;
    copilot:user) echo "$u/.copilot/skills" ;;    copilot:project) echo "$p/.github/skills" ;;
    cursor:user) echo "$u/.cursor/skills" ;;      cursor:project) echo "$p/.cursor/skills" ;;
    *) echo "unknown agent $1" >&2; exit 1 ;;
  esac
}

for name in ${ONLY//,/ }; do
  [ -f "$ROOT/skills/$name/SKILL.md" ] || { echo "unknown skill $name" >&2; exit 1; }
done

for a in "${AGENTS[@]}"; do
  dst="$(target "$a")"; n=0
  [ $UNINSTALL -eq 1 ] || mkdir -p "$dst"
  if [ -z "$ONLY" ]; then for old in $RETIRED; do rm -rf "${dst:?}/$old"; done; fi
  for s in "$ROOT"/skills/*/; do
    name="$(basename "$s")"
    [ -f "$s/SKILL.md" ] || continue  # leftover folder (e.g. __pycache__ of a removed skill)
    [ -n "$ONLY" ] && [[ ",$ONLY," != *",$name,"* ]] && continue
    rm -rf "${dst:?}/$name"
    if [ $UNINSTALL -eq 0 ]; then
      if [ $MODE = link ]; then ln -s "${s%/}" "$dst/$name"; else
        cp -R "${s%/}" "$dst/$name"
        find "$dst/$name" -type d -name __pycache__ -prune -exec rm -rf {} +
      fi
    fi
    n=$((n+1))
  done
  echo "$([ $UNINSTALL -eq 1 ] && echo removed || echo installed) $n skills -> $dst ($a)"
done
