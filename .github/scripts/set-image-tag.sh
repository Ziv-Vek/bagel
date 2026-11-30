#!/usr/bin/env bash
# Usage: set-image-tag.sh <environment> <image tag>, run inside a bagel-argo-configs checkout.
# Sets global.image.tag in bagel/values-<environment>.yaml, commits and pushes. A run that finds
# the tag already set changes nothing, so re-running a workflow is harmless.
set -euo pipefail

env_name="$1"
tag="$2"
file="bagel/values-${env_name}.yaml"

TAG="$tag" yq -i '.global.image.tag = strenv(TAG)' "$file"
if git diff --quiet -- "$file"; then
  echo "${env_name} already runs ${tag}."
  exit 0
fi

git config user.name "github-actions[bot]"
git config user.email "41898282+github-actions[bot]@users.noreply.github.com"
git commit -q -m "Deploy bagel ${tag} to ${env_name}" -m "From ${GITHUB_SERVER_URL}/${GITHUB_REPOSITORY}/commit/${GITHUB_SHA}" -- "$file"

for attempt in 1 2 3; do
  if git push -q origin HEAD:main; then
    echo "Pushed ${tag} to ${file}." >> "${GITHUB_STEP_SUMMARY:-/dev/null}"
    exit 0
  fi
  echo "Push failed (attempt ${attempt}); rebasing on the latest main."
  git pull -q --rebase origin main
done
exit 1
