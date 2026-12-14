#!/bin/bash
# Launch from any directory. No OAuth data is stored in the checkout.
set -eu
umask 077
repo=thomasphall/thomasphall.github.io
source_url=https://raw.githubusercontent.com/$repo/c8feb4a60403c147657ad88aa432b44df9e4604e/tools/shorts
if ! python3 -c 'import sys; sys.exit(sys.version_info < (3, 9))' 2>/dev/null; then
  echo "Install Python 3 from https://www.python.org/downloads/macos/ and reopen Terminal."
  exit 1
fi
client=${1:-}
if [ -z "$client" ]; then
  shopt -s nullglob
  files=("$HOME"/Downloads/client_secret*.json)
  if [ "${#files[@]}" -eq 1 ]; then
    client=${files[0]}
  else
    echo "Download a Desktop app OAuth client JSON from https://console.cloud.google.com/auth/clients"
    echo "Drag that JSON file into this Terminal window, then press Return."
    read -r client
    client=$(printf '%s' "$client" | python3 -c 'import shlex,sys; paths=shlex.split(sys.stdin.read()); print(paths[0] if len(paths)==1 else "")')
  fi
fi
python3 -I - "$client" <<'PY'
import json, sys
try:
    with open(sys.argv[1]) as f:
        data = json.load(f)['installed']
    assert data['auth_uri'] == 'https://accounts.google.com/o/oauth2/auth'
    assert data['token_uri'] == 'https://oauth2.googleapis.com/token'
    assert data['client_id'].endswith('.apps.googleusercontent.com') and data['client_secret']
except (OSError, ValueError, KeyError, TypeError, AssertionError):
    sys.exit("Expected a Google Desktop app client JSON. Download it from https://console.cloud.google.com/auth/clients")
PY
if ! command -v gh >/dev/null; then
  echo "Install GitHub CLI from https://cli.github.com/ or run brew install gh if you have Homebrew. Then rerun this script."
  exit 1
fi
gh auth status --hostname github.com >/dev/null 2>&1 || gh auth login --hostname github.com --web --git-protocol https --skip-ssh-key
if [ "$(gh api "repos/$repo" --jq '.permissions.admin')" != true ]; then
  echo "Sign in with the repository admin account using gh auth login and retry."
  exit 1
fi
work=$(mktemp -d)
trap 'rm -rf "$work"' EXIT
for file in connect_youtube.py youtube_publish.py; do
  curl --fail --silent --show-error --location "$source_url/$file" -o "$work/$file"
done
python3 -m venv "$work/venv"
"$work/venv/bin/python3" -m pip install --quiet google-auth-oauthlib
echo "Select @thomasphall in Google to enable public uploads for the two samples and future posts."
"$work/venv/bin/python3" "$work/connect_youtube.py" "$client"
echo "Uploads requested. Check https://github.com/$repo/actions/workflows/blog-shorts.yml"
