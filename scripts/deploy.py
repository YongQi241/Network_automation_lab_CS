"""Render and apply the lab's OSPF configuration to the running routers."""

import argparse
from pathlib import Path

from jinja2 import Environment, FileSystemLoader, StrictUndefined, TemplateError
from netmiko import ConnectHandler
from netmiko.exceptions import NetmikoAuthenticationException, NetmikoTimeoutException, ReadException
from yaml import YAMLError

from devices import connection, load_routers


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--dry-run", action="store_true", help="Print the configuration without connecting.")
    args = parser.parse_args()

    script_dir = Path(__file__).resolve().parent
    environment = Environment(
        loader=FileSystemLoader(script_dir / "templates"),
        undefined=StrictUndefined,
        trim_blocks=True,
        lstrip_blocks=True,
    )

    # Render all routers before opening the first SSH connection.
    try:
        template = environment.get_template("ospf.j2")
        routers = load_routers(script_dir / "inventory.yaml")
        configs = [
            (router["hostname"], router, template.render(**router))
            for router in routers.values()
        ]
    except (OSError, KeyError, TemplateError, YAMLError) as error:
        print(f"[FAIL] Cannot render router configurations: {error}")
        return 1

    for hostname, router, config in configs:
        print(f"! {hostname} ({router['host']})", flush=True)
        if args.dry_run:
            print(config)
            continue

        try:
            with ConnectHandler(**connection(router)) as session:
                output = session.send_config_set(config.splitlines())
        except (NetmikoAuthenticationException, NetmikoTimeoutException, ReadException, OSError) as error:
            print(f"[FAIL] {hostname}: {error}")
            return 1

        for line in output.splitlines():
            if line.lstrip().startswith("%"):
                print(f"[FAIL] {hostname}: {line.strip()}")
                return 1

        print(output.strip())
        print(f"[OK] {hostname}: applied to the running configuration")

    return 0


if __name__ == "__main__":
    raise SystemExit(main())
