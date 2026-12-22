import asyncio
import json

from kiasumiles import hosted


def test_hosted_tools_declare_read_only_behavior():
    async def exercise():
        registered = await hosted.mcp.list_tools()
        assert {tool.name for tool in registered} == set(hosted.HOSTED_TOOL_DESCRIPTIONS)
        for tool in registered:
            assert tool.title == tool.name.removeprefix("kiasumiles_").replace("_", " ").title()
            assert tool.annotations is not None
            assert tool.annotations.readOnlyHint is True
            assert tool.annotations.destructiveHint is False
            assert tool.annotations.openWorldHint is False
            assert tool.annotations.idempotentHint is True

    asyncio.run(exercise())


def test_new_tools_are_callable_through_mcp_with_generated_schemas():
    async def exercise():
        tools = {tool.name: tool for tool in await hosted.mcp.list_tools()}
        compare = tools["kiasumiles_compare_payment_methods"]
        changes = tools["kiasumiles_changes_since"]

        assert "amount_sgd" in compare.inputSchema["properties"]
        assert changes.inputSchema["required"] == ["since"]

        result = await hosted.mcp.call_tool(
            "kiasumiles_compare_payment_methods",
            {
                "merchant": "NTUC FairPrice",
                "cards": ["citi_rewards_mc", "amaze"],
                "amount_sgd": 20,
            },
        )
        payload = json.loads(result[0].text)
        assert payload["wallet_stored"] is False
        assert all(row["payment_method"] != "amaze" for row in payload["methods"])

        result = await hosted.mcp.call_tool(
            "kiasumiles_changes_since", {"since": "2026-08-01"}
        )
        payload = json.loads(result[0].text)
        assert payload["changes"]
        assert all("source" not in key for row in payload["changes"] for key in row)

    asyncio.run(exercise())
