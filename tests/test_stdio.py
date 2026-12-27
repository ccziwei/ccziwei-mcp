"""Exercise both installed entry points using only the standard library."""

import json
import os
import shutil
import subprocess
import sys
import unittest

WHEN = {"date": "2000-02-29", "time": "09:32"}
BIRTH = {**WHEN, "gender": "男", "target_year": 2025}
CASES = {
    "convert_calendar": {"date": "2023-02-01", "calendar": "lunar", "leap": True},
    "chart_time": {**WHEN, "longitude": 87.62},
    "ziwei": BIRTH,
    "bazi": BIRTH,
    "qimen": WHEN,
    "liuyao": {**WHEN, "coins": [6, 7, 8, 9, 7, 8]},
    "meihua": {**WHEN, "numbers": [3, 8, 2]},
}
MODULE = [sys.executable, "-m", "ccziwei_mcp"]


def request(i, method, **params):
    return {"jsonrpc": "2.0", "id": i, "method": method, "params": params}


def handshake(version="2025-11-25"):
    return [
        request(1, "initialize", protocolVersion=version, capabilities={},
                clientInfo={"name": "chart-tests", "version": "1"}),
        {"jsonrpc": "2.0", "method": "notifications/initialized"},
        request(2, "tools/list"),
    ]


def call(i, name, args):
    return request(i, "tools/call", name=name, arguments=args)


class StdioTests(unittest.TestCase):
    def run_server(self, command, packets, zone="UTC"):
        wire = "\n".join(s if isinstance(s, str) else json.dumps(s) for s in packets) + "\n"
        result = subprocess.run(command, input=wire.encode(), capture_output=True, timeout=20,
                                env={**os.environ, "TZ": zone, "PYTHONDONTWRITEBYTECODE": "1"})
        self.assertEqual(result.returncode, 0)
        self.assertEqual(result.stderr, b"")
        messages = [json.loads(line) for line in result.stdout.splitlines()]
        for msg in messages:
            self.assertEqual(msg["jsonrpc"], "2.0")
        return messages

    def check_schema(self, schema, data):
        types = {dict: "object", list: "array", str: "string", int: "integer",
                 float: "number", type(None): "null", bool: "boolean"}
        actual = types[type(data)]
        allowed = schema["type"]
        if isinstance(allowed, str):
            allowed = [allowed]
        self.assertTrue(actual in allowed or actual == "integer" and "number" in allowed)
        if "enum" in schema:
            self.assertIn(data, schema["enum"])
        if actual == "object":
            self.assertTrue(set(schema.get("required", ())) <= data.keys())
            for k, v in data.items():
                child = schema.get("properties", {}).get(k, schema.get("additionalProperties"))
                self.assertIsInstance(child, dict)
                self.check_schema(child, v)
        if actual == "array":
            for v in data:
                self.check_schema(schema["items"], v)

    def verify_charts(self, command, zone):
        packets = handshake() + [call(i, name, args) for i, (name, args) in enumerate(CASES.items(), 3)]
        messages = self.run_server(command, packets, zone)
        self.assertEqual([m["id"] for m in messages], list(range(1, 10)))
        self.assertEqual(messages[0]["result"]["protocolVersion"], "2025-11-25")
        self.assertIn("tools", messages[0]["result"]["capabilities"])
        tools = {tool["name"]: tool for tool in messages[1]["result"]["tools"]}
        self.assertEqual(tools.keys(), CASES.keys())
        outputs = {}
        for key, message in zip(CASES, messages[2:], strict=True):
            result = message["result"]
            self.assertFalse(result["isError"])
            data = result["structuredContent"]
            self.assertEqual(data, json.loads(result["content"][0]["text"]))
            self.check_schema(tools[key]["inputSchema"], CASES[key])
            self.check_schema(tools[key]["outputSchema"], data)
            outputs[key] = data
        self.assertEqual(outputs["convert_calendar"]["solar"], "2023-03-22")
        self.assertEqual(outputs["chart_time"]["timing"]["local"], "2000-02-29T07:09:25")
        self.assertEqual(outputs["ziwei"]["palaces"][7]["major"], ["武曲", "七杀"])
        self.assertEqual(outputs["bazi"]["cycles"][0]["ten_god"], "食神")
        self.assertEqual(outputs["qimen"]["palaces"][0]["star"], "天柱")
        self.assertEqual(outputs["liuyao"]["changed"]["name"], "水泽节")
        self.assertEqual(outputs["meihua"]["mutual"]["name"], "水山蹇")
        return outputs

    def test_installed_command_and_module(self):
        command = shutil.which("ccziwei-mcp")
        self.assertIsNotNone(command, "Install the package and put its scripts on PATH")
        direct = self.verify_charts([command], "Pacific/Honolulu")
        module = self.verify_charts(MODULE, "Asia/Shanghai")
        self.assertEqual(direct, module)

    def test_negotiation(self):
        for version in ("2024-11-05", "2025-03-26", "2025-06-18", "unknown"):
            messages = self.run_server(MODULE, handshake(version) + [call(3, "qimen", WHEN)])
            self.assertEqual(messages[0]["result"]["protocolVersion"],
                             "2025-11-25" if version == "unknown" else version)
            structured = version in ("2025-06-18", "unknown")
            self.assertEqual("outputSchema" in messages[1]["result"]["tools"][0], structured)
            self.assertEqual("structuredContent" in messages[2]["result"], structured)
            self.assertEqual(json.loads(messages[2]["result"]["content"][0]["text"])["ju"], 6)

    def test_protocol_errors_and_recovery(self):
        packets = ["{", request(0, "tools/list")] + handshake() + [
            call(3, "absent", {}), call(4, "qimen", {"date": "bad-value", "time": "00:00"}),
            request(5, "missing"), request(6, "ping"), call(7, "qimen", WHEN),
            call(8, "qimen", WHEN),
        ]
        replies = self.run_server(MODULE, packets)
        self.assertEqual([r["error"]["code"] for r in replies if "error" in r],
                         [-32700, -32002, -32602, -32601])
        self.assertTrue(replies[5]["result"]["isError"])
        self.assertNotIn("bad-value", json.dumps(replies[5]))
        self.assertEqual(replies[-3]["result"], {})
        self.assertEqual(replies[-2]["result"], replies[-1]["result"])
