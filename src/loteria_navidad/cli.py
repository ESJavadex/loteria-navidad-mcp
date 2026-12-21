"""Interfaz de línea de comandos."""
import argparse
import json
import sys
from pathlib import Path

from .core import check, parse_entry


def read_entries(path):
    entries = []
    with Path(path).open(encoding="utf-8-sig") as file:
        for index, line in enumerate(file, 1):
            entry = line.partition("#")[0].strip()
            if entry:
                try:
                    parse_entry(entry)
                except ValueError as exc:
                    raise ValueError(f"{path}:{index}: {exc}") from exc
                entries.append(entry)
    return entries


def main():
    parser = argparse.ArgumentParser(description="Consulta la Lotería de Navidad sin enviar tus números")
    parser.add_argument("numbers", nargs="*", metavar="NNNNN", help="números o NNNNN;importe")
    parser.add_argument("--file", type=Path, help="TXT UTF-8 con una entrada por línea")
    parser.add_argument("--year", type=int, default=2026)
    parser.add_argument("--json", action="store_true", help="salida estructurada")
    args = parser.parse_args()
    try:
        entries = args.numbers + (read_entries(args.file) if args.file else [])
        result = check(entries, args.year)
    except (OSError, ValueError) as exc:
        print(f"Error: {exc}", file=sys.stderr)
        return 2
    if args.json:
        print(json.dumps(result, ensure_ascii=False, indent=2))
    elif result["state"] == "not_started":
        print(f"Navidad {args.year}: aún no ha comenzado ({len(entries)} entradas).")
    elif result["state"] == "awaiting_results":
        print(f"Navidad {args.year}: el sorteo ya ha empezado, pero la fuente aún no publica premios "
              f"({len(entries)} entradas). Vuelve a consultar en unos minutos.")
    else:
        print(f"Navidad {args.year} · {result['state']} · fuente no oficial")
        for row in result["entries"]:
            print(f"{row['number']} ({row['stake_eur']} €): {row['gross_eur']} € brutos; "
                  f"{row['estimated_net_eur']} € netos estimados")
        print(f"Total: {result['total_gross_eur']} € brutos; "
              f"{result['total_estimated_net_eur']} € netos estimados")
    return 0


if __name__ == "__main__":
    sys.exit(main())
