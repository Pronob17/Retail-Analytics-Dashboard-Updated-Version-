**Here is the complete, cleaned-up, and best version** of your Ansible deployment setup for RAD, optimized for security and practicality.

### 1. `ansible.cfg`
```ini
[defaults]
inventory = inventory/hosts.ini
roles_path = roles
host_key_checking = False
retry_files_enabled = False
timeout = 30
deprecation_warnings = False
```

### 2. `group_vars/all.yml`
```yaml
---
app_dir: "/home/pronob/backend"
domain_name: "yourdomain.com"          # ← Change this

# Database
db_user: "rad_user"
db_password: "CHANGE_TO_VERY_STRONG_PASSWORD_HERE"
db_name: "rad_prod"

# Flask
flask_secret_key: "CHANGE_TO_A_LONG_RANDOM_STRING_64_PLUS_CHARS"

# User
app_user: "pronob"
```

### 3. `inventory/hosts.ini`
```ini
[webservers]
prod ansible_host=YOUR_SERVER_IP_HERE ansible_user=pronob ansible_port=2222 ansible_ssh_private_key_file=~/.ssh/id_ed25519

[dev]
localhost ansible_connection=local
```

### 4. `playbooks/deploy.yml`
```yaml
---
- name: Deploy RAD Full Stack - Secure Production
  hosts: webservers
  become: true
  vars_files:
    - ../group_vars/all.yml

  roles:
    - common
    - docker
    - nginx
    - app
```

### 5. Full Safe Deployment Checklist (Run on VPS)

**Phase 1: Initial VPS Hardening (Manual - Do Once)**

```bash
# 1. Update system
sudo apt update && sudo apt upgrade -y

# 2. Create user (if not done)
sudo adduser pronob
sudo usermod -aG sudo pronob

# 3. Copy SSH key from local machine
# (Run on your CachyOS): ssh-copy-id -p 22 pronob@YOUR_SERVER_IP

# 4. Allow new SSH port
sudo ufw allow 2222/tcp
sudo ufw reload

# 5. Edit SSH config
sudo nano /etc/ssh/sshd_config
```

Set these lines:
```text
Port 2222
PermitRootLogin no
PasswordAuthentication no
PubkeyAuthentication yes
MaxAuthTries 3
```

Then:
```bash
sudo systemctl restart ssh
```

**Test from local machine in NEW terminal:**
```bash
ssh -p 2222 pronob@YOUR_SERVER_IP
```

**Only after successful test, close old port:**
```bash
sudo ufw delete allow 22/tcp
sudo ufw reload
```

---

**Phase 2: Run Ansible (Automated)**

From your local machine:
```bash
cd path/to/ansible
ansible-playbook playbooks/deploy.yml --ask-become-pass
```

---
