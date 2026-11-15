"""End-to-end tests for CLI subcommands and MCP stdio JSON-RPC server."""

from __future__ import annotations

import io
import json

import pytest

from white_whale_bazi.cli import display_width, main
from white_whale_bazi.mcp_server import serve_stdio


def test_cli_chart_and_table_alignment(capsys: pytest.CaptureFixture[str]) -> None:
    rc = main(["chart", "--date", "1988-07-15", "--time", "00:30", "--city", "乌鲁木齐", "--gender", "female"])
    assert rc == 0
    out = capsys.readouterr().out
    assert "庚(金)" in out
    assert "穷通宝鉴·庚日未月" in out

    # Every box-drawing row inside the first table block must share identical CJK display width
    box_lines = []
    for ln in out.splitlines():
        if ln.startswith(("┌", "│", "├", "└")):
            box_lines.append(ln)
            if ln.startswith("└"):
                break
    widths = {display_width(ln) for ln in box_lines}
    assert len(widths) == 1


def test_cli_json_outputs(capsys: pytest.CaptureFixture[str]) -> None:
    assert main(["compare-solar", "--date", "1988-07-15", "--time", "00:30", "--city", "乌鲁木齐", "--json"]) == 0
    cmp_data = json.loads(capsys.readouterr().out)
    assert cmp_data["has_difference"] is True
    assert cmp_data["calibrated_four_pillars"] == "戊辰 己未 庚午 丁亥"

    assert main(["liuyao", "--lines", "7,8,9,7,6,8", "--date", "2026-11-15", "--time", "14:20", "--json"]) == 0
    ly_data = json.loads(capsys.readouterr().out)
    assert ly_data["primary_hexagram"]["full_name"] == "雷火丰"


def test_mcp_stdio_newline_jsonrpc_roundtrip() -> None:
    requests = [
        {"jsonrpc": "2.0", "id": 1, "method": "initialize", "params": {"protocolVersion": "2024-11-05"}},
        {"jsonrpc": "2.0", "method": "notifications/initialized"},
        {"jsonrpc": "2.0", "id": 2, "method": "tools/list"},
        {
            "jsonrpc": "2.0",
            "id": 3,
            "method": "tools/call",
            "params": {
                "name": "calculate_true_solar_bazi",
                "arguments": {
                    "birth_date": "1988-07-15",
                    "birth_time": "00:30",
                    "city": "乌鲁木齐",
                    "gender": "female",
                },
            },
        },
        {
            "jsonrpc": "2.0",
            "id": 4,
            "method": "tools/call",
            "params": {
                "name": "cast_liuyao_hexagram",
                "arguments": {
                    "lines": [7, 8, 9, 7, 6, 8],
                    "cast_date": "2026-11-15",
                    "cast_time": "14:20",
                    "city": "北京",
                },
            },
        },
    ]

    raw_in = ("\n".join(json.dumps(r, ensure_ascii=False) for r in requests) + "\n").encode("utf-8")
    in_buf = io.BytesIO(raw_in)
    out_buf = io.BytesIO()

    serve_stdio(stdin=in_buf, stdout=out_buf)

    lines = [ln for ln in out_buf.getvalue().decode("utf-8").splitlines() if ln.strip()]
    # Notification must not produce a response -> 4 responses expected for ids 1, 2, 3, 4
    assert len(lines) == 4
    responses = [json.loads(ln) for ln in lines]

    assert responses[0]["id"] == 1
    assert responses[0]["result"]["serverInfo"]["name"] == "white-whale-bazi"

    tool_names = [t["name"] for t in responses[1]["result"]["tools"]]
    assert tool_names == ["calculate_true_solar_bazi", "cast_liuyao_hexagram"]

    bazi_res = responses[2]["result"]
    assert bazi_res["isError"] is False
    bazi_payload = json.loads(bazi_res["content"][0]["text"])
    assert bazi_payload["bazi_chart"]["four_pillars"] == "戊辰 己未 庚午 丁亥"
    assert bazi_payload["classical_canon"]["qiongtong_baojian"]["climate_gods"] == ["丁", "甲"]

    ly_res = responses[3]["result"]
    assert ly_res["isError"] is False
    ly_payload = json.loads(ly_res["content"][0]["text"])
    assert ly_payload["liuyao_plate"]["primary_hexagram"]["full_name"] == "雷火丰"


def test_mcp_stdio_content_length_framing_and_error_handling() -> None:
    req = {
        "jsonrpc": "2.0",
        "id": 99,
        "method": "tools/call",
        "params": {
            "name": "calculate_true_solar_bazi",
            "arguments": {"birth_date": "1990-01-01", "birth_time": "未知"},
        },
    }
    body = json.dumps(req, ensure_ascii=False).encode("utf-8")
    framed = f"Content-Length: {len(body)}\r\n\r\n".encode("ascii") + body

    in_buf = io.BytesIO(framed)
    out_buf = io.BytesIO()
    serve_stdio(stdin=in_buf, stdout=out_buf)

    raw_out = out_buf.getvalue()
    assert raw_out.startswith(b"Content-Length:")
    _, json_part = raw_out.split(b"\r\n\r\n", 1)
    resp = json.loads(json_part.decode("utf-8"))
    assert resp["id"] == 99
    assert resp["result"]["isError"] is True
    assert "出生时辰未知" in resp["result"]["content"][0]["text"]
