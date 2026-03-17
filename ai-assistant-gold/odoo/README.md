# Odoo 19 Community Setup Guide

This guide explains how to set up Odoo 19 Community Edition using Docker Compose for the Gold-tier AI Assistant integration.

## Quick Start

### 1. Start Odoo with Docker Compose

```bash
# Start Odoo and PostgreSQL
docker-compose up -d

# Check status
docker-compose ps

# View logs
docker-compose logs -f odoo
```

### 2. Access Odoo

Open your browser and navigate to: **http://localhost:8069**

### 3. Initial Database Setup

On first launch, you'll see the Odoo database creation page:

1. **Database Name**: `odoo`
2. **Email**: `admin@example.com`
3. **Password**: `admin` (or choose a secure password)
4. **Master Password**: `odoo_password` (matches docker-compose env)

Click **Create Database**.

### 4. Install Accounting Module

After logging in:

1. Go to **Apps**
2. Search for "Accounting"
3. Click **Install** on "Invoicing" (free) or "Accounting" (full feature)
4. Wait for installation to complete

### 5. Configure Chart of Accounts

1. Go to **Invoicing > Configuration > Settings**
2. Enable **Chart of Accounts**
3. Select your country's chart of accounts
4. Click **Generate**

## Docker Compose Configuration

The `docker-compose.yml` file sets up:

| Service | Port | Description |
|---------|------|-------------|
| `odoo` | 8069 | Odoo 19 Community web interface |
| `postgres` | 5432 (internal) | PostgreSQL 15 database |

### Volumes

| Volume | Purpose |
|--------|---------|
| `odoo-web-data` | Odoo application data |
| `postgres-data` | Database persistence |
| `./odoo/addons` | Custom modules (mounted) |
| `./odoo/logs` | Odoo logs (mounted) |

## Connection Details for AI Assistant

Use these credentials in `config/odoo_config.json`:

```json
{
  "url": "http://localhost:8069",
  "db": "odoo",
  "username": "admin",
  "password": "admin",
  "mock_mode": false
}
```

## Common Commands

```bash
# Start services
docker-compose up -d

# Stop services
docker-compose down

# Restart services
docker-compose restart

# View logs
docker-compose logs -f odoo
docker-compose logs -f postgres

# Reset database (WARNING: deletes all data)
docker-compose down -v
docker-compose up -d

# Backup database
docker exec ai-assistant-postgres pg_dump -U odoo odoo > backup.sql

# Restore database
docker exec -i ai-assistant-postgres psql -U odoo odoo < backup.sql
```

## Troubleshooting

### Odoo won't start

```bash
# Check logs
docker-compose logs odoo

# Restart
docker-compose restart odoo
```

### Database connection error

```bash
# Check PostgreSQL is running
docker-compose ps postgres

# Restart PostgreSQL
docker-compose restart postgres
```

### Port 8069 already in use

Edit `docker-compose.yml` and change the port mapping:

```yaml
ports:
  - "8070:8069"  # Use 8070 instead
```

## Production Deployment

For production use:

1. **Change default passwords** in `docker-compose.yml`
2. **Use named volumes** for data persistence
3. **Add SSL/TLS** termination with nginx
4. **Set up backups** for PostgreSQL data
5. **Configure environment variables** via `.env` file

## Next Steps

After Odoo is running:

1. Create `config/odoo_config.json` with your credentials
2. Run `python cli_orchestrator.py --odoo-summary` to test connection
3. Configure the Odoo watcher for automatic monitoring
4. Set up approval workflows for accounting actions

---

**Generated**: 2026-03-12
**Version**: Gold Tier v3.0
