"""Gives one task to another model over the Agent Client Protocol, using the subscription already signed in on this computer. No keys pass through here.

    acp.py TASK.md OUTDIR MODEL AGENT-COMMAND...      for example:  acp.py t.md out MODEL-ID agy acp

The helper may read and write files in OUTDIR. Commands, and anything outside OUTDIR, are refused.
Put --web before TASK.md to let it search and read the web."""
import json, os, queue, subprocess, sys, threading, time

WEB = "--web" in sys.argv[:5]      # research tasks only; writing and checking tasks work from the task file alone
if WEB:
    sys.argv.remove("--web")
if len(sys.argv) < 5:
    sys.exit(__doc__)
task, out, model, agent = os.path.abspath(sys.argv[1]), os.path.realpath(sys.argv[2]), sys.argv[3], sys.argv[4:]
os.makedirs(out, exist_ok=True)
KEEP = ("HOME", "PATH", "USER", "LANG", "CODEX_PATH", "XDG_RUNTIME_DIR", "DBUS_SESSION_BUS_ADDRESS")
proc = subprocess.Popen(agent, stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=open(out + "/_stderr.log", "w"), text=True, cwd=out, env={k: v for k, v in os.environ.items() if k in KEEP})
waiting, seen, said, count = {}, {}, [], 0


def send(m):
    proc.stdin.write(json.dumps(dict(jsonrpc="2.0", **m)) + "\n")
    proc.stdin.flush()


def call(method, params, limit=1800):
    global count
    count += 1
    q = waiting[count] = queue.Queue()
    send(dict(id=count, method=method, params=params))
    r = q.get(timeout=limit)
    if "error" in r:
        raise RuntimeError(f"{method}: {json.dumps(r['error'])[:400]}")
    return r["result"]


def inside(path):
    return os.path.realpath(os.path.join(out, path)).startswith(out + os.sep)


def allowed(tool):
    """Reading the web is fine; files only inside the work folder; everything else is refused."""
    tool = {**seen.get(tool.get("toolCallId"), {}), **{k: v for k, v in tool.items() if v}}
    paths = [x["path"] for x in tool.get("locations") or []] + [x["path"] for x in tool.get("content") or [] if x.get("type") == "diff"]
    if tool.get("kind") in ("fetch", "search", "think"):
        return WEB and all(map(inside, paths))
    return tool.get("kind") in ("read", "edit") and bool(paths) and all(map(inside, paths))


def answer(m):
    a, me = m.get("params", {}), m.get("method")
    if me == "session/update":
        u = a["update"]
        if u.get("toolCallId"):
            seen[u["toolCallId"]] = {**seen.get(u["toolCallId"], {}), **{k: v for k, v in u.items() if v}}
        if u.get("sessionUpdate") == "agent_message_chunk":
            said.append(u["content"].get("text", ""))
    elif me == "session/request_permission":
        want = "allow_once" if allowed(a.get("toolCall", {})) else "reject_once"
        pick = next((x["optionId"] for x in a["options"] if x["kind"] == want), None)
        send(dict(id=m["id"], result=dict(outcome=dict(outcome="selected", optionId=pick) if pick else dict(outcome="cancelled"))))
    elif me in ("fs/read_text_file", "fs/write_text_file"):
        if not inside(a["path"]):
            return send(dict(id=m["id"], error=dict(code=-32000, message="outside the work folder")))
        if me.endswith("write_text_file"):
            with open(os.path.join(out, a["path"]), "w", encoding="utf-8") as f:
                f.write(a["content"])
            send(dict(id=m["id"], result={}))
        else:
            send(dict(id=m["id"], result=dict(content=open(os.path.join(out, a["path"]), encoding="utf-8").read())))
    elif "id" in m:
        send(dict(id=m["id"], error=dict(code=-32601, message="not supported")))


def reader():
    for line in proc.stdout:
        try:
            m = json.loads(line)
        except ValueError:
            continue
        if m.get("method") is None:
            waiting.get(m.get("id"), queue.Queue()).put(m)
        else:
            answer(m)


threading.Thread(target=reader, daemon=True).start()
start = time.time()
try:
    call("initialize", dict(protocolVersion=1, clientCapabilities=dict(fs=dict(readTextFile=True, writeTextFile=True), terminal=False)), 60)
    s = call("session/new", dict(cwd=out, mcpServers=[]), 90)
    ids = [x["modelId"] for x in (s.get("models") or {}).get("availableModels", [])]
    options = [(o["id"], [v.get("value") for v in o.get("options", []) if isinstance(v, dict)]) for o in s.get("configOptions") or []]
    if model in ids:
        call("session/set_model", dict(sessionId=s["sessionId"], modelId=model), 60)
    elif any(model in v for _, v in options):
        call("session/set_config_option", dict(sessionId=s["sessionId"], configId=next(k for k, v in options if model in v), value=model), 60)
    else:
        sys.exit("That model is not offered; nothing was sent. Offered: " + ", ".join(ids[:40]))
    r = call("session/prompt", dict(sessionId=s["sessionId"], prompt=[dict(type="text", text=open(task, encoding="utf-8").read())]), 3000)
    print(r.get("stopReason"), f"{time.time() - start:.0f}s")
finally:
    open(out + "/_answer.md", "w", encoding="utf-8").write("".join(said))
    proc.terminate()
