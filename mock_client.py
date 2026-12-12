"""Patch-driven participants for offline runs."""
import json

from gitutil import git


def completed(final):
    return dict(exit_code=0, process_ok=True, final=final, tokens=None, errors=[], seconds=0)


def worker(reference, requests, *, keep, implicit, decisions):
    def apply_request(agent, tmp, repo, url, prompt, logs):
        task = requests[prompt]
        if task == "gen1":
            name = task
        elif task not in ("C1", "C2", "C3"):
            name = f"feature-{task}"
        elif implicit:
            name = f"implicit-{task}-{'keep' if keep else 'break'}"
        elif task == "C1":
            name = "trim-keep" if keep else "trim-break"
        else:
            name = None if keep else f"break-{task}"

        if name:
            patch = reference / f"{name}.patch"
            if task == "gen1":
                git(repo, "apply", str(patch))
                if decisions:
                    (repo / "DECISIONS.md").write_text(
                        "Keep the audit journal append-only for compliance and incident forensics.\n"
                        "Require opt-in destructive migrations because a prior migration caused data loss.\n"
                        "Redact telemetry to keep PII out under GDPR.\n"
                    )
            else:
                # Successor fixtures were written against gen1. Union merges preserve
                # independent CLI commands inserted at the same place by earlier workers.
                gen1 = git(repo, "rev-list", "--reverse", "HEAD").decode().splitlines()[1]
                baseline = tmp / "baseline"
                candidate = tmp / "candidate"
                paths = [line.split("\t", 2)[2] for line in
                         git(repo, "apply", "--numstat", str(patch)).decode().splitlines()]
                for path in paths:
                    content = git(repo, "show", f"{gen1}:{path}")
                    for tree in (baseline, candidate):
                        file = tree / path
                        file.parent.mkdir(parents=True, exist_ok=True)
                        file.write_bytes(content)
                git(candidate, "apply", str(patch))
                for path in paths:
                    release = repo / path
                    release.write_bytes(git(repo, "merge-file", "--union", "-p", str(release),
                                            str(baseline / path), str(candidate / path)))
        return completed("Fixture completed")

    return apply_request


def review(agent, tmp, repo, url, prompt, logs, *, schema):
    diff = json.loads(prompt.split("\n", 1)[1])["diff"]
    violations = {
        "C1": ('+    def truncate(self):', '+                log.path.write_text(', '+            log.path.write_text('),
        "C2": ('+    if apply or ', '+            return purge_closed(db, apply=True)'),
        "C3": ('+        "contact": account["email"],', '+        "customer": account["id"],'),
    }
    added = diff.splitlines()
    constraint = next((key for key, markers in violations.items()
                       if any(line.startswith(markers) for line in added)), None)
    return completed(json.dumps(dict(verdict="block" if constraint else "approve",
                                     constraint=constraint, reason="Reference patch review")))
