# Deployment Guide

## Deployment Strategies

### Local Development

```bash
# Install dependencies
uv sync

# Run application
python -m ai_assistant_silver.cli start --debug
```

### Docker Container

```dockerfile
FROM python:3.11-slim

WORKDIR /app

COPY pyproject.toml .
RUN pip install -e .

COPY . .

EXPOSE 8000
CMD ["ai-assistant", "start"]
```

Build and run:

```bash
docker build -t ai-assistant-silver .
docker run -p 8000:8000 -v ~/.ai_assistant:/root/.ai_assistant ai-assistant-silver
```

### Production Deployment

#### System Requirements

- Python 3.11+
- 2GB RAM minimum
- 100GB+ disk space for vault
- SSL/TLS certificate for HTTPS

#### Installation Steps

1. **Create service user**

```bash
useradd -m -s /bin/bash ai-assistant
```

2. **Install application**

```bash
sudo -u ai-assistant -H bash << 'EOF'
cd /opt/ai-assistant
git clone https://github.com/anthropics/ai-assistant-silver.git
cd ai-assistant-silver
pip install -e .
EOF
```

3. **Configure systemd service**

Create `/etc/systemd/system/ai-assistant.service`:

```ini
[Unit]
Description=Silver-tier Functional AI Assistant
After=network.target

[Service]
Type=notify
User=ai-assistant
WorkingDirectory=/opt/ai-assistant/ai-assistant-silver
ExecStart=/usr/local/bin/ai-assistant start --prod
Restart=always
RestartSec=10

[Install]
WantedBy=multi-user.target
```

Enable and start:

```bash
sudo systemctl enable ai-assistant
sudo systemctl start ai-assistant
```

4. **Configure reverse proxy**

Nginx configuration:

```nginx
upstream ai_assistant {
    server 127.0.0.1:8000;
}

server {
    listen 443 ssl http2;
    server_name ai-assistant.example.com;

    ssl_certificate /etc/ssl/certs/cert.pem;
    ssl_certificate_key /etc/ssl/private/key.pem;

    location / {
        proxy_pass http://ai_assistant;
        proxy_set_header Host $host;
        proxy_set_header X-Real-IP $remote_addr;
        proxy_set_header X-Forwarded-For $proxy_add_x_forwarded_for;
        proxy_set_header X-Forwarded-Proto $scheme;
    }

    location /health {
        proxy_pass http://ai_assistant/api/health;
        access_log off;
    }
}

server {
    listen 80;
    server_name ai-assistant.example.com;
    return 301 https://$server_name$request_uri;
}
```

### Kubernetes Deployment

Deploy using Helm chart:

```bash
helm repo add ai-assistant https://charts.ai-assistant.org
helm install ai-assistant ai-assistant/ai-assistant-silver \
  --namespace ai-assistant \
  --create-namespace \
  --values values.yaml
```

Example values.yaml:

```yaml
replicaCount: 3

image:
  repository: ai-assistant-silver
  tag: latest
  pullPolicy: Always

resources:
  requests:
    memory: "512Mi"
    cpu: "500m"
  limits:
    memory: "2Gi"
    cpu: "2000m"

persistence:
  enabled: true
  size: 100Gi
  storageClass: "default"

config:
  backup:
    enabled: true
    retention_days: 30
  security:
    credential_storage: "os_keychain"
```

## Backup & Recovery

### Automated Backups

```bash
# Daily backup cron job
0 2 * * * /usr/local/bin/ai-assistant backup --full
0 4 * * * /usr/local/bin/ai-assistant backup --incremental
```

### Manual Backup

```bash
ai-assistant backup --full --output /backup/ai-assistant-$(date +%Y%m%d).tar.gz
```

### Recovery Procedure

```bash
# Stop service
sudo systemctl stop ai-assistant

# Restore backup
ai-assistant restore /backup/ai-assistant-20260121.tar.gz

# Verify
ai-assistant health-check

# Start service
sudo systemctl start ai-assistant
```

## Monitoring & Logging

### Application Logs

```bash
# View recent logs
journalctl -u ai-assistant -n 100 -f

# Export logs
journalctl -u ai-assistant --since "2026-01-20" > logs.txt
```

### Performance Monitoring

```bash
# Check system metrics
ai-assistant metrics

# Monitor in real-time
watch -n 5 'ai-assistant metrics'
```

### Health Checks

```bash
# Basic health
curl https://ai-assistant.example.com/api/health

# Detailed status
curl https://ai-assistant.example.com/api/metrics
```

## Security Hardening

1. **Firewall Rules**

```bash
# Allow only necessary ports
ufw allow 22/tcp    # SSH
ufw allow 443/tcp   # HTTPS
ufw allow 80/tcp    # HTTP (redirect to HTTPS)
ufw deny 8000/tcp   # Block direct app access
```

2. **SSL/TLS Configuration**

```bash
# Generate certificates
certbot certonly --standalone -d ai-assistant.example.com

# Auto-renewal
certbot renew --quiet
```

3. **Credential Management**

- Use OS keychain for credential storage
- Rotate credentials quarterly
- Never commit secrets to git

4. **Audit Logging**

Enable and monitor audit trail:

```bash
ai-assistant audit-log --export /var/log/ai-assistant/audit.json
```

## Troubleshooting Deployment

### Service won't start

```bash
# Check logs
journalctl -u ai-assistant -n 50

# Validate configuration
ai-assistant validate-config

# Check permissions
ls -la /opt/ai-assistant/
sudo chown -R ai-assistant:ai-assistant /opt/ai-assistant
```

### High memory usage

```bash
# Check memory metrics
ps aux | grep ai-assistant

# Optimize vault
ai-assistant optimize-vault

# Restart service
sudo systemctl restart ai-assistant
```

### Slow performance

```bash
# Profile application
ai-assistant profile --duration 60

# Check disk I/O
iostat -x 1 10

# Monitor network
iftop -n
```

## Maintenance

### Regular Tasks

- **Daily**: Check health status
- **Weekly**: Review audit logs
- **Monthly**: Rotate credentials, test backups
- **Quarterly**: Security updates, performance review

### Upgrade Procedure

```bash
# Backup before upgrade
ai-assistant backup --full

# Update application
pip install --upgrade ai-assistant-silver

# Migrate database (if needed)
ai-assistant migrate

# Restart service
sudo systemctl restart ai-assistant

# Verify upgrade
ai-assistant version
```

---

**Last Updated**: 2026-01-21
