"""Check FRR against inventory. Save only after every router passes."""
import argparse
import re
import time
from pathlib import Path

from netmiko import ConnectHandler
from devices import connection, load_routers

ROOT = Path(__file__).resolve().parent


def command(session, cmd):
    output = session.send_command(cmd)
    for line in output.splitlines():
        if line.lstrip().startswith("%"):
            raise RuntimeError(line.strip())
    return output


def check(name, routers):
    router = routers[name]
    with ConnectHandler(**connection(router)) as session:
        config = command(session, "show running-config")
        neighbors = command(session, "show ip ospf neighbor")
        routes = command(session, "show ip route ospf")

    checks = []

    def report(ok, message):
        checks.append(ok)
        print(f"[{'PASS' if ok else 'FAIL'}] {name} {message}", flush=True)

    match = re.search(r"(?m)^hostname\s+(\S+)", config)
    actual = match.group(1) if match else "?"
    report(actual == router["hostname"], f"hostname {actual}, expected {router['hostname']}")

    expected = sorted(peer["loopback"] for key, peer in routers.items()
                      if key != name and router["links"].keys() & peer["links"].keys())
    rows = re.findall(r"(?m)^[ \t]*([\d.]+)\s+\d+\s+(\S+)", neighbors)
    full = sorted(rid for rid, state in rows if state.split("/")[0] == "Full")
    report(full == expected and len(rows) == len(expected),
           f"expected Full {expected}, observed {rows}")

    # Match selected OSPF prefixes only, ignoring local O and ECMP continuation lines.
    learned = set(re.findall(r"(?m)^[ \t]*O>\*\s+([\d.]+/\d+)\s", routes))
    for key, peer in routers.items():
        if key != name:
            for label, prefix in [("loopback", peer["loopback"] + "/32"),
                                  ("LAN", peer["lan"]["network"])]:
                report(prefix in learned, f"OSPF {key} {label} {prefix}")
    return all(checks)


def run(args):
    routers = load_routers(args.inventory)
    if len(routers) != 3 or len({r["host"] for r in routers.values()}) != 3:
        raise ValueError("Expected three distinct routers")
    for attempt in range(1, 10):
        print(f"Attempt {attempt}/9", flush=True)
        passed = True
        for name in routers:
            try:
                if not check(name, routers):
                    passed = False
            except Exception as exc:
                print(f"[FAIL] {name} {exc}")
                passed = False
        if passed:
            break
        if attempt < 9:
            time.sleep(5)
    else:
        return False

    if args.save:
        for router in routers.values():
            print(f"Saving {router['hostname']}...", flush=True)
            with ConnectHandler(**connection(router)) as session:
                reply = command(session, "write memory")
            print(reply)
            if (re.search(r"error|fail|cannot|denied|unable|not saved", reply, re.I)
                    or not re.search(r"\[OK\]|configuration saved|saved to", reply, re.I)):
                raise RuntimeError(f"Save unconfirmed on {router['hostname']}")
    return True


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--save", action="store_true")
    parser.add_argument("--inventory", type=Path, default=ROOT / "inventory.yaml")
    args = parser.parse_args()
    try:
        ok = run(args)
    except (Exception, SystemExit) as exc:
        print(f"[FAIL] {exc}")
        ok = False
    print("RESULT: PASS" if ok else "RESULT: FAIL")
    return 0 if ok else 1


if __name__ == "__main__":
    raise SystemExit(main())
