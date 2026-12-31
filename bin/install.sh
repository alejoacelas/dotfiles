#!/usr/bin/env bash
# Symlink tracked dotfiles into the locations each tool reads from.
#
# Idempotent and safe to re-run:
#   - already linked correctly        -> no-op
#   - real file/dir in the way, repo doesn't track it yet -> move it into the repo (first-run migration)
#   - real file/dir in the way, repo already tracks it    -> back it up as <path>.pre-symlink.<timestamp>
set -euo pipefail

# These files configure only the main Mac; the other Mac and the agent server keep their own.
if [ "$(uname)" != Darwin ]; then
  echo "install.sh configures only the Mac; the server keeps its own configuration." >&2
  exit 1
fi

DOTFILES="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"

link() {  # link <repo-relative source> <absolute home target>
  local src="$DOTFILES/$1" dst="$2"
  mkdir -p "$(dirname "$src")" "$(dirname "$dst")"
  if [ -L "$dst" ] && [ "$(readlink "$dst")" = "$src" ]; then
    printf '  ok      %s\n' "${dst/#$HOME/~}"; return
  fi
  [ -L "$dst" ] && unlink "$dst"
  if [ -e "$dst" ] && [ ! -e "$src" ]; then
    mv "$dst" "$src";  printf '  moved   %s -> repo\n' "${dst/#$HOME/~}"
  elif [ -e "$dst" ]; then
    local b="$dst.pre-symlink.$(date +%Y%m%d%H%M%S)"
    mv "$dst" "$b";    printf '  backed  %s\n' "${b/#$HOME/~}"
  fi
  ln -s "$src" "$dst"; printf '  linked  %s\n' "${dst/#$HOME/~}"
}

real_dir() {  # real_dir <absolute path>; replace an old whole-directory link safely
  local dst="$1"
  if [ -L "$dst" ]; then
    local b="$dst.pre-directory.$(date +%Y%m%d%H%M%S)"
    mv "$dst" "$b"
    mkdir -p "$dst"
    printf '  backed  %s\n' "${b/#$HOME/~}"
  elif [ -e "$dst" ] && [ ! -d "$dst" ]; then
    local b="$dst.pre-directory.$(date +%Y%m%d%H%M%S)"
    mv "$dst" "$b"
    mkdir -p "$dst"
    printf '  backed  %s\n' "${b/#$HOME/~}"
  else
    mkdir -p "$dst"
  fi
}

prune_stale_dotfiles_skill_links() {  # prune_stale_dotfiles_skill_links <registry>
  local root="$1" skill target
  [ -d "$root" ] || return 0
  for skill in "$root"/*; do
    [ -L "$skill" ] || continue
    target="$(readlink "$skill")"
    case "$target" in
      "$DOTFILES"/skills/*|"$DOTFILES"/claude/skills/*|"$DOTFILES"/codex/skills/*|"$DOTFILES"/private-skills/skills/*|"$DOTFILES"/private-skills/claude/skills/*|"$DOTFILES"/private-skills/codex/skills/*)
        if [ ! -e "$skill" ]; then
          unlink "$skill"
          printf '  pruned  %s (stale dotfiles skill)\n' "${skill/#$HOME/~}"
        fi
        ;;
    esac
  done
}

echo "Linking dotfiles from $DOTFILES"
link agents/AGENTS.md   "$HOME/.claude/CLAUDE.md"
# Keep the personal skills directory real. Standard skill installers place their own
# entries here; tracked dotfiles skills join them as per-skill links.
real_dir "$HOME/.claude/skills"
for skill in "$DOTFILES"/skills/* "$DOTFILES"/private-skills/skills/* "$DOTFILES"/claude/skills/* "$DOTFILES"/private-skills/claude/skills/*; do
  [ -e "$skill" ] || continue
  name="$(basename "$skill")"
  link "${skill#"$DOTFILES"/}" "$HOME/.claude/skills/$name"
done
prune_stale_dotfiles_skill_links "$HOME/.claude/skills"
for skill in "$HOME"/.claude/skills/*; do
  if [ -L "$skill" ] && [ ! -e "$skill" ]; then
    printf '  broken  %s -> %s\n' "${skill/#$HOME/~}" "$(readlink "$skill")" >&2
    exit 1
  fi
done
# Both tools read the same canonical agent instructions.
link agents/AGENTS.md   "$HOME/.codex/AGENTS.md"
link codex/hooks.json   "$HOME/.codex/hooks.json"
link codex/rules        "$HOME/.codex/rules"
# Codex owns ~/.codex/skills/.system, so link each compatible skill without replacing
# the directory. ~/.agents/skills is the universal skills root. Shared sources
# install in both clients automatically.
real_dir "$HOME/.agents/skills"
for skill in "$DOTFILES"/skills/* "$DOTFILES"/private-skills/skills/* "$DOTFILES"/codex/skills/* "$DOTFILES"/private-skills/codex/skills/*; do
  [ -e "$skill" ] || continue
  name="$(basename "$skill")"
  link "${skill#"$DOTFILES"/}" "$HOME/.agents/skills/$name"
  link "${skill#"$DOTFILES"/}" "$HOME/.codex/skills/$name"
done
prune_stale_dotfiles_skill_links "$HOME/.agents/skills"
prune_stale_dotfiles_skill_links "$HOME/.codex/skills"
# Antigravity (and Gemini CLI) share the same global instructions and skills.
link agents/AGENTS.md   "$HOME/.gemini/config/AGENTS.md"
link agents/AGENTS.md   "$HOME/.gemini/GEMINI.md"
real_dir "$HOME/.gemini/config/skills"
for skill in "$DOTFILES"/skills/* "$DOTFILES"/private-skills/skills/*; do
  [ -e "$skill" ] || continue
  name="$(basename "$skill")"
  link "${skill#"$DOTFILES"/}" "$HOME/.gemini/config/skills/$name"
done
prune_stale_dotfiles_skill_links "$HOME/.gemini/config/skills"
# One Codex configuration for every session.
link codex/config.toml "$HOME/.codex/config.toml"
link shell/zprofile       "$HOME/.zprofile"
link git/gitconfig        "$HOME/.gitconfig"
link claude/settings.json "$HOME/.claude/settings.json"

# Keep Warp presets tracked while preserving other locally created configs.
for config in "$DOTFILES"/warp/tab_configs/*.toml; do
  [ -e "$config" ] || continue
  link "${config#"$DOTFILES"/}" "$HOME/.warp/tab_configs/$(basename "$config")"
done

# Enable the repo's tracked git hooks (the secret-scan pre-commit guard).
git -C "$DOTFILES" config core.hooksPath hooks

link bin/proj "$HOME/.local/bin/proj"
link bin/op-agent "$HOME/.local/bin/op-agent"
link bin/agent-chrome "$HOME/.local/bin/agent-chrome"
link skills/find-tools/find.py "$HOME/.local/bin/agent-tools"
link skills/measure-reach/reach.py "$HOME/.local/bin/measure-reach"
link skills/search-web/scripts/web-research "$HOME/.local/bin/web-research"
link skills/search-web/scripts/brave.py "$HOME/.local/bin/brave-search"
link skills/use-x/scripts/xread.py "$HOME/.local/bin/xread"
link skills/use-youtube/scripts/collect.py "$HOME/.local/bin/yt-collect"
link bin/typeform "$HOME/.local/bin/typeform"
link bin/model-usage "$HOME/.local/bin/model-usage"
link bin/check-draft "$HOME/.local/bin/check-draft"
link skills/summarize-call/scripts/granola.py "$HOME/.local/bin/granola"
link ../clerk/tools/msgs "$HOME/.local/bin/msgs"
link warp/keybindings.yaml "$HOME/.warp/keybindings.yaml"

# launchd jobs: copy each tracked job into ~/Library/LaunchAgents (launchd won't load a
# symlinked job) and reload it when it changed.
for plist in "$DOTFILES"/launchd/*.plist "$HOME"/best/systems/day-timeline/mac/*.plist; do
  [ -e "$plist" ] || continue
  dst="$HOME/Library/LaunchAgents/$(basename "$plist")"
  if cmp -s "$plist" "$dst"; then printf '  ok      %s\n' "${dst/#$HOME/~}"; continue; fi
  mkdir -p "$(dirname "$dst")"
  cp "$plist" "$dst"
  launchctl bootout "gui/$(id -u)" "$dst" 2>/dev/null || true
  launchctl bootstrap "gui/$(id -u)" "$dst"
  printf '  loaded  %s\n' "${dst/#$HOME/~}"
done

# Create the ~/best container folders.
BEST_ROOT="$HOME/best"
mkdir -p "$BEST_ROOT"
# Claude Code 2.1.277+ reads AGENTS.md natively; do not recreate project shims.
for folder in work orgs personal systems archive; do
  mkdir -p "$BEST_ROOT/$folder"
done

# Keep machine-local or secret settings in ~/.claude/settings.local.json (untracked) —
# never in the tracked settings.json linked above.
echo "Done."
