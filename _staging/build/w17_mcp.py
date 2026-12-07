# W17 MCP client. Streamable HTTP against the in-editor MCP server on :8000.
# Usage as a library:
#   from w17_mcp import MCP
#   m = MCP(); m.connect()
#   m.toolsets()
#   m.call("ActorTools", "get_selected_actors", {})
# Session id is per-connection and dies with the editor -- reconnect after a relaunch.
import json, urllib.request, urllib.error

URL = "http://127.0.0.1:8000/mcp"
HDR = {"Accept": "application/json, text/event-stream", "Content-Type": "application/json"}


class MCP:
    def __init__(self):
        self.sid = None
        self._id = 0

    def _post(self, body, extra_headers=None):
        h = dict(HDR)
        if self.sid:
            h["Mcp-Session-Id"] = self.sid
        if extra_headers:
            h.update(extra_headers)
        req = urllib.request.Request(URL, data=json.dumps(body).encode("utf-8"),
                                     headers=h, method="POST")
        # loopback only: never let a proxy eat it
        opener = urllib.request.build_opener(urllib.request.ProxyHandler({}))
        with opener.open(req, timeout=180) as r:
            raw = r.read().decode("utf-8", "replace")
            hdrs = r.headers
        return raw, hdrs

    @staticmethod
    def _payload(raw):
        """The server may answer as application/json or as SSE. Handle both."""
        raw = raw.strip()
        if raw.startswith("{") or raw.startswith("["):
            return json.loads(raw)
        for line in raw.splitlines():
            if line.startswith("data:"):
                chunk = line[5:].strip()
                if chunk:
                    return json.loads(chunk)
        return {"_raw": raw[:2000]}

    def _rpc(self, method, params=None, notify=False):
        self._id += 1
        body = {"jsonrpc": "2.0", "id": self._id, "method": method}
        if params is not None:
            body["params"] = params
        if notify:
            body = {"jsonrpc": "2.0", "method": method}
            if params is not None:
                body["params"] = params
        raw, hdrs = self._post(body)
        if not self.sid:
            s = hdrs.get("Mcp-Session-Id") or hdrs.get("mcp-session-id")
            if isinstance(s, list):
                s = s[0]
            if s:
                self.sid = s
        return None if notify else self._payload(raw)

    def connect(self):
        self._rpc("initialize", {
            "protocolVersion": "2024-11-05", "capabilities": {},
            "clientInfo": {"name": "w17", "version": "1"}})
        self._rpc("notifications/initialized", notify=True)
        return self.sid

    def toolsets(self):
        r = self._rpc("tools/call", {"name": "list_toolsets", "arguments": {}})
        return r

    def describe(self, toolset):
        return self._rpc("tools/call", {"name": "describe_toolset",
                                        "arguments": {"toolset_name": toolset}})

    def call(self, toolset, tool, args=None):
        a = {"toolset_name": toolset, "tool_name": tool, "arguments": args or {}}
        return self._rpc("tools/call", {"name": "call_tool", "arguments": a})


if __name__ == "__main__":
    import sys
    m = MCP(); m.connect()
    ts = m.toolsets()
    txt = json.dumps(ts)
    print(txt[:200])
    # flatten whatever shape comes back into a name list
    def names(o, acc):
        if isinstance(o, dict):
            if "name" in o and isinstance(o.get("name"), str):
                acc.append(o["name"])
            for v in o.values():
                names(v, acc)
        elif isinstance(o, list):
            for v in o:
                names(v, acc)
        return acc
    ns = names(ts, [])
    print("TOOLSET/TOOL NAMES (%d):" % len(ns))
    for n in sorted(set(ns)):
        print("  ", n)