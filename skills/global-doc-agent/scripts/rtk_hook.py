"""Conservative adapter around RTK's native PreToolUse hook."""
import json
import os
from pathlib import Path
import re
import shlex
import subprocess
import sys


def eligible(command):
    # Preserve compound commands and output that scripts may parse.
    if not isinstance(command, str) or re.search(r"[|&;<>\n\r`$]", command):
        return False
    args = shlex.split(command)
    if not args:
        return False
    if args[0] in {"rtk", "cat", "head", "tail", "sed", "awk", "rg", "grep", "jq"}:
        return False
    if args[0] == "git":
        if len(args) < 2 or args[1].startswith("-") or args[1] in {"show", "apply", "format-patch", "hash-object",
                                        "cat-file", "ls-files", "ls-tree", "rev-parse"}:
            return False
        if args[1] == "diff" and (not ("--stat" in args or "--shortstat" in args)
                                  or any(x in {"--patch", "-p", "-u", "--patch-with-stat"} for x in args)):
            return False
    for flag in args[1:]:
        if (flag in {"-z", "-0", "-o", "-O", "--raw", "--binary", "--numstat", "--name-only",
                     "--name-status", "--quiet", "--exit-code", "--check", "--null"}
                or flag.startswith(("-o", "--porcelain", "--format", "--pretty", "--json",
                                    "--junit", "--xml", "--output", "--report", "--machine"))):
            return False
    return True


def rewrite(data, agent, binary):
    original = data.get("tool_input", {})
    command = original.get("command")
    if data.get("tool_name") != "Bash" or not eligible(command):
        return {}
    if not binary.is_file():
        return {}
    result = subprocess.run([str(binary), "hook", agent], input=json.dumps(data),
                            capture_output=True, text=True, timeout=5, check=True)
    response = json.loads(result.stdout or "{}")
    output = response.get("hookSpecificOutput", {})
    updated = output.get("updatedInput", {})
    replacement = updated.get("command", "")
    if not replacement.startswith("rtk "):
        return {}
    # An absolute path works even when a login shell omits ~/.local/bin.
    output["updatedInput"] = dict(original, **updated)
    output["updatedInput"]["command"] = shlex.quote(str(binary)) + replacement[3:]
    return response


if __name__ == "__main__":
    try:
        agent, binary = sys.argv[1:]
        response = rewrite(json.load(sys.stdin), agent, Path(binary))
        if response:
            print(json.dumps(response))
    except (OSError, ValueError, TypeError, AttributeError, subprocess.SubprocessError):
        pass  # Keep the original shell command if filtering is unavailable.
