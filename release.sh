#!/bin/sh
set -eu

cd "$(dirname "$0")"
version=${1:-}
case "$version" in
    */*) echo "The version number cannot contain a slash." >&2; exit 1 ;;
esac

# Git in an empty submodule directory would operate on the parent repository.
for module in PipePipeClient PipePipeExtractor; do
    if [ ! -e "$module/.git" ]; then
        echo "Initialize $module and check out its release branch first." >&2
        exit 1
    fi
done

# Finish all local work before publishing any repository.
git -C PipePipeClient pull --ff-only
git -C PipePipeExtractor pull --ff-only
set -- PipePipeClient PipePipeExtractor
if [ -n "$version" ]; then
    changelog="fastlane/metadata/android/en-US/changelogs/$version.txt"
    vim "$changelog"
    set -- "$@" "$changelog"
else
    echo "No version number provided. Skipping changelog edit."
fi

GIT_LITERAL_PATHSPECS=1 git add -- "$@"
GIT_LITERAL_PATHSPECS=1 git commit --only -- "$@"
git -C PipePipeClient push git@codeberg.org:NullPointerException/PipePipeClient.git
git -C PipePipeExtractor push git@codeberg.org:NullPointerException/PipePipeExtractor.git
git push origin HEAD
git push git@codeberg.org:NullPointerException/PipePipe.git
