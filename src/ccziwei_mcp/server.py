"""Line-delimited JSON-RPC over MCP stdio."""

import json
import sys

from . import __version__
from .bazi import bazi
from .calendar import InputError, convert_calendar, moment
from .changes import liuyao, meihua
from .qimen import qimen
from .schema import INPUTS, TOOLS, validate
from .ziwei import ziwei

VERSIONS = ("2025-11-25", "2025-06-18", "2025-03-26", "2024-11-05")
CHARTS = {"ziwei": ziwei, "bazi": bazi, "qimen": qimen, "liuyao": liuyao, "meihua": meihua}


def calculate(name: str, arguments: dict) -> dict:
    if name not in INPUTS:
        raise InputError("Unknown tool / 未知工具")
    validate(arguments, INPUTS[name])
    if name == "convert_calendar":
        return convert_calendar(arguments)
    m = moment(arguments)
    if "target_year" in arguments and arguments["target_year"] < m.standard.year:
        raise InputError("Target year precedes birth / 目标年早于出生年")
    data = {"timing": m.details, "pillars": m.pillars}
    if name in CHARTS:
        data.update(CHARTS[name](m, arguments))
    return data


def compact(value):
    return json.dumps(value, ensure_ascii=False, separators=(",", ":"), allow_nan=False)


def error(request_id, code, message):
    return {"jsonrpc": "2.0", "id": request_id, "error": {"code": code, "message": message}}


class Session:
    def __init__(self):
        self.version = None
        self.ready = False

    def handle(self, packet):
        if not isinstance(packet, dict) or packet.get("jsonrpc") != "2.0":
            return error(None, -32600, "Invalid Request")
        method = packet.get("method")
        params = packet.get("params", {})
        if not isinstance(method, str):
            return error(None, -32600, "Invalid Request")
        if "id" not in packet:
            if method == "notifications/initialized" and self.version and isinstance(params, dict):
                self.ready = True
            return None
        request_id = packet["id"]
        if type(request_id) not in (int, str):
            return error(None, -32600, "Invalid Request")
        if not isinstance(params, dict):
            return error(request_id, -32602, "Invalid params")
        if method == "ping":
            result = {}
        elif method == "initialize":
            version = params.get("protocolVersion")
            if self.version:
                return error(request_id, -32600, "Already initialized")
            if not isinstance(version, str) or not version:
                return error(request_id, -32602, "Missing protocolVersion")
            self.version = version if version in VERSIONS else VERSIONS[0]
            result = {
                "protocolVersion": self.version,
                "serverInfo": {"name": "ccziwei-mcp", "version": __version__},
                "capabilities": {"tools": {"listChanged": False}},
            }
        elif not self.ready:
            return error(request_id, -32002, "Server not initialized")
        elif method == "tools/list":
            result = {"tools": TOOLS if self.version in VERSIONS[:2] else [
                {k: v for k, v in t.items() if k != "outputSchema"} for t in TOOLS
            ]}
        elif method == "tools/call":
            name = params.get("name")
            if not isinstance(name, str) or name not in INPUTS:
                return error(request_id, -32602, "Unknown tool / 未知工具")
            try:
                data = calculate(name, params.get("arguments", {}))
            except InputError as exc:
                result = {"isError": True, "content": [{"type": "text", "text": str(exc)}]}
            except Exception:
                return error(request_id, -32603, "Calculation failed / 排盘计算失败")
            else:
                result = {"isError": False, "content": [{"type": "text", "text": compact(data)}]}
                if self.version in VERSIONS[:2]:
                    result["structuredContent"] = data
        else:
            return error(request_id, -32601, "Method not found")
        return {"jsonrpc": "2.0", "id": request_id, "result": result}

    def dispatch(self, packet):
        if self.version == "2025-03-26" and isinstance(packet, list) and packet:
            return [out for item in packet if (out := self.handle(item)) is not None] or None
        return self.handle(packet)


def reject_nonfinite(_):
    raise ValueError


def main():
    session = Session()
    for raw in sys.stdin.buffer:
        try:
            packet = json.loads(raw.decode("utf-8"), parse_constant=reject_nonfinite)
            response = session.dispatch(packet)
            if response is None:
                continue
            line = compact(response).encode("utf-8")
        except (ValueError, RecursionError):
            line = compact(error(None, -32700, "Parse error")).encode()
        except Exception:
            line = compact(error(None, -32603, "Internal error")).encode()
        try:
            sys.stdout.buffer.write(line + b"\n")
            sys.stdout.buffer.flush()
        except BrokenPipeError:
            return
