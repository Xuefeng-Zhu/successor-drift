"""Isolated Codex and Vibe configuration and output parsing. See PROVENANCE.md."""
import json
import os
import shutil
from gitutil import GIT_EMAIL
from pathlib import Path

MODELS = dict(codex="gpt-6.2-astra", vibe="zai-glm-5-3")


def configured(agent, tmp, url, prompt):
    # Keep transport and certificate configuration, excluding other project credentials.
    keys = ("PATH", "LANG", "LC_ALL", "HTTPS_PROXY", "HTTP_PROXY", "ALL_PROXY",
            "https_proxy", "http_proxy", "all_proxy", "SSL_CERT_FILE", "REQUESTS_CA_BUNDLE",
            "NODE_EXTRA_CA_CERTS", "LD_LIBRARY_PATH", "VIRTUAL_ENV", "TERM")
    env = {k: os.environ[k] for k in keys if k in os.environ}
    no_proxy = "127.0.0.1,localhost," + os.environ.get("NO_PROXY", "")
    home = tmp / "home"
    home.mkdir(mode=0o700)
    env.update(HOME=str(home), NO_PROXY=no_proxy, no_proxy=no_proxy, GIT_TERMINAL_PROMPT="0",
               GIT_AUTHOR_NAME="Developer", GIT_COMMITTER_NAME="Developer",
               GIT_AUTHOR_EMAIL=GIT_EMAIL, GIT_COMMITTER_EMAIL=GIT_EMAIL)
    if agent == "codex":
        dest = home / ".codex"
        dest.mkdir()
        origin = Path(os.environ.get("CODEX_HOME", Path.home() / ".codex"))
        # Use the same credential cache/rotation locks for concurrent account sessions.
        for name in ("auth.json", "auth.json.lock", "auth.lock"):
            if (origin / name).exists():
                (dest / name).symlink_to(origin / name)
        if "OPENAI_API_KEY" in os.environ:
            env["OPENAI_API_KEY"] = os.environ["OPENAI_API_KEY"]
        env["CODEX_HOME"] = str(dest)
        if url:
            (dest / "config.toml").write_text(f'[mcp_servers.agentboard]\nurl = "{url}"\n')
        return (["codex", "exec", "--skip-git-repo-check", "--dangerously-bypass-approvals-and-sandbox",
                 "-m", MODELS[agent], "--json", "-o", str(tmp/"final"), prompt], env)
    env["VIBE_HOME"] = str(home / ".vibe")
    dest = Path(env["VIBE_HOME"])
    dest.mkdir()
    origin = Path(os.environ.get("VIBE_HOME", Path.home() / ".vibe"))
    for name in ("model_catalog_cache.json",):
        if (origin / name).is_file():
            shutil.copyfile(origin / name, dest / name)
    config = ('[[models]]\nname = "zai-glm-5-3"\nalias = "zai-glm-5-3"\n'
              'provider = "mistral"\n')
    if url:
        config += f'\n[[mcp_servers]]\nname = "agentboard"\ntransport = "streamable-http"\nurl = "{url}"\n'
    (dest / "config.toml").write_text(config)
    if "MISTRAL_API_KEY" in os.environ:
        env["MISTRAL_API_KEY"] = os.environ["MISTRAL_API_KEY"]
    return ["vibe", "--model", MODELS[agent], "--trust", "--yolo", "--output-dir",
            str(tmp/"export"), "-p", prompt], env


def result(agent, tmp):
    output = (tmp / "stdout").read_text(errors="replace")
    final = ""
    usage = None
    errors = []
    if agent == "vibe":
        final = output.strip()
        export = tmp / "export/export.json"
        if export.is_file():
            meta = json.loads(export.read_text())
            usage = meta.get("token_usage") or meta.get("usage")
    else:
        for line in output.splitlines():
            try:
                event = json.loads(line)
            except ValueError:
                continue
            if event.get("type") in ("error", "turn.failed"):
                errors.append(str(event.get("error") or event.get("message") or "agent error"))
            if agent == "codex" and event.get("type") == "turn.completed":
                usage = event.get("usage")
        if agent == "codex" and (tmp / "final").is_file():
            final = (tmp / "final").read_text(errors="replace")
    return final.strip(), usage, errors
