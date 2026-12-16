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

## Part C — Verify, save and test from H1

## Check the running configuration

Run this command in either shell.

```sh
docker compose exec -T netauto python -B verify.py
```

Each router must have the expected hostname, exactly the expected Full
neighbor IDs, and selected OSPF routes to both remote loopbacks and both
remote LANs. The script checks up to nine times with five seconds between
attempts. Expect 18 passing checks in the final attempt and exit code 0.
On failure, inspect the failing router before proceeding. The following
example checks R1.

```sh
docker compose exec -T r1 vtysh -c 'show ip ospf neighbor'
docker compose exec -T r1 vtysh -c 'show ip route ospf'
```

### Save and capture the successful run

Choose one shell. Confirm that the backup list includes a timestamped
`.cfg` for each hostname. The save command repeats verification and sends
`write memory` only if every router passes. Look for three save confirmations
and `RESULT: PASS`. A failed check leaves the running configuration in place.

**Bash**

```bash
set -o pipefail
out=latex_scr/evidence
mkdir -p "$out"
ls -lh scripts/backups/ | tee "$out/backup-list.txt"
docker compose exec -T netauto python -B verify.py --save 2>&1 | tee "$out/verify-pass.txt"
echo "Exit code: $?"
```

**PowerShell 7**

```powershell
$out = 'latex_scr/evidence'
New-Item -ItemType Directory -Force $out | Out-Null
Get-ChildItem scripts/backups/*.cfg | Select-Object Name,Length | Format-Table -AutoSize | Out-String -Width 160 | Tee-Object "$out/backup-list.txt"
docker compose exec -T netauto python -B verify.py --save 2>&1 | Tee-Object "$out/verify-pass.txt"
"Exit code: $LASTEXITCODE"
```

### Test a wrong LAN without changing the routers

Use a temporary copy of the inventory. Change only R3's LAN from
`10.149.124.128/26` to `10.149.124.192/26`. Do not deploy the copy.
Keep the same terminal for the remaining steps.

**Bash**

```bash
(
  tmp=$(mktemp scripts/inventory-test-XXXXXX.yaml) || exit 1
  trap 'rm -f "$tmp"' EXIT
  sed 's|10\.149\.124\.128/26|10.149.124.192/26|' scripts/inventory.yaml > "$tmp"
  grep -F '10.149.124.192/26' "$tmp" || exit 1
  docker compose exec -T netauto python -B verify.py --inventory "${tmp##*/}" 2>&1 | tee "$out/verify-fail.txt"
  rc=${PIPESTATUS[0]}
  echo "Exit code: $rc" | tee -a "$out/verify-fail.txt"
)
```

**PowerShell 7**

```powershell
$name = "inventory-test-$([guid]::NewGuid()).yaml"
try {
    $yaml = Get-Content scripts/inventory.yaml -Raw
    if (!$yaml.Contains('10.149.124.128/26')) { throw 'Check the R3 LAN in inventory.yaml' }
    $yaml.Replace('10.149.124.128/26','10.149.124.192/26') | Set-Content "scripts/$name" -Encoding utf8
    docker compose exec -T netauto python -B verify.py --inventory $name 2>&1 | Tee-Object "$out/verify-fail.txt"
    $rc = $LASTEXITCODE
    "Exit code: $rc" | Tee-Object -FilePath "$out/verify-fail.txt" -Append
} finally {
    Remove-Item "scripts/$name" -ErrorAction SilentlyContinue
}
```

Expect R1 and R2 to report the missing R3 LAN, followed by `RESULT: FAIL`
and exit code 1. An SSH or file error does not count. Check the original
inventory again in either shell and confirm `RESULT: PASS`.

```sh
docker compose exec -T netauto python -B verify.py
```

### Capture end-to-end results

**Bash**

```bash
docker compose exec -T h1 ping -c 3 10.149.124.74 | tee "$out/ping-h2.txt"
docker compose exec -T h1 wget -qO- http://10.149.124.138 | tee "$out/wget-srv3.txt"
docker compose exec -T h1 traceroute -n 10.149.124.138 | tee "$out/traceroute-srv3.txt"
```

**PowerShell 7**

```powershell
docker compose exec -T h1 ping -c 3 10.149.124.74 | Tee-Object "$out/ping-h2.txt"
docker compose exec -T h1 wget -qO- http://10.149.124.138 | Tee-Object "$out/wget-srv3.txt"
docker compose exec -T h1 traceroute -n 10.149.124.138 | Tee-Object "$out/traceroute-srv3.txt"
```

Expect three replies, HTML containing “Nhóm 4924”, and the path H1 → R1
→ R3 → SRV3 over L13. The LAN3 route costs 20 via L13 and 30 via R2.


## Build the report

From `latex_scr/`, run `xelatex report.tex` twice. The cover details are defined
in `report.tex`. Parts A–D each have their own file in `latex_scr/parts/`,
and Parts A and B read the captured outputs from `latex_scr/evidence/`.
