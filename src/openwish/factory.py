"""Bind factory handoffs and externally authorized acceptance to reviewed Git candidates."""

import hashlib
import json
import re
import subprocess

from .repository import git, is_repository
from .storage import WishError

DECISION_REFERENCES = ("policy", "verifier", "evidence", "decision")


def acceptance_errors(record):
    if not isinstance(record, dict) or set(record) != {
        "candidate", "handoff_sha256", "verdict", *DECISION_REFERENCES
    }:
        return ["Factory acceptance needs candidate, handoff_sha256, verdict, policy, verifier, evidence, and decision."]
    errors = []
    for field in DECISION_REFERENCES:
        value = record[field]
        if not isinstance(value, str) or not value.strip() or not value.isprintable():
            errors.append(f"Factory acceptance needs a nonempty, single-line {field} reference.")
    for field, pattern in (("candidate", r"(?:[0-9a-f]{40}|[0-9a-f]{64})"),
                           ("handoff_sha256", r"[0-9a-f]{64}")):
        if not isinstance(record[field], str) or not re.fullmatch(pattern, record[field]):
            errors.append(f"Factory acceptance needs a full hexadecimal {field}.")
    if record["verdict"] != "accept":
        errors.append("Factory acceptance requires an accept verdict.")
    return errors


def candidate_revision(root):
    """Require committed inputs, allowing only OW's disposable change records to differ."""
    if not is_repository(root):
        raise WishError("Factory acceptance requires a Git repository with a committed candidate.")
    try:
        head = git(root, "rev-parse", "--verify", "HEAD^{commit}").decode().strip()
        changes = git(root, "status", "--porcelain", "-z", "--untracked-files=all",
                      "--ignore-submodules=none", "--", ".", ":(exclude,top)openwish/changes")
    except (OSError, subprocess.SubprocessError) as error:
        raise WishError("Cannot inspect the committed factory candidate.") from error
    if changes:
        raise WishError("Factory acceptance requires a clean candidate outside openwish/changes/.")
    return head


def fingerprint(value):
    data = json.dumps(value, sort_keys=True, separators=(",", ":")).encode("utf-8")
    return hashlib.sha256(data).hexdigest()


def handoff_data(key, candidate, review):
    handoff = {
        "format": 1,
        "change": key,
        "candidate": candidate,
        "affected": review["affected"],
        "unaffected": review["unaffected"],
        "checks": review["checks"],
        "review_sha256": fingerprint(review),
    }
    return {**handoff, "handoff_sha256": fingerprint(handoff)}
