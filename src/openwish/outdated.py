"""What a change may have made untrue: memory notes and guide passages related to its diff.

OW calls no model. This lists candidates, and whoever reads them against the diff decides.
"""

from collections import Counter
import math
from pathlib import PurePosixPath
import re
import subprocess

from . import memory
from .budgets import CODE_SUFFIXES
from .repository import git
from .storage import WishError
from .trace import DOC_SUFFIXES, is_check, text_files

PASSAGES = 15
NOTES = 80
MIN_WORDS = 25
LONG_WORDS = 150
OPENING_WORDS = 50
# Dated records and history say what was true then, so a later change does not make them untrue.
RECORD = re.compile(r"(^|/)(archive[sd]?|changelog|history|releases?|evidence|proposals?)([./-]|$)|\d{4}-\d{2}-\d{2}", re.IGNORECASE)
ENTRY = {"README", "AGENTS", "CLAUDE", "CONTRIBUTING"}
GENERATED = {"generated", "vendor", "dist", "build"}
COMMON = frozenset("the and for that with this from are not its has was one can when which each than then they their only "
                   "into also have will const return import string number type export function true false null undefined "
                   "await async class def self none".split())


def words(text):
    """Comparable word stems, so `dailyPayrollCents` meets "daily payroll"."""
    spaced = re.sub(r"([a-z])([A-Z])", r"\1 \2", text).lower()
    return [re.sub(r"(ies|es|s|ing|ed)$", "", word) for word in re.findall(r"[a-z]{3,}", spaced) if word not in COMMON]


def _git(root, *arguments):
    try:
        return git(root, *arguments).decode(errors="replace")
    except (OSError, subprocess.SubprocessError) as error:
        detail = (getattr(error, "stderr", None) or b"").decode(errors="replace").strip()
        raise WishError(f"Cannot read the change: {detail or error}") from error


def changed_files(root, since, only=()):
    """Changed and removed paths between `since` and the working tree; a rename is a removal and an addition."""
    fields = _git(root, "diff", "--name-status", "--no-renames", "-z", since, "--", *only).split("\0")
    pairs = list(zip(fields[::2], fields[1::2]))
    return [path for status, path in pairs if status != "D"], [path for status, path in pairs if status == "D"]


def changed_lines(root, since, paths):
    """The added and removed lines of each product file; its tests count only when nothing else changed."""
    wanted = [path for path in paths if PurePosixPath(path).suffix in CODE_SUFFIXES 
              and not path.startswith("openwish/") and not GENERATED.intersection(PurePosixPath(path).parts)]
    wanted = [path for path in wanted if not is_check(path)] or wanted
    if not wanted:
        return []
    text = _git(root, "diff", "--no-renames", "--no-ext-diff", "-U0", since, "--", *wanted)
    return ["\n".join(line for line in part.split("\n") if line[:1] in ("+", "-")) for part in re.split(r"(?m)^diff --git .*$", text)[1:]]


def is_guide(relative, cited):
    """A document people or agents follow: in a docs folder, an entry file, or cited by a need."""
    path = PurePosixPath(relative)
    return (path.suffix in DOC_SUFFIXES - {".txt"} and not RECORD.search(relative)
            and not any(part.startswith(".") for part in path.parts)
            and (relative in cited or path.stem.upper() in ENTRY or bool({"docs", "doc"}.intersection(path.parts[:-1]))))


def passages(project):
    """Every guide paragraph as (path, line, text)."""
    cited = {reference for need in project["needs"].values() for reference in need["meta"].get("references", [])}
    tracked = _git(project["root"], "ls-files", "-z", "--", *(f"*{suffix}" for suffix in sorted(DOC_SUFFIXES))).split("\0")
    files = [project["root"] / name for name in tracked
             if name and is_guide(name, cited) and not (project["root"] / name).is_symlink()]
    return [(relative, line, block) for relative, text in text_files(project, files) for line, block in blocks_of(text)]


def opening(path):
    """The first words under a guide's title, which often say that it is a plan or whom it is for."""
    prose = [row for row in path.read_text(encoding="utf-8").split("\n") if row.strip() and not row.startswith("#")]
    return " ".join(" ".join(prose[:OPENING_WORDS]).split()[:OPENING_WORDS])


def blocks_of(text):
    """(line, text) per paragraph; a long list or table comes in parts, so its size does not outrank a short paragraph."""
    found, part, start, size = [], [], 1, 0
    for number, row in enumerate([*text.split("\n"), ""], 1):
        count = len(row.split())
        if part and (not count or (size + count > LONG_WORDS and re.match(r"\s*([-*|]|\d+\.)\s?", row))):
            if size >= MIN_WORDS:
                found.append((start, "\n".join(part)))
            part, size = [], 0
        if count:
            start = start if part else number
            part.append(row)
            size += count
    return found


def rank_passages(blocks, diffs, message):
    """The passages that share the most telling words with one file's diff, best first."""
    bags = [set(words(text)) for _, _, text in blocks]
    seen = Counter(word for bag in bags for word in bag)
    rare = {word: math.log(len(bags) / count) ** 2 for word, count in seen.items()}
    told = Counter({word: 5 * count for word, count in Counter(words(message)).items()})
    best = [0.0] * len(blocks)
    for query in [Counter(words(text)) + told for text in diffs]:
        weight = {word: (1 + math.log(count)) * rare[word] for word, count in query.items() if word in rare}
        for index, bag in enumerate(bags):
            best[index] = max(best[index], sum(weight[word] for word in bag & weight.keys()) / math.sqrt(len(bag) or 1))
    return [blocks[i] for i in sorted(range(len(blocks)), key=lambda i: (-best[i], i)) if best[i] > 0]


def affected_notes(project, changed, removed):
    """Active notes tied to the changed files, from a provider that can find them; none when memory is off."""
    if not memory.settings(project["config"]):
        return []
    provider = memory.Memory(project["root"], project["config"])
    try:
        if "affected" not in provider.handshake().get("capabilities", []):
            provider.warn("this provider cannot list notes by file, so none are listed")
            return []
        rows = provider.call("affected", {"changed": changed, "removed": removed, "limit": NOTES}).get("items")
    except memory.Unavailable as error:
        provider.warn(f"{error}; listing no notes")
        return []
    return [{key: row[key] for key in ("id", "kind", "text", "paths")} for row in rows if memory.listed_note(row)][:NOTES] \
        if isinstance(rows, list) else []


def outdated_data(project, since, only=()):
    root = project["root"]
    since = _git(root, "merge-base", since, "HEAD").strip()  # What the other branch gained meanwhile is not this change.
    changed, removed = changed_files(root, since, only)
    told = _git(root, "log", "--first-parent", "--no-merges", "--format=%B", f"{since}..HEAD")
    lines = changed_lines(root, since, [*changed, *removed])
    ranked = rank_passages(passages(project), lines, told)[:PASSAGES] if lines else []
    return {"since": since, "changed": changed, "removed": removed,
            "notes": affected_notes(project, changed, removed) if changed or removed else [],
            "openings": {path: opening(root / path) for path in sorted({path for path, *_ in ranked})},
            "passages": [{"path": path, "line": line, "text": text} for path, line, text in ranked]}


def outdated_text(data):
    if not data["notes"] and not data["passages"]:
        return "No note or guide passage is related to this change."
    out = ["Related to this change, not proven untrue. Read each against the diff.",
           "A sentence that is now false: correct it in the guide. A note with nothing left to keep: "
           "`ow memory feedback ID outdated --reason \"...\"`. A note to correct: `ow memory note`, then "
           "`ow memory feedback OLD merged --into NEW`."]
    out += [f"\n[{note['id']}] {', '.join(note['paths'])}\n{note['text']}" for note in data["notes"]]
    out += [f"\n{passage['path']}:{passage['line']}\n{passage['text']}" for passage in data["passages"]]
    return "\n".join(out)
