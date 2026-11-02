# access-mgmt

Admin UI for managing Authentik group memberships (access control) for homelab apps.

## What it does

Shows all Google-federated Authentik users and lets you toggle their membership in managed groups (`audiobook`, `mdfileshare`) with a single click. Protected by Authentik proxy — admin role only.

## Stack

- FastAPI + Jinja2 + plain JS (no framework)
- Calls Authentik REST API directly
- Deployed on K3s via Flux, behind Authentik proxy

## Dev

```bash
make venv
make requirements
AUTHENTIK_URL=https://login.moonblade.work AUTHENTIK_TOKEN=<token> make run
```
