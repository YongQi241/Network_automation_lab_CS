"""Back up running configs before changing FRR."""
from datetime import datetime
from pathlib import Path
import re

from netmiko import ConnectHandler
from devices import connection, load_routers

ROOT = Path(__file__).resolve().parent


def main():
    routers = load_routers(ROOT / "inventory.yaml")
    if len(routers) != 3 or len({r["host"] for r in routers.values()}) != 3:
        raise ValueError("Expected three distinct routers")
    directory = ROOT / "backups"
    directory.mkdir(exist_ok=True)
    stamp = datetime.now().strftime("%Y%m%d-%H%M%S-%f")
    for name, router in routers.items():
        with ConnectHandler(**connection(router)) as session:
            config = session.send_command("show running-config")
        match = re.search(r"(?m)^hostname[ \t]+([\w.-]+)[ \t]*\r?$", config)
        if not match or re.search(r"(?m)^\s*%", config) or config.strip().splitlines()[-1] != "end":
            raise ValueError(f"{name} invalid or incomplete running-config")
        path = directory / f"{match.group(1)}-{stamp}.cfg"
        with path.open("x", encoding="utf-8") as file:
            file.write(config.rstrip() + "\n")
        print(f"[OK] {name} -> {path}")
    return 0


if __name__ == "__main__":
    try:
        main()
    except Exception as exc:
        print(f"[FAIL] {exc}")
        raise SystemExit(1)
