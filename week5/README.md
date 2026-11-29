# JobBot

The public target is http://195.148.21.103/viikko5/. The project lives under
`week5/` in the existing course repository. Merge the archive's
`.github/workflows/week5.yml` into the repository root. Do not replace any
existing workflow. The [course guide](https://www.villemajava.com/linuxcicd/ollama)
explains the Flask, Nginx and Ollama architecture.

## Local checks

From `week5/` in an active Python virtual environment:

```sh
python -m pip install -r requirements-dev.txt
ruff check .
pytest -q
node --check static/app.js
for script in scripts/*.sh; do bash -n "$script"; done
```

## One-time cPouta setup through PuTTY

1. Connect to `195.148.21.103` with your existing cPouta account and personal
   PuTTY key. Before installing, run `free -h`, `df -h /`, `sudo ss -ltnp`
   and `systemctl list-units --type=service --state=running`. Record the output
   and confirm that Ollama's port is free or already owned by local Ollama.
   Check that MariaDB is writable. Keep a baseline of earlier pages.
2. Transfer `week5/scripts/server-setup.sh` using PSCP or SFTP. Run
   `sudo bash server-setup.sh`. It provisions the DB account, environment
   file and Ollama model. Inspect the output and record any resource changes.
3. Use `sudo nginx -T` to identify the existing server block. Add only
   `include /etc/nginx/snippets/jobbot.conf;` inside it, then run
   `sudo nginx -t && sudo systemctl reload nginx`. Recheck earlier pages.
4. Generate a separate OpenSSH Ed25519 deployment key outside the repo.
   Add its public half to the intended deployment account's authorized_keys,
   with the `restrict` option. The workflow requires an account that can run
   the deployment script with non-interactive sudo. Treat the deployment
   credential and main branch write access as administrative access because
   deployments install a systemd unit and Nginx configuration. Protect main
   from untrusted changes. Keep the PuTTY login key separate.
5. Configure the `jobbot-production` environment for main with no manual
   approvals. Set Actions secrets `CPOUTA_HOST`, `CPOUTA_USER`,
   `CPOUTA_SSH_KEY` and `CPOUTA_KNOWN_HOSTS`. Pin the host key from your
   verified connection or obtain the public key from the cPouta console.
   Keep all private keys and environment files out of the repository.
6. Record how your runner reaches SSH. Hosted runner IPs change. If you allow
   SSH from the internet, check that sshd accepts key authentication only.
   Opening SSH increases the network exposure of sshd. A runner on a trusted
   network with a fixed egress address lets you keep an IP allowlist.
7. After provisioning, push main and verify the Actions run. Deployment checks
   the Unix socket and the public endpoint. MariaDB schema changes use the
   admin connection and the application account only reads and inserts.

## Evidence to publish after verification

Update `templates/documentation.html` with actual results, SHA values and
Actions run URLs. Review all output for secrets, including authentication
hashes in SHOW GRANTS, before publishing.

- Send a message through the public page. Reload and check that it survives.
  Open a private window and check that the conversation is empty.
- Confirm Ollama port 11434 is inaccessible from outside. Show that Gunicorn
  has a Unix socket and no TCP listener.
- Record two green main deploy runs for different SHAs and the public health
  result. For the CI gate, make an intentional failing assertion in a
  separate main commit, wait for the test job to fail and deploy to skip,
  and verify that health still returns the prior SHA. Revert that commit,
  wait for the green deployment, and document the failed run URL.
- In an agreed maintenance window reboot through PuTTY, then recheck Ollama,
  the chat, and the earlier pages. Record whether Week 4 replication includes
  the jobbot database. Describe one issue you solved while testing.

```sh
systemctl status jobbot --no-pager
systemctl show jobbot -p User -p Group
sudo ls -ld /opt/jobbot/current /etc/jobbot/chat.env /run/jobbot/gunicorn.sock
sudo ls -l /opt/jobbot/current/
sudo mariadb -e "SHOW GRANTS FOR 'jobbot'@'localhost';"
ollama list
ollama ps
free -h
df -h /
sudo ss -ltnp
curl -fsS http://195.148.21.103/viikko5/health
```
