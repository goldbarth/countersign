#!/usr/bin/env bash
# Lets Codex review everything since a commit, including changes that are not committed yet.
#
# Usage: review.sh <phase> <base>
#   base is the last commit before the phase, or "root" for the whole history.
# Optional environment, paths are separated by spaces:
#   REVIEW_PRIVATE      never handed to the reviewer
#   REVIEW_NOT_IN_DIFF  left out of the diff, but readable for the reviewer
#   REVIEW_MODEL, REVIEW_EFFORT
#
# Codex works in a temporary copy, so private and ignored files are not in its folder. This is
# not a lock: the documentation does not say whether read-only blocks reading other folders.
set -euo pipefail

fail() {
    echo "$1" >&2
    exit 2
}

phase=${1:-}
base=${2:-}
model=${REVIEW_MODEL:-gpt-6.2-sol}
effort=${REVIEW_EFFORT:-high}
read -ra private <<<"${REVIEW_PRIVATE:-}"
read -ra not_in_diff <<<"${REVIEW_NOT_IN_DIFF:-}"

[[ $phase =~ ^[a-z0-9][a-z0-9-]*$ && -n $base ]] ||
    fail "Usage: make review PHASE=phase-1 BASE=<last commit before the phase, or root>"
cd "$(git rev-parse --show-toplevel)"
report=review/reports/$phase.md
# An earlier report may hold findings that are still open or were rejected with a reason.
[[ ! -e $report ]] || fail "$report already exists. Use another name, for example $phase-2."
if [[ $base == root ]]; then
    base_tree=$(git hash-object -t tree /dev/null) # the empty tree
    base_name=root
else
    base_tree=$(git rev-parse --verify --quiet --end-of-options "$base^{commit}") ||
        fail "Unknown commit: $base"
    base_name=$base_tree
fi

work=$(mktemp -d)
trap 'rm -rf "$work"' EXIT
mkdir "$work/files" "$work/objects"

# Earlier reports would influence the reviewer.
hidden=(review/reports "${private[@]}")
outside_diff=()
for path in "${hidden[@]}" "${not_in_diff[@]}"; do
    outside_diff+=(":(exclude)$path")
done

# A temporary index and object store take in new files without changing the repository.
objects=$(git rev-parse --path-format=absolute --git-path objects)
(
    export GIT_INDEX_FILE=$work/index
    export GIT_OBJECT_DIRECTORY=$work/objects
    export GIT_ALTERNATE_OBJECT_DIRECTORIES=$objects
    git read-tree HEAD
    git add --all
    git rm -r -f -q --cached --ignore-unmatch -- "${hidden[@]}"
    git checkout-index --all --prefix="$work/files/"
    git diff --cached --no-color --no-ext-diff --no-textconv "$base_tree" -- . \
        "${outside_diff[@]}" >"$work/diff"
)
[[ -s $work/diff ]] || fail "Nothing to review since $base."

{
    cat "$work/files/review/reviewer-prompt.md"
    printf '\n## Dieser Lauf\n\n'
    printf -- '- Phase: %s\n' "$phase"
    printf -- '- Ausgangsstand: %s\n' "$base_name"
    printf -- '- Nicht im Diff, aber im Ordner lesbar: %s\n' "${not_in_diff[*]:-nichts}"
    printf '\n## Diff\n\n'
    cat "$work/diff"
} >"$work/input"

echo "Sending $(wc -c <"$work/input") bytes to $model ($effort) ..." >&2
# The flags were checked against codex-cli 0.172.0. `codex exec` has no --ask-for-approval.
codex exec \
    --sandbox read-only \
    --ephemeral \
    --ignore-user-config \
    --ignore-rules \
    --skip-git-repo-check \
    --color never \
    --model "$model" \
    -c "model_reasoning_effort=\"$effort\"" \
    -c 'approval_policy="never"' \
    -c 'web_search="disabled"' \
    --cd "$work/files" \
    --output-last-message "$work/answer" \
    - <"$work/input" >/dev/null

if ! grep -q '[^[:space:]]' "$work/answer"; then
    echo "Codex returned no report." >&2
    exit 1
fi
{
    printf '# Review: %s\n\n' "$phase"
    printf -- '- Angefordertes Modell: %s, Denkstufe %s, %s\n' \
        "$model" "$effort" "$(codex --version 2>/dev/null)"
    printf -- '- Erstellt: %s\n' "$(date --iso-8601=seconds)"
    printf -- '- Ausgangsstand: %s\n' "$base_name"
    printf -- '- Geprüfter Stand: %s und alle nicht committeten Änderungen\n' \
        "$(git rev-parse HEAD)"
    printf -- '- Nicht im Diff: %s\n\n' "${not_in_diff[*]:-nichts}"
    cat "$work/answer"
    printf '\n'
} >"$work/report"
mkdir -p "$(dirname "$report")"
mv "$work/report" "$report"
echo "Report: $report" >&2
