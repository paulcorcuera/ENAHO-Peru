"""Desde la raíz, python master.py 2024 2025 [--local] [--target annual|panel|all]."""
import argparse
import os
from pathlib import Path
import subprocess
import sys

ROOT = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT / "code/python"))
from annual import annual
from panel import links, panel


def fetch(first, last, inventory):
    subprocess.run([sys.executable, "code/download/fetch.py", str(first), str(last), inventory],
                   cwd=ROOT, check=True)


def main():
    parser = argparse.ArgumentParser(description="ENAHO, cortes anuales y pares longitudinales")
    parser.add_argument("first", type=int, nargs="?", default=2007)
    parser.add_argument("last", type=int, nargs="?", default=2025)
    parser.add_argument("--local", action="store_true", help="Usar archivos descomprimidos")
    parser.add_argument("--target", choices=("annual", "panel", "all", "quarterly"), default="all")
    args = parser.parse_args()
    if not 2007 <= args.first <= args.last <= 2025:
        parser.error("Se requiere 2007 <= inicio <= fin <= 2025.")
    raw = ROOT / "data/raw"
    panels = raw / "panel"
    if args.local:
        raw = Path(os.environ.get("ENAHO_RAW", raw))
        panels = Path(os.environ.get("ENAHO_PANEL", panels))
    if args.target == "quarterly":
        from quarterly import quarterly
        if args.last != 2025:
            parser.error("La edición trimestral cubre 2025.")
        if not args.local:
            fetch(2025, 2025, "spec/imr.csv")
        quarterly(raw)
        return
    if args.target != "panel":
        if not args.local:
            fetch(args.first, args.last, "spec/sources.csv")
        for year in range(args.first, args.last + 1):
            annual(raw, year)
    if args.target != "annual" and args.first < args.last:
        pairs = [links[y] for y in range(args.first, args.last)]
        if not args.local:
            years = [int(pair[key]) for pair in pairs for key in ("link_release", "weight_release")]
            fetch(min(years), max(years), "spec/panels.csv")
        for pair in pairs:
            panel(panels, pair)


if __name__ == "__main__":
    main()
