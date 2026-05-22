**Here is the complete, noob-proof step-by-step guide** to deploy your RAD app using Ansible.

### COMPLETE DEPLOYMENT GUIDE: RAD App using Ansible (2026)

#### PHASE 0: Prerequisites (Do this first)

1. **Buy a VPS**  
   Recommended: Hostinger VPS (2 vCPU + 4GB RAM) or DigitalOcean Droplet.

2. **Create a non-root user** on VPS (important for security)

```bash
# Login as root first
sudo adduser pronob
sudo usermod -aG sudo pronob
```

3. **Setup SSH Key Authentication** (from your local machine)

```bash
# On your CachyOS machine
ssh-keygen -t ed25519 -C "rad-deploy"
ssh-copy-id pronob@your-vps-ip
```

---

#### PHASE 1: Prepare Ansible on Your Local Machine

```bash
# Install Ansible
sudo pacman -S ansible

# Test connection
ansible all -m ping
```

---

#### PHASE 2: Final Ansible Structure

Make sure your `ansible/` folder looks like this (as we discussed earlier).

---

#### PHASE 3: Configure Files

**1. `inventory/hosts.ini`**
```ini
[rad_servers]
your-vps-ip ansible_user=pronob
```

**2. `group_vars/all.yml`**
```yaml
app_name: rad
app_path: "/opt/rad-mvp"
domain_name: "yourdomain.com"

app_user: "pronob"

nginx_http_port: 80
app_internal_port: 5000
```

---

#### PHASE 4: Run the Deployment

```bash
cd ansible

# First full deployment
ansible-playbook playbooks/deploy.yml
```

---

#### PHASE 5: After Deployment Commands (on VPS)

```bash
# Check status
docker ps

# Check logs
docker logs rad-container

# Check Nginx
sudo systemctl status nginx
```

Your app should now be accessible at `http://your-vps-ip`

---

**Would you like me to now provide the complete content for all the role files (`common`, `docker`, `nginx`, `app`) and the template?**

This is the full workflow. Just say **"Give all role files"** and I will give you the complete set.