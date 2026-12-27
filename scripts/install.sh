#!/usr/bin/env bash
# Install agent-hub into the home directory by creating symlinks.
# Idempotent; never overwrites or removes anything that is not a link into this hub.
set -euo pipefail

usage() {
  cat <<'USAGE'
Usage: install.sh [--targets LIST] [--dry-run] [--uninstall] [-h]

Targets (comma-separated, default: agents,copilot,opencode):
  agents          skills/<name>          -> ~/.agents/skills/<name>
  copilot         instructions + agents  -> ~/.copilot/instructions/, ~/.copilot/agents/
  copilot-skills  skills/<name>          -> ~/.copilot/skills/<name>   (opt-in)
  opencode        instructions + agents  -> ~/.config/opencode/AGENTS.md, ~/.config/opencode/agents/

Options:
  --dry-run    print the actions, change nothing
  --uninstall  remove only the links that point into this hub
USAGE
}

HUB="$(cd -P "$(dirname "${BASH_SOURCE[0]}")/.." && pwd -P)"
TARGETS="agents,copilot,opencode"
DRY_RUN=0
UNINSTALL=0
N_OK=0
N_CHANGED=0
N_REMOVED=0
N_SKIPPED=0

while [ $# -gt 0 ]; do
  case "$1" in
    --targets)
      [ $# -ge 2 ] || { echo "error: --targets needs a value" >&2; exit 2; }
      TARGETS="$2"
      shift 2
      ;;
    --dry-run) DRY_RUN=1; shift ;;
    --uninstall) UNINSTALL=1; shift ;;
    -h | --help) usage; exit 0 ;;
    *) echo "error: unknown option: $1" >&2; usage >&2; exit 2 ;;
  esac
done

has_target() {
  case ",$TARGETS," in
    *",$1,"*) return 0 ;;
    *) return 1 ;;
  esac
}

OLD_IFS="$IFS"
IFS=','
for t in $TARGETS; do
  case "$t" in
    agents | copilot | copilot-skills | opencode) ;;
    *) IFS="$OLD_IFS"; echo "error: unknown target: $t" >&2; exit 2 ;;
  esac
done
IFS="$OLD_IFS"

# True if the link target is inside this hub.
is_ours() {
  case "$1" in
    "$HUB"/*) return 0 ;;
    *) return 1 ;;
  esac
}

link_one() {
  local src="$1" dest="$2" cur
  if [ -L "$dest" ]; then
    cur="$(readlink "$dest")"
    if [ "$cur" = "$src" ]; then
      echo "ok       $dest"
      N_OK=$((N_OK + 1))
      return 0
    fi
    if is_ours "$cur"; then
      echo "replace  $dest -> $src"
      if [ "$DRY_RUN" -eq 0 ]; then
        rm "$dest"
        ln -s "$src" "$dest"
      fi
      N_CHANGED=$((N_CHANGED + 1))
      return 0
    fi
    echo "SKIP (foreign)  $dest (link to $cur)"
    N_SKIPPED=$((N_SKIPPED + 1))
    return 0
  fi
  if [ -e "$dest" ]; then
    echo "SKIP (foreign)  $dest (not a link)"
    N_SKIPPED=$((N_SKIPPED + 1))
    return 0
  fi
  echo "link     $dest -> $src"
  if [ "$DRY_RUN" -eq 0 ]; then
    mkdir -p "$(dirname "$dest")"
    ln -s "$src" "$dest"
  fi
  N_CHANGED=$((N_CHANGED + 1))
}

# Remove our links in a location: all of them (uninstall) or only those whose source is gone.
prune_in() {
  local entry cur
  for entry in "$@"; do
    [ -L "$entry" ] || continue
    cur="$(readlink "$entry")"
    is_ours "$cur" || continue
    if [ "$UNINSTALL" -eq 1 ] || [ ! -e "$entry" ]; then
      echo "remove   $entry"
      if [ "$DRY_RUN" -eq 0 ]; then
        rm "$entry"
      fi
      N_REMOVED=$((N_REMOVED + 1))
    fi
  done
}

link_skills() {
  local dest_dir="$1" dir
  for dir in "$HUB"/skills/*/; do
    [ -f "${dir}SKILL.md" ] || continue
    dir="${dir%/}"
    link_one "$dir" "$dest_dir/$(basename "$dir")"
  done
}

link_files() {
  local pattern_dir="$1" suffix="$2" dest_dir="$3" file
  for file in "$pattern_dir"/*"$suffix"; do
    [ -f "$file" ] || continue
    link_one "$file" "$dest_dir/$(basename "$file")"
  done
}

INSTR="$HUB/instructions/agent-hub.instructions.md"

if has_target agents; then
  prune_in "$HOME"/.agents/skills/*
  if [ "$UNINSTALL" -eq 0 ]; then link_skills "$HOME/.agents/skills"; fi
fi
if has_target copilot-skills; then
  prune_in "$HOME"/.copilot/skills/*
  if [ "$UNINSTALL" -eq 0 ]; then link_skills "$HOME/.copilot/skills"; fi
fi
if has_target copilot; then
  prune_in "$HOME"/.copilot/instructions/* "$HOME"/.copilot/agents/*
  if [ "$UNINSTALL" -eq 0 ]; then
    if [ -f "$INSTR" ]; then
      link_one "$INSTR" "$HOME/.copilot/instructions/agent-hub.instructions.md"
    fi
    link_files "$HUB/agents/copilot" ".agent.md" "$HOME/.copilot/agents"
  fi
fi
if has_target opencode; then
  prune_in "$HOME/.config/opencode/AGENTS.md" "$HOME"/.config/opencode/agents/*
  if [ "$UNINSTALL" -eq 0 ]; then
    if [ -f "$INSTR" ]; then
      link_one "$INSTR" "$HOME/.config/opencode/AGENTS.md"
    fi
    link_files "$HUB/agents/opencode" ".md" "$HOME/.config/opencode/agents"
  fi
fi

prefix=""
if [ "$DRY_RUN" -eq 1 ]; then prefix="(dry run) "; fi
echo "${prefix}ok=$N_OK changed=$N_CHANGED removed=$N_REMOVED skipped=$N_SKIPPED"
echo "Reload VS Code (Developer: Reload Window) and start a new chat to pick up changes."
