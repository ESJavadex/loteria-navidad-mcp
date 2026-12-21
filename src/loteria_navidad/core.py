"""Cliente de solo lectura y cálculo compartido por CLI y MCP."""
import json
import re
from datetime import datetime, timezone
from decimal import Decimal, ROUND_HALF_UP
from urllib.request import urlopen

BASE = "https://api-loteria.pabloclementeperez.com/output/LoteriaNavidad"
SOURCE = "https://github.com/pclemente/NumerosLoteriaNavidad"
MAX_ENTRIES = 1000


class SourceError(ValueError):
    """No se dispone de una publicación coherente para el sorteo pedido."""


def parse_entry(line):
    if not isinstance(line, str):
        raise ValueError("Pasa el número como texto para conservar los ceros iniciales")
    match = re.fullmatch(r"([0-9]{5})(?:\s*;\s*([0-9]{1,2}(?:[.,][0-9]{1,2})?))?", line.strip())
    if not match:
        raise ValueError("Usa cinco cifras o el formato NNNNN;importe")
    number, raw = match.groups()
    stake = Decimal((raw or "20").replace(",", "."))
    if not 0 < stake <= 20:
        raise ValueError("El importe de cada entrada debe ser mayor que 0 y como máximo 20 €")
    return number, stake


def fetch(suffix):
    with urlopen(f"{BASE}{suffix}.json", timeout=12) as response:
        payload = json.loads(response.read(2_000_001))
    if not isinstance(payload, dict):
        raise SourceError("La fuente no devolvió un objeto JSON")
    return payload


def header(payload, year, status=None):
    if int(payload.get("year", 0)) != year:
        raise SourceError(f"La fuente no ofrece un resultado de Navidad {year}")
    observed = int(payload["status"])
    if observed not in range(5) or (status is not None and observed != status):
        raise SourceError("Publicación incoherente o en actualización; vuelve a consultar")
    return observed


def draw_started(payload, now=None):
    """La fuente sigue en estado 0 hasta publicar el primer premio, aunque el sorteo ya haya empezado."""
    try:
        return (now or datetime.now(timezone.utc)) >= datetime.fromisoformat(payload["drawDate"])
    except (KeyError, TypeError, ValueError):  # sin fecha, o sin zona horaria: no se afirma nada
        return False


def money(value):
    return str(value.quantize(Decimal(".01"), rounding=ROUND_HALF_UP))


def check(entries, year=2026, get=fetch, now=None):
    """Devuelve importes en EUR como cadenas y marca el carácter provisional."""
    if not entries or len(entries) > MAX_ENTRIES:
        raise ValueError(f"Indica entre 1 y {MAX_ENTRIES} entradas")
    parsed = [parse_entry(entry) for entry in entries]
    if type(year) is not int or not 2000 <= year <= 9999:
        raise ValueError("Indica un año válido")
    try:
        current = get("CurrentStatus")
        state = header(current, year)
        prizes = {}
        if state:
            payload = get("")
            header(payload, year, state)
            for key, raw in payload.items():
                if key in {"status", "year"}:
                    continue
                value = Decimal(str(raw))
                if not re.fullmatch(r"[0-9]{1,5}", key) or not value.is_finite() or not 0 < value <= 10_000_000:
                    raise SourceError("Formato de premios inesperado")
                prizes[int(key)] = value / 10  # Por serie → por décimo
            if not prizes:
                raise SourceError("No hay importes publicados en el listado")
    except SourceError:
        raise
    except (OSError, ValueError, KeyError, TypeError, ArithmeticError) as exc:
        raise SourceError("No se pudo leer o validar la fuente de resultados") from exc

    label = {0: "not_started", 1: "partial", 2: "complete", 3: "unofficial_final", 4: "final"}[state]
    if not state and draw_started(current, now):
        label = "awaiting_results"

    rows = []
    gross_total = net_total = Decimal(0)
    for number, stake in parsed:
        full_prize = prizes.get(int(number), Decimal(0))
        part = stake / 20
        gross = full_prize * part
        net = gross - max(full_prize - 40_000, 0) * Decimal(".20") * part
        gross_total += gross
        net_total += net
        rows.append({
            "number": number, "stake_eur": money(stake),
            "gross_eur": money(gross) if state else None,
            "estimated_net_eur": money(net) if state else None,
        })
    return {
        "year": year,
        "state": label,
        "source": SOURCE, "source_status": state,
        "officially_verified": state == 4,  # la fuente declara haberlo contrastado con la lista de SELAE
        "total_stake_eur": money(sum(stake for _, stake in parsed)),
        "total_gross_eur": money(gross_total) if state else None,
        "total_estimated_net_eur": money(net_total) if state else None,
        "entries": rows,
    }
