#!/usr/bin/env bash
# Updates the site to a commit that has passed CI, then restarts it.
#
# GitHub Actions runs this over SSH. The server uses its own copy at
# /home/yichao/deploy-invest7.sh, so copy the file there again after changing it.
# The deploy key in ~/.ssh/authorized_keys can run only this script. SSH puts what
# the client asked for, which must be a commit id, in SSH_ORIGINAL_COMMAND.

set -euo pipefail

APP_DIR="${APP_DIR:-/home/yichao/invest7}"
# SSH commands do not load the login profile, so add the folder uv installs to.
export PATH="$HOME/.local/bin:$PATH"

commit="${SSH_ORIGINAL_COMMAND:-}"
if [[ ! "$commit" =~ ^[0-9a-f]{40}$ ]]; then
    echo "Expected a full commit id." >&2
    exit 1
fi

cd "$APP_DIR"
if [[ "$(git branch --show-current)" != "main" ]]; then
    echo "The server is not on the main branch." >&2
    exit 1
fi

git fetch origin main
if ! git merge-base --is-ancestor "$commit" origin/main; then
    echo "Commit $commit is not on main." >&2
    exit 1
fi

# Git ignores .env and portfolio.db, so updating the code leaves them alone.
git merge --ff-only "$commit"
uv sync --locked --no-dev
sudo -n systemctl restart invest7

# Fail the deployment if the site does not answer after the restart.
curl --fail --silent --show-error --output /dev/null \
    --retry 10 --retry-delay 1 --retry-connrefused --max-time 5 \
    http://127.0.0.1:8000/
echo "Deployed $(git rev-parse --short HEAD)."
