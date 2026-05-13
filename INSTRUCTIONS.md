# 🦏 RAD APP MASTER INSTRUCTIONS (CACHYOS / RHINO BUILD)
# Version: 2026.05 (REST-API & Microservices Stack)
# Target OS: CachyOS / Arch Linux

---

## 🏗️ 1. SYSTEM-LEVEL ENGINE CONTROL (CACHYOS HOST)
Manage the underlying database and cache services directly on your workstation hardware.

### Service Management
```bash```
# START/ENABLE: Autostart engines at boot
sudo systemctl enable --now postgresql redis

# MANUAL START: Run services only for the current session
sudo systemctl start postgresql redis

# STOP/DISABLE: Save RAM/CPU for gaming or video production
sudo systemctl disable postgresql redis
sudo systemctl stop postgresql redis

---

# THE ALL-IN-ONE DEPLOY: 
# Removes the build
docker compose down
# Rebuilds the code and starts Nginx, App, and Redis in background
docker-compose up -d --build

# MONITORING & HEALTH:
docker ps                         # Verify all containers are "Up"
docker logs -f rad-container      # Real-time Flask logic & Gunicorn logs
docker logs -f rad-nginx          # Real-time traffic proxy logs

# CLEANUP:
docker-compose down               # Stop and remove containers
docker system prune -a            # EMERGENCY: Deep clean unused images/cache

# 1. Build the Image
docker build -t rad-app .

# 2. Run Development/Testing
docker run -p 5000:5000 --env-file .env rad-app

# 3. Run Production Recommended (Detached + Hardened)
docker run -d \
  -p 5000:5000 \
  --env-file .env \
  --name rad-container \
  --restart unless-stopped \
  --memory="1g" \
  --cpus="1.0" \
  rad-app

---

# 1. Install PostgreSQL
sudo pacman -S postgresql

# 2. Initialize the Data Folder
sudo -u postgres initdb -D /var/lib/postgres/data

# 3. Enable the Engine
sudo systemctl enable --now postgresql

# Open PostgreSQL Shell
sudo -u postgres psql

# Execute SQL:
CREATE USER pronob WITH PASSWORD 'my_password' SUPERUSER;
CREATE DATABASE pronob OWNER pronob;
# Type \q to exit

---

# Run migrations inside the active container
1. docker exec -it rad-container flask --app rad db init
2. docker exec -it rad-container flask --app rad db migrate -m "Initialize schema"
3. docker exec -it rad-container flask --app rad db upgrade

# Local execution (if running outside Docker)
1. flask --app rad db init
2. flask --app rad db migrate -m "Say users table"
3. flask --app rad db upgrade

---

# 1. Installation (Select '1' for cachyos-extra-v3 if prompted)
sudo pacman -S redis

# 2. Persistence Configuration (No-Reset Shield)
sudo nano /etc/valkey/valkey.conf
# [CTRL+W] find "appendonly no" -> change to "appendonly yes"
# [CTRL+O], [ENTER], [CTRL+X] to save and exit

# 3. Restart to Apply Changes
sudo systemctl restart redis

---

redis-cli ping           # Verification: Should return PONG
valkey-cli               # Open the command interface
keys *                   # Show active rate-limit buckets
ttl <key_name>           # Show seconds remaining on a block
flushall                 # EMERGENCY: Clear all active limits/blocks

---

proxy_read_timeout 300s;
proxy_connect_timeout 300s;
client_max_body_size 50M; # For large retail JSON payloads

---

## 🛡️ 7. THE RHINO DECOUPLING CHECKLIST
Critical rules to maintain project sovereignty and security.

### Python Environment
```bash```
# Install Drivers for Flask-Valkey link
pip install redis flask-limiter[redis]