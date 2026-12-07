# Docker and Docker Compose VPS Deployment Guide

This guide deploys the PostgreSQL-based University Student Grading System on a fresh Ubuntu VPS. It uses Docker Compose, PostgreSQL, Alembic migrations, and the FastAPI container.

## 1. Recommended VPS requirements

- Ubuntu 22.04 or 24.04 LTS
- At least 1 vCPU, 2 GB RAM, and 20 GB SSD for a small academic project
- A static public IPv4 address
- A DNS name such as `grading.example.com` pointing to the VPS
- An SSH user with sudo access

The current application does not include authentication or role-based access control. Do not expose student records publicly until authentication, HTTPS, backups, and access policies are configured.

## 2. Connect and secure the VPS

From your computer:

```bash
ssh your_user@YOUR_SERVER_IP
```

Update packages, create a deployment directory, and enable the firewall:

```bash
sudo apt update && sudo apt upgrade -y
sudo apt install -y ca-certificates curl git ufw
sudo ufw default deny incoming
sudo ufw default allow outgoing
sudo ufw allow OpenSSH
# Open HTTP/HTTPS only if using a reverse proxy on this server.
sudo ufw allow 80/tcp
sudo ufw allow 443/tcp
sudo ufw enable
mkdir -p ~/student-grading-system
cd ~/student-grading-system
```

Keep SSH open before enabling UFW so you do not lock yourself out. Use SSH keys rather than password-only login where possible.

## 3. Install Docker Engine and Compose

The following uses Docker’s official Ubuntu repository:

```bash
sudo install -m 0755 -d /etc/apt/keyrings
curl -fsSL https://download.docker.com/linux/ubuntu/gpg | sudo gpg --dearmor -o /etc/apt/keyrings/docker.gpg
sudo chmod a+r /etc/apt/keyrings/docker.gpg
echo "deb [arch=$(dpkg --print-architecture) signed-by=/etc/apt/keyrings/docker.gpg] https://download.docker.com/linux/ubuntu $(. /etc/os-release && echo $VERSION_CODENAME) stable" | sudo tee /etc/apt/sources.list.d/docker.list > /dev/null
sudo apt update
sudo apt install -y docker-ce docker-ce-cli containerd.io docker-buildx-plugin docker-compose-plugin
sudo usermod -aG docker "$USER"
newgrp docker
docker --version
docker compose version
```

## 4. Upload the project

Option A, clone from Git:

```bash
git clone YOUR_REPOSITORY_URL ~/student-grading-system
cd ~/student-grading-system
```

Option B, copy the ZIP from your computer:

```bash
scp student_grading_system.zip your_user@YOUR_SERVER_IP:~/
ssh your_user@YOUR_SERVER_IP
mkdir -p ~/student-grading-system
unzip -q ~/student_grading_system.zip -d ~/student-grading-system
cd ~/student-grading-system
```

## 5. Configure production environment variables

Create `.env` on the VPS. Do not commit it to Git or expose it in screenshots:

```bash
cat > .env <<'EOF'
APP_NAME=University Student Grading System
ENVIRONMENT=production
DEBUG=false
DATABASE_URL=postgresql+psycopg://grading_user:CHANGE_THIS_DATABASE_PASSWORD@db:5432/student_grading
CORS_ORIGINS=https://grading.example.com
EOF
chmod 600 .env
```

For Docker Compose, the database credentials in `docker-compose.yml` and `DATABASE_URL` must match. Change the example password in both places before starting production. A stronger production setup should move database credentials into a secret manager or an uncommitted Compose override.

## 6. Build, migrate, and start

```bash
docker compose build
docker compose up -d db
docker compose ps
# Wait until db reports healthy, then run the migration.
docker compose run --rm api alembic upgrade head
docker compose up -d api
docker compose ps
docker compose logs -f api
```

The API is then available on port 8000. Test locally on the VPS:

```bash
curl http://127.0.0.1:8000/health
```

Expected response:

```json
{"status":"ok"}
```

You can run the complete endpoint smoke test from the project directory:

```bash
BASE_URL=http://127.0.0.1:8000 ./scripts/test_api.sh
```

## 7. Expose the API safely with Caddy

Do not publish port 8000 directly to the internet for production. Put HTTPS in front of it. Install Caddy:

```bash
sudo apt install -y debian-keyring debian-archive-keyring apt-transport-https curl
curl -1sLf 'https://dl.cloudsmith.io/public/caddy/stable/gpg.key' | sudo gpg --dearmor -o /usr/share/keyrings/caddy-stable-archive-keyring.gpg
curl -1sLf 'https://dl.cloudsmith.io/public/caddy/stable/debian.deb.txt' | sudo tee /etc/apt/sources.list.d/caddy-stable.list
sudo apt update && sudo apt install -y caddy
```

Create `/etc/caddy/Caddyfile`:

```caddy
grade.example.com {
    reverse_proxy 127.0.0.1:8000
}
```

Then reload Caddy:

```bash
sudo systemctl reload caddy
sudo systemctl status caddy
```

Point the DNS A record for `grading.example.com` to the VPS first. Caddy will request and renew the TLS certificate automatically. Change `CORS_ORIGINS` to the HTTPS frontend origin and restart the API:

```bash
docker compose up -d api
```

## 8. Database backups

Create a compressed PostgreSQL backup on the VPS:

```bash
mkdir -p ~/backups
docker compose exec -T db pg_dump -U grading_user -d student_grading | gzip > ~/backups/student_grading_$(date +%F_%H%M).sql.gz
```

Restore a backup carefully:

```bash
gunzip -c ~/backups/student_grading_YYYY-MM-DD_HHMM.sql.gz | docker compose exec -T db psql -U grading_user -d student_grading
```

Copy backups to storage outside the VPS. Test restoration periodically. Do not rely only on the Docker volume.

## 9. Updates and migrations

```bash
cd ~/student-grading-system
git pull
docker compose build api
docker compose run --rm api alembic upgrade head
docker compose up -d api
docker compose logs --tail=100 api
```

Take a database backup before applying migrations.

## 10. Monitoring and troubleshooting

```bash
docker compose ps
docker compose logs --tail=200 api
docker compose logs --tail=200 db
docker stats
curl -i http://127.0.0.1:8000/health
```

If the API cannot connect to PostgreSQL, confirm that the `DATABASE_URL` host is `db` inside Compose, the database container is healthy, and the credentials match. If migrations fail, inspect `docker compose logs db`, back up the database, and run `docker compose run --rm api alembic current`.

## 11. Optional system startup behavior

Docker’s restart behavior can be added to the Compose services for automatic recovery after reboot. Before relying on it, verify that your VPS provider starts Docker at boot and that backups are working. A systemd unit can also run `docker compose up -d` from this project directory, but it should be tested during a maintenance window.
