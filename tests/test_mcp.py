import importlib.util
import sys
import unittest

HAS_MCP = importlib.util.find_spec("mcp") is not None


@unittest.skipUnless(HAS_MCP, "instala el extra mcp")
class MCPTest(unittest.IsolatedAsyncioTestCase):
    async def test_stdio_tools(self):
        from mcp import ClientSession, StdioServerParameters
        from mcp.client.stdio import stdio_client

        target = StdioServerParameters(command=sys.executable, args=["-m", "loteria_navidad.server"])
        async with stdio_client(target) as (read, write):
            async with ClientSession(read, write) as session:
                await session.initialize()
                result = await session.list_tools()
                self.assertEqual({tool.name for tool in result.tools}, {"consultar_numero", "consultar_numeros"})
                invalid = await session.call_tool("consultar_numero", {"numero": "42"})
                self.assertTrue(invalid.isError)
