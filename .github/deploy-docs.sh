#!/usr/bin/env bash
set -euo pipefail

case "$1" in
  preview) sed -i 's|/ChatTutorial/|/ChatTutorial/dev/|g' mkdocs.yml ;;
  stable) ;;
  *) exit 2 ;;
esac
mkdocs build --strict

git config user.name 'github-actions[bot]'
git config user.email '41898282+github-actions[bot]@users.noreply.github.com'
published=$(mktemp -d "${RUNNER_TEMP}/chatdocs.XXXXXX")
ref=$(git ls-remote --heads origin gh-pages)
if [[ -n "$ref" ]]; then
  git fetch --no-tags origin gh-pages:refs/heads/gh-pages
  git archive gh-pages | tar -x -C "$published"
fi

if [[ "$1" == preview ]]; then
  # Replace just the preview while keeping the last stable build intact.
  if [[ -e "$published/dev" ]]; then
    mv "$published/dev" "$RUNNER_TEMP/previous-preview"
  fi
  mv site "$published/dev"
  output="$published"
  echo "https://arch.gh.wzhecnu.cn/ChatTutorial/dev/" >> "$GITHUB_STEP_SUMMARY"
else
  for item in dev versions.json; do
    if [[ -e "$published/$item" ]]; then
      mv "$published/$item" site/
    fi
  done
  output=site
fi
ghp-import --no-jekyll --push --message "Build $1 docs for $GITHUB_SHA" "$output"
