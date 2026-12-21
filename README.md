# Lotería de Navidad · CLI + MCP

Consulta uno o varios números del Sorteo Extraordinario de Navidad. Los números
y los importes se cotejan en tu equipo: el programa descarga el listado
comunitario, no envía tu cartera al proveedor. No requiere API key.

## CLI (Python 3.11+)

Desde el repositorio:

```sh
python3 -m pip install .
loteria-navidad 01234
loteria-navidad 01234 05678 '09012;0,20' --json
loteria-navidad --file ejemplo.txt --year 2026
```

En el TXT, una entrada de cinco cifras por línea. Con `;importe` indicas una
participación (por defecto, un décimo de 20 €). Un número repetido en la entrada
se trata como otra participación. Las líneas vacías y los comentarios con `#`
se ignoran.

## MCP por stdio

En clientes que admiten la configuración `mcpServers`, con
[uv](https://docs.astral.sh/uv/) instalado:

```json
{
  "mcpServers": {
    "loteria-navidad": {
      "command": "uvx",
      "args": [
        "--from",
        "loteria-navidad[mcp] @ git+https://github.com/ESJavadex/loteria-navidad-mcp.git@v0.1.1",
        "loteria-navidad-mcp"
      ]
    }
  }
}
```

O instala el extra `python3 -m pip install '.[mcp]'` y ejecuta
`loteria-navidad-mcp`. Ajusta el ejecutable a su ruta absoluta si tu cliente no
hereda el PATH. El servidor expone dos herramientas de solo lectura:

- `consultar_numero`: `{"numero":"01234","importe":"0,20","year":2026}`
- `consultar_numeros`: `{"numeros":["01234","05678;0,20"],"year":2026}`

Mantén los números como cadenas para preservar los ceros iniciales.

## Resultados y límites

Usa [NumerosLoteriaNavidad](https://github.com/pclemente/NumerosLoteriaNavidad),
una API comunitaria basada en RTVE. Antes de empezar, el premio es `null`, no
cero. Si el sorteo ya ha empezado y la fuente aún no publica nada, el estado es
`awaiting_results`: vuelve a consultar en unos minutos. Durante la emisión, una cifra de cero significa que el listado aún no
refleja un premio para ese número. Se protege contra resultados de otro año o
una publicación inconsistente. El valor predeterminado es 2026; cambiar el año
requiere que el proveedor publique el estado y los resultados de ese año.
Los importes netos son estimaciones, con el gravamen y la exención prorrateados
por participación. `officially_verified` solo es `true` cuando la fuente
declara haber contrastado el listado con la lista oficial. Contrasta siempre los
premios y el cobro con SELAE.

## Desarrollo

```sh
uv run --extra mcp python -m unittest discover -s tests -v
```
