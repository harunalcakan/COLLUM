"""Application identity, kept separate from the unchanged geometry algorithms."""
from functools import lru_cache
from pathlib import Path
import json, re, subprocess, sys

APP_VERSION = "1.0.0"
APP_LABEL = "COLLUM " + APP_VERSION
DISPLAY_LABEL = "COLLUM v" + ".".join(APP_VERSION.split(".")[:2])
GENERAL_ENGINE = "1.0-rc6"
GRAPHSENE_ENGINE = "1.0-rc10"

@lru_cache(maxsize=1)
def source_identity():
    root = Path(__file__).resolve().parent
    if getattr(sys, "frozen", False):
        try:
            data = json.loads((root / "collum_build_identity.json").read_text(encoding="utf-8"))
            if data["application_version"] == APP_VERSION and re.fullmatch(r"[0-9a-f]{40}", data["source_commit"]):
                return data["source_commit"], "embedded_clean_build"
        except (OSError, ValueError, KeyError, TypeError):
            pass
        return None, "unavailable"
    if (root.parent / ".git").exists():
        try:
            kw = dict(cwd=root.parent, text=True, stderr=subprocess.DEVNULL, timeout=5)
            commit = subprocess.check_output(["git", "rev-parse", "HEAD"], **kw).strip()
            dirty = subprocess.check_output(["git", "status", "--porcelain"], **kw)
            if not dirty and re.fullmatch(r"[0-9a-f]{40}", commit):
                return commit, "clean_checkout_at_first_use"
            return None, "modified_checkout"
        except (OSError, subprocess.SubprocessError):
            pass
    # PEP 610 install metadata records the source commit for Git-based pip installs.
    # It is installation provenance, not a new integrity check.
    try:
        from importlib.metadata import distribution
        dist = distribution("collum")
        if Path(dist.locate_file("collum/version_info.py")).resolve() == Path(__file__).resolve():
            direct = json.loads(dist.read_text("direct_url.json") or "{}")
            commit = direct.get("vcs_info", {}).get("commit_id")
            if (dist.version == APP_VERSION and isinstance(commit, str)
                    and re.fullmatch(r"[0-9a-f]{40}", commit)):
                return commit, "git_install_metadata"
    except (OSError, ValueError, TypeError, ImportError, KeyError):
        pass
    return None, "unavailable"

def provenance(engine=None):
    commit, status = source_identity()
    result = dict(software=APP_LABEL, application_version=APP_VERSION,
                  source_commit=commit, source_commit_status=status)
    if engine is not None:
        result["geometry_engine_version"] = engine
    return result
