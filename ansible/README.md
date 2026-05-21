**Here's a clean, useful `README.md`** for your Ansible folder:

### `ansible/README.md`

```markdown
# Ansible Deployment for RAD App

This folder contains Ansible playbooks to deploy and manage the RAD (Retail Analytics Dashboard) application on a VPS.

## Project Structure

```bash
ansible/
├── ansible.cfg                 # Ansible configuration
├── inventory/
│   └── hosts.ini               # Server inventory
├── group_vars/
│   └── all.yml                 # Common variables
├── playbooks/
│   └── deploy.yml              # Main deployment playbook
├── roles/
│   ├── common/                 # Basic server setup
│   ├── docker/                 # Docker & Docker Compose
│   ├── nginx/                  # Nginx reverse proxy
│   └── app/                    # RAD application deployment
├── templates/
│   └── nginx.conf.j2           # Nginx configuration template
└── README.md
```

## How to Use

### 1. Setup Inventory

Edit `inventory/hosts.ini` and add your VPS IP/domain:

```ini
[rad_servers]
your-vps-ip-or-domain.com ansible_user=pronob
```

### 2. Configure Variables

Update `group_vars/all.yml` with your settings (domain name, paths, etc.).

### 3. Run Deployment

```bash
# Run full deployment
ansible-playbook playbooks/deploy.yml

# Run with tags (example)
ansible-playbook playbooks/deploy.yml --tags nginx
ansible-playbook playbooks/deploy.yml --tags app
```

### Available Tags

- `common`   → System updates and base packages
- `docker`   → Install Docker + Docker Compose
- `nginx`    → Install and configure Nginx
- `app`      → Deploy RAD application

### Prerequisites

- SSH access to the VPS with sudo rights
- SSH key authentication (recommended)
- Git installed on VPS (for pulling latest code)

### Common Commands

```bash
# Full deployment
ansible-playbook playbooks/deploy.yml

# Only update application
ansible-playbook playbooks/deploy.yml --tags app

# Dry run (test without making changes)
ansible-playbook playbooks/deploy.yml --check
```

---
