# deploy/

Server files for running Silivance on the Oracle Cloud VM.
The step-by-step guide explains each one.

| File | Goes to | Purpose |
|---|---|---|
| `deploy.sh` | `/opt/silivance/bin/deploy.sh` | Install a tag or commit as a new release, switch, health-check, auto-rollback |
| `rollback.sh` | `/opt/silivance/bin/rollback.sh` | Switch back to an earlier release (`--list` to see them) |
| `silivance.service` | `/etc/systemd/system/silivance.service` | Runs uvicorn on 127.0.0.1:8000 as the `silivance` user |
| `sudoers-silivance-deploy` | `/etc/sudoers.d/silivance-deploy` | Lets `deploy` restart the service and nothing else |
| `nginx-silivance.conf` | inside the 443 block of `/etc/nginx/sites-available/silivance` | Reverse proxy to the app |
