#!/usr/bin/env bash
set -euo pipefail
test "$GITHUB_REPOSITORY" = Djochrist/software-releases
test "$GITHUB_REF" = refs/heads/main
test "$GITHUB_ACTOR" = Djochrist
test "$GITHUB_TRIGGERING_ACTOR" = Djochrist
gh auth setup-git --hostname github.com
git push --dry-run origin HEAD:refs/heads/main
test "$(gh api "repos/$GITHUB_REPOSITORY/pages" --jq '.source.branch+.source.path')" = main/docs
gh api -X POST "repos/$GITHUB_REPOSITORY/pages/builds" --jq .status
