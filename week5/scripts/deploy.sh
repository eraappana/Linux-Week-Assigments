#!/usr/bin/env bash
set -euo pipefail
test "$(id -u)" = 0
source_dir=$(realpath "$1")
sha=$2
[[ $sha =~ ^[0-9a-f]{40}$ ]]
root=/opt/jobbot
snippet=/etc/nginx/snippets/jobbot.conf
unit=/etc/systemd/system/jobbot.service

exec 9>"$root/deploy.lock"
flock -x 9
nginx -T 2>&1 | grep -E 'include[[:space:]]+(/etc/nginx/)?snippets/jobbot\.conf[[:space:]]*;' >/dev/null
release=$(mktemp -d "$root/releases/$sha.XXXXXX")
chmod 0755 "$release"
rsync -r --exclude .venv --exclude REVISION "$source_dir/" "$release/"
python3 -m venv "$release/.venv"
"$release/.venv/bin/pip" install -r "$release/requirements.txt"
printf '%s\n' "$sha" > "$release/REVISION"
mariadb jobbot < "$release/deploy/schema.sql"

backup=$(mktemp -d)
cp "$snippet" "$backup/snippet"
if [ -f "$unit" ]; then cp "$unit" "$backup/unit"; fi
previous=$(readlink "$root/current" || true)

rollback() {
    result=$?
    if [ "$result" -ne 0 ]; then
        set +e
        journalctl -u jobbot -n 30 --no-pager >&2
        install -m 0644 "$backup/snippet" "$snippet"
        if [ -f "$backup/unit" ]; then
            install -m 0644 "$backup/unit" "$unit"
        else
            systemctl disable --now jobbot.service
            rm -f "$unit"
        fi
        if [ -n "$previous" ]; then
            ln -sfn "$previous" "$root/current"
        else
            rm -f "$root/current"
        fi
        systemctl daemon-reload
        nginx -t && systemctl reload nginx
        if [ -n "$previous" ]; then systemctl restart jobbot.service; fi
    fi
    rm -f "$backup/snippet" "$backup/unit"
    rmdir "$backup"
    exit "$result"
}
trap rollback EXIT

install -m 0644 "$release/deploy/jobbot.conf" "$snippet"
nginx -t
install -m 0644 "$release/deploy/jobbot.service" "$unit"
ln -sfn "$release" "$root/current"
systemctl daemon-reload
systemctl enable jobbot.service
systemctl restart jobbot.service
systemctl reload nginx
for attempt in {1..15}; do
    actual=$(curl -fsS --max-time 2 --unix-socket /run/jobbot/gunicorn.sock http://localhost/health 2>/dev/null || true)
    if [ "$actual" = "$sha" ]; then
        echo "Verified service commit $sha"
        exit 0
    fi
    sleep 1
done
exit 1
