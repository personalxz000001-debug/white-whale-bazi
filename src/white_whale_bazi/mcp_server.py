"""Standard Model Context Protocol (MCP) stdio server with zero external runtime dependencies."""

from __future__ import annotations

import json
import sys
from datetime import datetime
from typing import Any, BinaryIO

from .bazi_chart import ZiMode, compare_solar_bazi
from .classical_canon import match_classical_canon
from .liuyao_cast import cast_liuyao
from .protocol import load_anti_hedging_schema

SERVER_NAME = "white-whale-bazi"
SERVER_VERSION = "0.2.0"
DEFAULT_PROTOCOL_VERSION = "2024-11-05"
SUPPORTED_PROTOCOL_VERSIONS = {"2024-11-05", "2025-03-26", "2025-06-18"}

MCP_TOOLS_SPEC: list[dict[str, Any]] = [
    {
        "name": "calculate_true_solar_bazi",
        "description": (
            "Calculate deterministic True Solar Time (Equation of Time + longitude + 1986-1991 PRC DST rollback), "
            "minute-precision 24 Solar Terms Four Pillars (Bazi) chart, uncalibrated vs calibrated pillar diff, "
            "matched Di Tian Sui (滴天髓) & Qiong Tong Bao Jian (穷通宝鉴) public-domain canons, and anti-hedging output constraints."
        ),
        "inputSchema": {
            "type": "object",
            "required": ["birth_date", "birth_time"],
            "properties": {
                "birth_date": {
                    "type": "string",
                    "description": "Gregorian birth date in YYYY-MM-DD format (e.g. '1988-07-15').",
                },
                "birth_time": {
                    "type": "string",
                    "description": "Wall-clock birth time in HH:MM or HH:MM:SS format (e.g. '00:30'). Unknown birth time is rejected.",
                },
                "city": {
                    "type": "string",
                    "default": "北京",
                    "description": "Birth city name in Chinese or English (360+ Chinese cities & 35+ global cities built-in).",
                },
                "gender": {
                    "type": "string",
                    "enum": ["male", "female"],
                    "default": "male",
                    "description": "Gender ('male' for 乾造, 'female' for 坤造), used for clockwise/counter-clockwise 10-year luck cycles.",
                },
                "zi_mode": {
                    "type": "string",
                    "enum": ["23:00", "00:00"],
                    "default": "23:00",
                    "description": "Zi-hour day rollover rule: '23:00' advances day pillar at 23:00; '00:00' keeps current day pillar during 23:00-23:59 (late Zi).",
                },
                "longitude": {
                    "type": "number",
                    "description": "Optional custom longitude (-180..180, East positive) overriding city lookup.",
                },
                "latitude": {
                    "type": "number",
                    "description": "Optional custom latitude (-90..90).",
                },
            },
        },
    },
    {
        "name": "cast_liuyao_hexagram",
        "description": (
            "Cast a deterministic Three-Coin Jing Fang Najia (京房纳甲) Liuyao hexagram plate, outputting primary/nuclear/changed "
            "hexagrams, Eight-Palace Shi/Ying, Six Relatives, Six Beasts, Fushen (hidden spirits), Day/Month stem-branch Xunkong, "
            "and public-domain Zhouyi (周易) hexagram texts."
        ),
        "inputSchema": {
            "type": "object",
            "properties": {
                "question": {
                    "type": "string",
                    "default": "",
                    "description": "Concrete decision question being evaluated.",
                },
                "lines": {
                    "type": "array",
                    "items": {"type": "integer", "enum": [6, 7, 8, 9]},
                    "minItems": 6,
                    "maxItems": 6,
                    "description": "Optional 6 line values bottom-up (初爻->上爻): 6=老阴(动), 7=少阳(静), 8=少阴(静), 9=老阳(动).",
                },
                "seed": {
                    "type": "string",
                    "description": "Optional deterministic seed string simulating 6 tosses of 3 bronze coins.",
                },
                "cast_date": {
                    "type": "string",
                    "description": "Optional Gregorian date YYYY-MM-DD of casting (defaults to current local date).",
                },
                "cast_time": {
                    "type": "string",
                    "description": "Optional HH:MM time of casting (defaults to current local time).",
                },
                "city": {
                    "type": "string",
                    "default": "北京",
                    "description": "City for True Solar Time stem-branch calendar context.",
                },
            },
        },
    },
]


def execute_tool_call(name: str, arguments: dict[str, Any] | None) -> dict[str, Any]:
    """Execute an MCP tool by name and return structured deterministic payload."""
    args = arguments or {}

    if name == "calculate_true_solar_bazi":
        birth_date = str(args.get("birth_date", "")).strip()
        birth_time = str(args.get("birth_time", "")).strip()
        city = str(args.get("city", "北京")).strip() or "北京"
        gender = str(args.get("gender", "male")).strip() or "male"
        raw_zi = str(args.get("zi_mode", "23:00")).strip()
        zi_mode: ZiMode = "00:00" if raw_zi == "00:00" else "23:00"
        lon = float(args["longitude"]) if args.get("longitude") is not None else None
        lat = float(args["latitude"]) if args.get("latitude") is not None else None

        comp = compare_solar_bazi(
            birth_date,
            birth_time,
            city,
            gender,
            zi_mode=zi_mode,
            longitude=lon,
            latitude=lat,
        )
        canon = match_classical_canon(comp.calibrated_chart)
        schema = load_anti_hedging_schema()

        return {
            "engine": f"{SERVER_NAME} v{SERVER_VERSION} (deterministic local kernel)",
            "solar_comparison": comp.to_dict(),
            "bazi_chart": comp.calibrated_chart.to_dict(),
            "classical_canon": canon.to_dict(),
            "anti_hedging_constraints": {
                "lead_with_single_verdict": True,
                "require_gregorian_years_and_real_age": True,
                "forbidden_phrases": schema["x_forbidden_hedging_phrases"],
                "required_fields": schema["required"],
            },
            "online_full_engine_reference": {
                "note": "Local open-source kernel provides astronomical True Solar Time, Four Pillars, and public-domain classical lookup. Four-lineage conflict adjudication, 823-case benchmarked pattern breaking, A-tier asset quantification, and Bazi x Liuyao cross-deduction run on baijingce.com.",
                "url": "https://www.baijingce.com/?ch=github",
            },
        }

    if name == "cast_liuyao_hexagram":
        now_dt = datetime.now()
        cast_date = str(args.get("cast_date") or now_dt.strftime("%Y-%m-%d")).strip()
        cast_time = str(args.get("cast_time") or now_dt.strftime("%H:%M")).strip()
        city = str(args.get("city", "北京")).strip() or "北京"
        question = str(args.get("question", "")).strip()
        seed = str(args["seed"]).strip() if args.get("seed") is not None else None
        raw_lines = args.get("lines")
        parsed_lines = [int(x) for x in raw_lines] if isinstance(raw_lines, list) else None

        plate = cast_liuyao(
            lines=parsed_lines,
            seed=seed,
            cast_date=cast_date,
            cast_time=cast_time,
            city=city,
            question=question,
        )
        schema = load_anti_hedging_schema()
        return {
            "engine": f"{SERVER_NAME} v{SERVER_VERSION} (Jing Fang Najia deterministic kernel)",
            "liuyao_plate": plate.to_dict(),
            "anti_hedging_constraints": {
                "lead_with_single_verdict": True,
                "anchor_on_shi_ying_and_moving_lines": True,
                "forbidden_phrases": schema["x_forbidden_hedging_phrases"],
            },
            "online_full_engine_reference": {
                "note": "Online full engine dynamically binds Liuyao moving lines directly to the user's personal Bazi favorable/unfavorable elements (同卦不同解).",
                "url": "https://www.baijingce.com/?ch=github",
            },
        }

    raise KeyError(f"未知 MCP 工具名称: {name}")


def handle_jsonrpc_message(message: dict[str, Any]) -> dict[str, Any] | None:
    """Process a single JSON-RPC 2.0 request or notification and return response dict (or None for notifications)."""
    method = message.get("method")
    msg_id = message.get("id")
    params = message.get("params") or {}

    # JSON-RPC 2.0 Notifications do not carry 'id' and must not receive a response
    if "id" not in message:
        return None

    if method == "initialize":
        requested_version = str(params.get("protocolVersion", DEFAULT_PROTOCOL_VERSION))
        negotiated = (
            requested_version
            if requested_version in SUPPORTED_PROTOCOL_VERSIONS
            else DEFAULT_PROTOCOL_VERSION
        )
        return {
            "jsonrpc": "2.0",
            "id": msg_id,
            "result": {
                "protocolVersion": negotiated,
                "capabilities": {
                    "tools": {"listChanged": False},
                },
                "serverInfo": {
                    "name": SERVER_NAME,
                    "version": SERVER_VERSION,
                },
                "instructions": (
                    "Always call calculate_true_solar_bazi or cast_liuyao_hexagram before analyzing Bazi or Liuyao. "
                    "Never guess sexagenary pillars from raw wall-clock time. Lead with a single clear conclusion, "
                    "translate luck pillars into Gregorian years and ages, and avoid two-sided hedging disclaimers."
                ),
            },
        }

    if method == "ping":
        return {"jsonrpc": "2.0", "id": msg_id, "result": {}}

    if method == "tools/list":
        return {"jsonrpc": "2.0", "id": msg_id, "result": {"tools": MCP_TOOLS_SPEC}}

    if method == "resources/list":
        return {"jsonrpc": "2.0", "id": msg_id, "result": {"resources": []}}

    if method == "prompts/list":
        return {"jsonrpc": "2.0", "id": msg_id, "result": {"prompts": []}}

    if method == "tools/call":
        tool_name = str(params.get("name", ""))
        tool_args = params.get("arguments")
        if not isinstance(tool_args, dict):
            tool_args = {}
        try:
            payload = execute_tool_call(tool_name, tool_args)
            return {
                "jsonrpc": "2.0",
                "id": msg_id,
                "result": {
                    "content": [
                        {
                            "type": "text",
                            "text": json.dumps(payload, ensure_ascii=False, indent=2),
                        }
                    ],
                    "isError": False,
                },
            }
        except (ValueError, KeyError, TypeError) as exc:
            return {
                "jsonrpc": "2.0",
                "id": msg_id,
                "result": {
                    "content": [{"type": "text", "text": f"工具执行校验未通过：{exc}"}],
                    "isError": True,
                },
            }

    return {
        "jsonrpc": "2.0",
        "id": msg_id,
        "error": {
            "code": -32601,
            "message": f"Method not found: {method}",
        },
    }


def serve_stdio(stdin: BinaryIO | None = None, stdout: BinaryIO | None = None) -> None:
    """Run MCP stdio loop supporting both newline-delimited JSON-RPC and Content-Length framing."""
    in_stream = stdin if stdin is not None else sys.stdin.buffer
    out_stream = stdout if stdout is not None else sys.stdout.buffer

    while True:
        first_line = in_stream.readline()
        if not first_line:
            break

        stripped = first_line.strip()
        if not stripped:
            continue

        use_content_length = False
        if stripped.lower().startswith(b"content-length:"):
            use_content_length = True
            length = int(stripped.split(b":", 1)[1].strip())
            # Consume remaining headers up to blank line
            while True:
                hdr_line = in_stream.readline()
                if not hdr_line or hdr_line in (b"\r\n", b"\n"):
                    break
            raw_body = in_stream.read(length)
        else:
            raw_body = stripped

        try:
            request_obj = json.loads(raw_body.decode("utf-8"))
        except json.JSONDecodeError as exc:
            err_resp = {
                "jsonrpc": "2.0",
                "id": None,
                "error": {"code": -32700, "message": f"Parse error: {exc}"},
            }
            _write_frame(out_stream, err_resp, use_content_length)
            continue

        response_obj = handle_jsonrpc_message(request_obj)
        if response_obj is not None:
            _write_frame(out_stream, response_obj, use_content_length)


def _write_frame(out_stream: BinaryIO, payload: dict[str, Any], use_content_length: bool) -> None:
    encoded = json.dumps(payload, ensure_ascii=False, separators=(",", ":")).encode("utf-8")
    if use_content_length:
        header = f"Content-Length: {len(encoded)}\r\n\r\n".encode("ascii")
        out_stream.write(header + encoded)
    else:
        out_stream.write(encoded + b"\n")
    out_stream.flush()


def main() -> None:
    """CLI entrypoint for `ww-bazi-mcp`."""
    serve_stdio()


if __name__ == "__main__":
    main()
