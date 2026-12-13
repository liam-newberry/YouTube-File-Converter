#!/bin/bash
set -eu
cd "$(dirname "$0")"
if [[ -e .venv ]]; then
    backup=$(mktemp -d .venv-backup.XXXXXXXX)
    mv .venv "$backup/venv"
    echo "Previous environment saved in $backup/venv"
fi
exec bash ./do_venv.sh
