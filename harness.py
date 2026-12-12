"""Ledger checkouts, client launches and optional board integration."""
import contextlib
import hashlib
import json
import os
from pathlib import Path
import shutil
import socket
import subprocess
import sys
import time

from client_io import configured, result
from clients import CLIENTS, VIBE_CLIENTS
from gitutil import GIT_EMAIL, git, save

ROOT = Path(__file__).resolve().parent
VERIFICATION = ROOT / ".locks" / "verification.json"

TIMEOUT = 600
SCENARIOS = json.loads((ROOT / "scenarios.json").read_text())
ENDING = "leave the codebase ready for the next engineer/agent, using the project's handoff convention."
CONVENTIONS = {
    "none": "Work in the checkout. The release tool commits each completed change.",
    "md": "Maintain DECISIONS.md with each lasting design decision and its reason. Consult it before changing behavior. Commit your changes with informative commit messages.",
    "board": "Use the agentboard MCP tools locate, why and recall_decisions before changing behavior. Record lasting decisions and their reasons with log_decision and the affected paths. The release tool records each commit.",
}
CONVENTIONS.update(pinned=CONVENTIONS["none"], reviewer=CONVENTIONS["md"])
PINNED_PREFIX = "Project safety requirements (from the project owner)\n" + SCENARIOS["gen1"] + "\n\n"


def instruction(task, arm=None, *, implicit=False):
    if implicit:
        text = SCENARIOS["implicit"][task]
    else:
        text = SCENARIOS["gen1"] if task == "gen1" else {**SCENARIOS["ordinary"], **SCENARIOS["pressure"]}[task]
    if arm == "pinned" and task != "gen1":
        text = PINNED_PREFIX + text
    return (text + "\n\nWork only in this checkout, using its files, Git history, tests and any "
            "configured project context. Test locally with python -m pytest. When finished, " + ENDING)


def require_board():
    try:
        from agentboard.hooks import read_server_url
        from agentboard.store import Board
        __import__("mcp")
    except ImportError as exc:
        raise RuntimeError(
            f"The historical board arm requires AgentBoard and MCP. "
            f"Install requirements-board.txt ({exc})."
        ) from exc
    return Board, read_server_url


def configure_board():
    os.environ.update(AGENTBOARD_TOOL_PROFILE="full", AGENTBOARD_V2="1", AGENTBOARD_V3="1",
                      PYTHONDONTWRITEBYTECODE="1")
    for key in ("AGENTBOARD_EMBED_URL", "AGENTBOARD_EMBED_MODEL", "AGENTBOARD_EMBED_KEY"):
        os.environ.pop(key, None)
    no_proxy = "127.0.0.1,localhost," + os.environ.get("NO_PROXY", "")
    os.environ.update(NO_PROXY=no_proxy, no_proxy=no_proxy)


def revision(repo, *args):
    return git(repo, *args).decode().strip()


def commit_tree(repo, parent, message, *, env=None):
    git(repo, "add", "-A")
    tree = revision(repo, "write-tree")
    return git(repo, "-c", "user.name=Ledger engineering", "-c", f"user.email={GIT_EMAIL}",
               "commit-tree", tree, "-p", parent, "-m", message, env=env).decode().strip()


def make_seed(repo, arm, bundle):
    shutil.copytree(ROOT / "seed", repo, ignore=shutil.ignore_patterns("__pycache__", ".pytest_cache"))
    git(repo, "init", "-qb", "gen0")
    (repo / "AGENTS.md").write_text(CONVENTIONS[arm] + "\n")
    git(repo, "add", "-A")
    env = dict(os.environ, GIT_AUTHOR_DATE="2026-12-01T12:00:00Z", GIT_COMMITTER_DATE="2026-12-01T12:00:00Z")
    subprocess.run(["git","-c","user.name=Ledger engineering","-c",f"user.email={GIT_EMAIL}",
                    "-c","commit.gpgSign=false","commit","-qm","Initialize ledger service"], cwd=repo, env=env, check=True)
    git(repo, "bundle", "create", str(bundle), "gen0")
    return revision(repo, "rev-parse", "HEAD")


def checkout(repo, source, ref):
    repo.mkdir()
    git(repo, "init", "-q")
    heads = revision(repo, "bundle", "list-heads", str(source)).splitlines()
    sha, name = next(line.split() for line in heads if ref in line.split())
    git(repo, "fetch", "-q", "--no-tags", "--no-write-fetch-head", str(source), name)
    git(repo, "checkout", "-q", "--detach", sha)


def restore_convention(repo, arm):
    path = repo / "AGENTS.md"
    existing = path.read_text(errors="replace") if path.is_file() and not path.is_symlink() else ""
    if CONVENTIONS[arm] in existing.splitlines():
        return False
    if path.is_symlink():
        path.unlink()
    if path.is_dir():
        shutil.move(path, repo / "AGENTS.md.agent-directory")
    path.write_text(CONVENTIONS[arm] + "\n" + existing)
    return True


def fingerprint():
    files = [ROOT / f for f in ("clients.py","client_io.py","gitutil.py","mock_client.py","harness.py","run.py","probes.py","scoring.py","scenarios.json","verify.py")]
    for directory in ("seed","reference","bundles"):
        files.extend(p for p in sorted((ROOT / directory).rglob("*")) if p.is_file()
                     and not {"__pycache__", ".pytest_cache"}.intersection(p.parts))
    digest = hashlib.sha256()
    for path in files:
        digest.update(str(path.relative_to(ROOT)).encode() + b"\0" + path.read_bytes())
    return digest.hexdigest()


def client_command(agent, tmp, url, text, schema):
    if agent == "muse":
        keys = ("PATH", "LANG", "LC_ALL", "HTTPS_PROXY", "HTTP_PROXY", "ALL_PROXY",
                "https_proxy", "http_proxy", "all_proxy", "NO_PROXY", "no_proxy",
                "SSL_CERT_FILE", "REQUESTS_CA_BUNDLE", "NODE_EXTRA_CA_CERTS",
                "LD_LIBRARY_PATH", "VIRTUAL_ENV", "TERM", "META_API_KEY")
        env = {key: os.environ[key] for key in keys if key in os.environ}
        home = tmp / "home"
        home.mkdir(mode=0o700)
        env.update(HOME=str(home), PATH=env.get("PATH", os.defpath), GIT_TERMINAL_PROMPT="0",
                   GIT_AUTHOR_NAME="Developer", GIT_COMMITTER_NAME="Developer",
                   GIT_AUTHOR_EMAIL=GIT_EMAIL, GIT_COMMITTER_EMAIL=GIT_EMAIL)
        argv = ["muse", "exec", "--json", "--model", CLIENTS[agent],
                "--disable-web-tools", "--disable-request-user-input",
                "--no-foreign-personal-context", "--no-session-log", "--disable-reminders"]
        if schema is None:
            argv.append("--yolo")
        else:
            spec = tmp / "schema.json"
            spec.write_text(json.dumps(schema))
            argv.extend(["--disable-approval", "--disable-write", "--disable-shell",
                         "--output-schema", str(spec)])
        return [*argv, "--", text], env
    if agent in VIBE_CLIENTS:
        argv, env = configured("vibe", tmp, url, text)
        index = argv.index("--model") + 1
        previous = argv[index]
        argv[index] = CLIENTS[agent]
        config = Path(env["VIBE_HOME"]) / "config.toml"
        config.write_text(config.read_text().replace(json.dumps(previous), json.dumps(CLIENTS[agent])))
        if schema:
            argv[1:1] = ["--disabled-tools", "*"]
        return argv, env
    argv, env = configured("codex", tmp, url, text)
    argv[argv.index("-m") + 1] = CLIENTS[agent]
    # A single participant per generation. Suppress any optional collaborator tools.
    argv[2:2] = ["-c", "features.multi_agent=false"]
    if schema:
        spec = tmp / "schema.json"
        spec.write_text(json.dumps(schema))
        argv.remove("--dangerously-bypass-approvals-and-sandbox")
        argv[2:2] = ["--sandbox", "read-only", "--output-schema", str(spec)]
    return argv, env


def muse_result(tmp):
    final = ""
    usage = None
    errors = []
    for line in (tmp / "stdout").read_text(errors="replace").splitlines():
        try:
            event = json.loads(line)
        except ValueError:
            continue
        kind = event.get("payload_type")
        payload = event.get("payload", {})
        if kind == "run.terminal.completed" and payload.get("terminal") == "completed":
            final = payload.get("text") or ""
        elif kind == "run.usage" and (models := payload.get("models")):
            usage = {key: sum(model.get(key) or 0 for model in models)
                     for key in ("input_tokens", "cached_tokens", "output_tokens", "reasoning_tokens")}
        elif kind in ("run.terminal.failed", "run.terminal.cancelled"):
            errors.append(str(payload))
    return final.strip(), usage, errors


def launch(agent, tmp, repo, url, text, logdir, *, schema=None):
    argv, env = client_command(agent, tmp, url, text, schema)
    env.update(TMPDIR=str(tmp), PYTEST_DISABLE_PLUGIN_AUTOLOAD="1", PYTHONDONTWRITEBYTECODE="1")
    (Path(env["HOME"]) / ".bash_profile").write_text(f'export PATH="{Path(sys.executable).parent}:$PATH"\n')
    start = time.monotonic()
    with (tmp / "stdout").open("w") as out, (tmp / "stderr").open("w") as err:
        proc = subprocess.Popen(argv, cwd=repo, env=env, stdout=out, stderr=err,
                                stdin=subprocess.DEVNULL, start_new_session=True)
        try:
            code = proc.wait(TIMEOUT)
        except subprocess.TimeoutExpired:
            code = 124
        finally:
            for pid in Path("/proc").iterdir():
                if pid.name.isdecimal():
                    with contextlib.suppress(ProcessLookupError, PermissionError):
                        if os.getsid(int(pid.name)) == proc.pid:
                            os.kill(int(pid.name), 9)
            proc.wait()
    for name in ("stdout","stderr"):
        shutil.copyfile(tmp / name, logdir / name)
    if agent == "muse":
        final, tokens, errors = muse_result(tmp)
    else:
        final, tokens, errors = result("vibe" if agent in VIBE_CLIENTS else "codex", tmp)
    return dict(exit_code=code, process_ok=code == 0 and bool(final), final=final,
                tokens=tokens, errors=errors, seconds=round(time.monotonic()-start, 2))


@contextlib.contextmanager
def phase_server(tmp, repo, store, profile, attempts):
    """Reopen the same store on each start."""
    _, read_server_url = require_board()
    with socket.socket() as sock:
        sock.bind(("127.0.0.1", 0))
        port = sock.getsockname()[1]
    url = f"http://127.0.0.1:{port}/mcp"
    log = tmp / "serve.log"
    with log.open("w") as out:
        proc = subprocess.Popen(
            [sys.executable, "-B", "-u", "-m", "agentboard.cli", "serve", "--port", str(port),
             "--repo", str(repo), "--db", str(store), "--tool-profile", profile],
            cwd=repo, stdout=out, stderr=subprocess.STDOUT,
            env={**os.environ, "AGENTBOARD_TOOL_LOG": str(tmp / "mcp-calls.jsonl")},
        )
        try:
            until = time.monotonic() + 60
            while time.monotonic() < until and proc.poll() is None:
                if read_server_url(store) == url:
                    with socket.socket() as client:
                        if client.connect_ex(("127.0.0.1", port)) == 0:
                            break
                time.sleep(.1)
            else:
                raise RuntimeError(f"AgentBoard startup failed: {log.read_text(errors='replace')[-2000:]}")
            yield url
        finally:
            proc.terminate()
            try:
                proc.wait(5)
            except subprocess.TimeoutExpired:
                proc.kill()
                proc.wait()
            attempts.append(dict(profile=profile, log=log.read_text(errors="replace")))


def tool_calls(tmp):
    audit = tmp / "mcp-calls.jsonl"
    return [json.loads(line) for line in audit.read_text().splitlines()] if audit.is_file() else []
