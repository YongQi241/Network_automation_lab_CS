# CSC11004 Network Automation Lab Kit

Two FRRouting routers (r1, r2), one automation host (netauto) and, for the optional
Part C, one NETCONF device (nc1, Netopeer2), all in Docker.
Runs the same way on Windows, macOS (Intel or Apple Silicon) and Linux.

| Path | Role |
|---|---|
| `compose.yaml` | The lab topology: r1, r2, nc1, netauto and two networks |
| `router/` | Router image: Ubuntu + FRRouting + SSH (login shell is vtysh) |
| `netconf/` | NETCONF device image (Part C): Ubuntu 22.04 + Netopeer2 + sysrepo |
| `netauto/` | Automation host image: Python + Netmiko + Jinja2 + PyYAML + ncclient |
| `scripts/` | Lab scripts, mounted into netauto at `/lab` |

## Quick start

```bash
export NET_PASS='Lab@2026'          # Windows PowerShell: $env:NET_PASS = 'Lab@2026'
docker compose up -d --build        # first run builds the images (a few minutes)
docker compose exec netauto bash    # shell on the automation host, in /lab
python a1_show.py                   # Part A: show commands
python a2_backup.py                 # Part A: backup running-config
python b1_config.py --dry-run       # Part B: print the generated config
python b1_config.py                 # Part B: push OSPF config
python b2_verify.py                 # Part B: check OSPF routes
python c1_hello.py                  # Part C: NETCONF capabilities and YANG modules
python c2_get.py                    # Part C: read the running datastore
python c3_edit.py                   # Part C: edit candidate, then commit
python c4_atomic.py                 # Part C: a bad change is rejected as a whole
exit
docker compose down                 # remove the lab
```

Manual access from the laptop: `ssh -p 2201 netadmin@localhost` (r1), port 2202 for r2.
nc1 stores configuration only (it does not route). See its running datastore from the laptop with
`docker compose exec nc1 sysrepocfg -X -d running -m ietf-interfaces`.
