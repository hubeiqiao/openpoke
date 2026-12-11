#!/usr/bin/env bash
set -euo pipefail

if [ "$#" -lt 2 ]; then
    echo "Usage: scripts/frozen_run.sh COMMIT [live evaluator arguments]" >&2
    exit 2
fi

source_root=$(git -C "$(dirname "$0")" rev-parse --show-toplevel)
if [ -n "$(git -C "$source_root" status --porcelain --untracked-files=normal)" ]; then
    echo "Source checkout is dirty. Commit or move the changes before starting a frozen run." >&2
    exit 2
fi
commit=$(git -C "$source_root" rev-parse --verify --end-of-options "$1^{commit}")
shift
for arg in "$@"; do
    case "$arg" in
        --journal|--journal=*) echo "The frozen runner manages its own journal." >&2; exit 2 ;;
    esac
done
if git -C "$source_root" ls-tree -r --name-only "$commit" |
    awk -F/ '$NF ~ /^\.env(\.|$)/ && $NF !~ /^\.env\.(example|sample|template)$/ { found=1 } END { exit !found }'; then
    echo "The selected commit tracks an environment file. Refusing to create the worktree." >&2
    exit 2
fi

run_dir=$(mktemp -d "/tmp/overload-v5-run-${commit:0:12}-XXXXXX")
checkout="$run_dir/checkout"
artifacts="$run_dir/artifacts"
run_name=$(basename "$run_dir")
results="$source_root/evals/runs-local"

finish() {
    status=$?
    trap - EXIT
    for artifact in "$artifacts"/*.json "$artifacts"/*.md "$artifacts"/*.jsonl; do
        [ -f "$artifact" ] || continue
        destination="$results/$(basename "$artifact")"
        if ! mkdir -p "$results" ||
            ! cp -n "$artifact" "$destination" ||
            ! cmp -s "$artifact" "$destination"; then
            echo "Could not copy run artifacts. They are retained in $artifacts." >&2
            exit 1
        fi
        echo "Copied evals/runs-local/$(basename "$artifact")"
    done
    if [ -f "$checkout/.git" ]; then
        git -C "$source_root" worktree remove "$checkout" || exit 1
    fi
    rm -r "$run_dir"
    exit "$status"
}
trap finish EXIT
trap 'exit 130' INT
trap 'exit 143' TERM

mkdir "$artifacts"
git -C "$source_root" worktree add --detach "$checkout" "$commit"
cd "$checkout"
PYTHONDONTWRITEBYTECODE=1 "${PYTHON:-python}" -m evals.run live "$@" --journal "$artifacts/$run_name.jsonl"
