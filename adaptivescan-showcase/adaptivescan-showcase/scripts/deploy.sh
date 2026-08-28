#!/usr/bin/env bash
# ---------------------------------------------------------------------------
# AdaptiveScan showcase — one-time publish, and every update after it.
#
#   ./scripts/deploy.sh            push the current state to GitHub
#   ./scripts/deploy.sh "message"  push with your own commit message
#
# The first push is followed by a one-time Vercel import (see DEPLOYMENT_GUIDE.md).
# Every push after that redeploys to the SAME production URL automatically.
# ---------------------------------------------------------------------------
set -euo pipefail

REPO_URL="https://github.com/rahmahussen562-bot/brain-tumor-detection.git"
SUBDIR="adaptivescan-showcase"
BRANCH="main"
MSG="${1:-Update AdaptiveScan showcase site}"

here="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
cd "$here"

echo "→ Building"
npm install --silent
npm run build

echo "→ Preparing the repository checkout"
work="$(mktemp -d)"
trap 'rm -rf "$work"' EXIT
git clone --depth 1 --branch "$BRANCH" "$REPO_URL" "$work/repo"

echo "→ Copying the site into $SUBDIR/"
rm -rf "$work/repo/$SUBDIR"
mkdir -p "$work/repo/$SUBDIR"
tar --exclude=./node_modules --exclude=./dist --exclude=./qa --exclude=./artifact \
    --exclude=./.git --exclude='./**/__pycache__' -cf - . \
  | (cd "$work/repo/$SUBDIR" && tar xf -)

cd "$work/repo"
if git diff --quiet && git diff --cached --quiet && [ -z "$(git status --porcelain)" ]; then
  echo "→ Nothing changed. Done."
  exit 0
fi

git add "$SUBDIR"
git -c user.name="${GIT_AUTHOR_NAME:-$(git config user.name || echo 'AdaptiveScan')}" \
    -c user.email="${GIT_AUTHOR_EMAIL:-$(git config user.email || echo 'noreply@example.com')}" \
    commit -m "$MSG"
git push origin "$BRANCH"

echo
echo "✓ Pushed to $REPO_URL ($BRANCH)"
echo "  If the Vercel project is already connected, it is redeploying now to the same production URL."
echo "  If this is the first push, import the repo at vercel.com with Root Directory: $SUBDIR"
