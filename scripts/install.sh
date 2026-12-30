#!/usr/bin/env bash
# 把三个 skill 软链到用户级目录，改仓库即生效；可重复执行。
#   ~/.agents/skills  Gemini CLI、Antigravity CLI
#   ~/.claude/skills  Claude Code
#   ~/.codex/skills   Codex
# 目标位置已有别的内容时报错退出，不覆盖。
set -euo pipefail

root="$(cd "$(dirname "$0")/.." && pwd -P)"
skills=(design-principles project-goals empirical-research)
dirs=("$HOME/.agents/skills" "$HOME/.claude/skills" "$HOME/.codex/skills")

for dir in "${dirs[@]}"; do
  for skill in "${skills[@]}"; do
    link="$dir/$skill"
    if [[ -e "$link" || -L "$link" ]] && [[ "$(readlink "$link" || true)" != "$root/skills/$skill" ]]; then
      echo "已存在，未覆盖：$link" >&2
      exit 1
    fi
  done
done

for dir in "${dirs[@]}"; do
  mkdir -p "$dir"
  for skill in "${skills[@]}"; do
    [[ -L "$dir/$skill" ]] || ln -s "$root/skills/$skill" "$dir/$skill"
    echo "$dir/$skill"
  done
done
