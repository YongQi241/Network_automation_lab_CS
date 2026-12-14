# CSC11004 — Container Network Automation

Group 4924 uses three FRRouting routers, two Alpine workstations, an Nginx
server, and a Python automation host. The routers form a triangle over
`l12`, `l13`, and `l23`. Each router has its own LAN, and `netauto`
reaches the routers over `mgmt`.

## Start Part A

Run from the project root with Docker Engine 28 or later and Docker Compose v2.
Enter a lab password when prompted. Compose reads it from `NET_PASS`.

PowerShell 7

```powershell
$env:NET_PASS = Read-Host 'Router SSH password' -MaskInput
docker version
docker compose config --quiet
docker compose up -d --build --wait
```

Bash

```bash
read -rsp 'Router SSH password: ' NET_PASS; printf '\n'
export NET_PASS
docker version
docker compose config --quiet
docker compose up -d --build --wait
```

From the host, SSH to `netadmin@localhost` on port 2201 for R1, 2202 for R2,
or 2203 for R3. From `netauto`, the router addresses are `172.20.24.11`,
`172.20.24.12`, and `172.20.24.13`. To stop the lab, run
`docker compose down`.

## Record the Part A evidence

Capture the four outputs while the lab is running. In PowerShell 7, run the
following from the project root.

```powershell
New-Item -ItemType Directory -Force latex_scr/evidence | Out-Null
docker compose --ansi never ps | Set-Content -Encoding utf8 latex_scr/evidence/compose-ps.txt
docker network ls --filter label=com.docker.compose.project=da3-4924 | Set-Content -Encoding utf8 latex_scr/evidence/network-ls.txt
docker compose exec -T h1 ip route | Set-Content -Encoding utf8 latex_scr/evidence/h1-ip-route.txt
docker compose exec -T r1 ip route | Set-Content -Encoding utf8 latex_scr/evidence/r1-ip-route.txt
```

In Bash, create the directory with `mkdir -p latex_scr/evidence` and replace
each `| Set-Content -Encoding utf8` with `>`.

Check that all seven services are running, the filtered network list contains
seven networks, `h1` has a default route via `10.149.124.1`, and `r1`
has only its connected routes at this stage.

## Deploy Part B

With the lab running, preview the commands for all three routers, back up their
current running configurations, and apply the generated configuration.
Continue to deployment after the backup succeeds.

```sh
docker compose exec -T netauto python -B deploy.py --dry-run
docker compose exec -T netauto python -B a2_backup.py
docker compose exec -T netauto python -B deploy.py
```

Edit `scripts/inventory.yaml` for router-specific values and
`scripts/templates/ospf.j2` for the shared FRRouting commands. The backup
script writes snapshots under `scripts/backups/`. A deployment changes only
the routers' running configuration. Before repeating it, take another backup.

Inspect the applied configuration on each router with these commands.

```sh
docker compose exec -T r1 vtysh -c 'show running-config'
docker compose exec -T r2 vtysh -c 'show running-config'
docker compose exec -T r3 vtysh -c 'show running-config'
```

## Build the report

From `latex_scr/`, run `xelatex report.tex` twice. The cover details are defined
in `report.tex`. Parts A–D each have their own file in `latex_scr/parts/`,
and Parts A and B read the captured outputs from `latex_scr/evidence/`.
