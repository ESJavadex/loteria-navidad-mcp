"""Servidor MCP de solo lectura por stdio."""
from typing import Annotated, Any

from mcp.server.fastmcp import FastMCP
from mcp.server.fastmcp.exceptions import ToolError

from .core import check

server = FastMCP("Lotería de Navidad", instructions=(
    "Consulta resultados no oficiales del Sorteo Extraordinario de Navidad. "
    "Cuando el estado es not_started no hay premios que cotejar. "
    "Con awaiting_results el sorteo ya ha empezado, pero la fuente aún no publica premios: "
    "no digas que no ha tocado nada; vuelve a consultar en unos minutos. "
    "Los números de cinco cifras se procesan localmente."
))


@server.tool(annotations={"readOnlyHint": True, "openWorldHint": True})
def consultar_numero(
    numero: Annotated[str, "Cinco cifras, incluidos los ceros a la izquierda; ej. 01234"],
    importe: Annotated[str, "Euros jugados de ese décimo, entre 0,01 y 20"] = "20",
    year: Annotated[int, "Año del sorteo"] = 2026,
) -> dict[str, Any]:
    """Consulta un número y calcula el premio bruto y neto estimado."""
    try:
        return check([f"{numero};{importe}"], year)
    except ValueError as exc:
        raise ToolError(str(exc)) from exc


@server.tool(annotations={"readOnlyHint": True, "openWorldHint": True})
def consultar_numeros(
    numeros: Annotated[list[str], "Lista de NNNNN o NNNNN;importe. Los repetidos se suman."],
    year: Annotated[int, "Año del sorteo"] = 2026,
) -> dict[str, Any]:
    """Consulta hasta 1000 números en bloque y devuelve premios y totales."""
    try:
        return check(numeros, year)
    except ValueError as exc:
        raise ToolError(str(exc)) from exc


def main():
    server.run(transport="stdio")


if __name__ == "__main__":
    main()
