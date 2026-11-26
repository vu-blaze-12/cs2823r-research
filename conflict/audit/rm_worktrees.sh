#!/bin/zsh
# Remove specific finished relay-coordinator worktrees and their branches. Usage: rm_worktrees.sh <agent-id> [...]
cd "$(git rev-parse --show-toplevel)"
for a in "$@"; do git worktree remove --force ".claude/worktrees/agent-$a" && git branch -D "worktree-agent-$a" -q; done
git worktree list | wc -l
