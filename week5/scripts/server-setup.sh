#!/usr/bin/env bash
set -euo pipefail
test "$(id -u)" = 0

free -h
df -h /
ss -ltnp
systemctl list-units --type=service --state=running --no-pager
printf '%s\n' 'Use the selected existing Nginx server block for the include.'

apt-get update
apt-get install -y --no-upgrade nginx mariadb-server python3-venv curl openssl rsync
systemctl enable --now mariadb
test "$(mariadb -Nse 'SELECT @@global.read_only')" = 0
if ! id jobbot >/dev/null 2>&1; then
    useradd --system --user-group --no-create-home --shell /usr/sbin/nologin jobbot
fi

if ! command -v ollama >/dev/null; then
    if [ -n "$(ss -Hlt 'sport = :11434')" ]; then
        echo 'Port 11434 is occupied. Inspect the existing listener.' >&2
        exit 1
    fi
    installer=$(mktemp)
    trap 'rm -f "$installer"' EXIT
    curl -fsSL https://ollama.com/install.sh -o "$installer"
    sh "$installer"
fi
systemctl enable --now ollama
curl -fsS --retry 10 --retry-connrefused http://127.0.0.1:11434/api/tags >/dev/null
ss -Hlt 'sport = :11434' | awk '$4 != "127.0.0.1:11434" {bad=1} END {exit (NR != 1 || bad)}'
ollama pull llama3.2:1b

install -d -m 0750 -o root -g jobbot /etc/jobbot
install -d -m 0755 /opt/jobbot/releases
if [ ! -f /etc/jobbot/chat.env ]; then
    umask 077
    secret=$(openssl rand -hex 32)
    mariadb <<SQL
CREATE DATABASE IF NOT EXISTS jobbot CHARACTER SET utf8mb4;
CREATE USER IF NOT EXISTS 'jobbot'@'localhost' IDENTIFIED BY '$secret';
ALTER USER 'jobbot'@'localhost' IDENTIFIED BY '$secret';
GRANT SELECT, INSERT ON jobbot.* TO 'jobbot'@'localhost';
SQL
    settings=$(mktemp /etc/jobbot/chat.XXXXXX)
    printf 'DB_NAME=jobbot\nDB_USER=jobbot\nDB_PASSWORD=%s\nOLLAMA_MODEL=llama3.2:1b\n' "$secret" > "$settings"
    chown root:jobbot "$settings"
    chmod 0640 "$settings"
    mv "$settings" /etc/jobbot/chat.env
fi
if [ ! -e /etc/nginx/snippets/jobbot.conf ]; then
    install -m 0644 /dev/null /etc/nginx/snippets/jobbot.conf
fi
echo 'Add include /etc/nginx/snippets/jobbot.conf; inside the existing server block.'
echo 'Run nginx -t and reload Nginx before deploying.'
