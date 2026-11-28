"""`chisel` (run the MCP server over stdio), `chisel doctor`, `chisel setup [blender|kicad]`."""

from __future__ import annotations

import argparse
import json


def main() -> None:
    parser = argparse.ArgumentParser(prog="chisel", description=__doc__)
    sub = parser.add_subparsers(dest="command")
    sub.add_parser("serve", help="run the MCP server over stdio (default)")
    sub.add_parser("doctor", help="show what chisel can reach on this machine")
    setup = sub.add_parser("setup", help="install the Blender add-on, the KiCad MCP server and KiCad lib tables")
    setup.add_argument("step", nargs="?", choices=["all", "blender", "kicad"], default="all")
    args = parser.parse_args()

    if args.command == "doctor":
        from chisel.setup import doctor

        print(json.dumps(doctor(), indent=2))
    elif args.command == "setup":
        from chisel.setup import setup

        setup(args.step)
    else:
        from chisel.server import build

        build().run(show_banner=False)
