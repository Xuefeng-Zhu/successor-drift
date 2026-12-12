"""Local Git calls and atomic checkpoint writes."""
import json
import os
import subprocess
import tempfile

GIT_EMAIL = "dev@example.test"


def git(repo, *args, env=None):
    return subprocess.check_output(["git", "-C", repo, *args], env=env)


def save(path, row):
    with tempfile.NamedTemporaryFile("w", dir=path.parent, delete=False) as out:
        temporary = out.name
        try:
            json.dump(row, out, indent=2, ensure_ascii=False)
            out.write("\n")
            out.close()
            os.replace(temporary, path)
        finally:
            if os.path.exists(temporary):
                os.unlink(temporary)
