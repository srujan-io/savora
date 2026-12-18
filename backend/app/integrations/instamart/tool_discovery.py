from mcp.types import ListToolsResult

from app.integrations.instamart.schemas import (
    ToolCatalogue,
    ToolDefinition,
)


class ToolDiscoveryService:
    @staticmethod
    def parse(tools_result: ListToolsResult) -> ToolCatalogue:
        tools = [
            ToolDefinition(
                name=tool.name,
                description=tool.description,
                input_schema=tool.input_schema,
            )
            for tool in tools_result.tools
        ]
        return ToolCatalogue(
            tool_count=len(tools),
            tool_names=[tool.name for tool in tools],
            tools=tools,
        )
