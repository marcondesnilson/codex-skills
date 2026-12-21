"""Install the pinned OSS binary and register owned hooks without agent instruction edits."""
import argparse
import hashlib
import json
import os
from pathlib import Path
import platform
import shlex
import shutil
import subprocess
import tarfile
import tempfile
import urllib.request

VERSION = "v1.4.0"
ARTIFACTS = {
    ("Linux", "x86_64"): ("x86_64-unknown-linux-musl", "73a40ba6c7a1c4d2dc92f59976dfb043203e52d714d20efc906297a254a7a838"),
    ("Linux", "aarch64"): ("aarch64-unknown-linux-musl", "0e36be83aaffe3e7d035547b5c7bd496c27c9b1d0956353ed47fcae39f9f3f08"),
    ("Darwin", "x86_64"): ("x86_64-apple-darwin", "30c5fb9f9a72008fc0b66788035157cce4d8ff27e8d48bc52ce135fdcc5a615e"),
    ("Darwin", "arm64"): ("aarch64-apple-darwin", "a8914701b8b7406924b48f2427e819c79fc6e0a56c7f4ef871301cf4fe1b56cc"),
}


def binary_path():
    found = shutil.which("rtk")
    return Path(found).absolute() if found else Path.home() / ".local/bin/rtk"


def verify(binary):
    def run(*args):
        return subprocess.check_output([str(binary), *args], text=True,
                                       stderr=subprocess.STDOUT, timeout=10)
    version = run("--version").strip()
    help_text = run("hook", "--help")
    if not version.startswith("rtk ") or "codex" not in help_text or "claude" not in help_text:
        raise ValueError(f"Executável RTK incompatível preservado: {binary}")
    return version


def download(binary):
    pair = ARTIFACTS.get((platform.system(), platform.machine()))
    if pair is None:
        raise ValueError("Plataforma sem binário automático; instale o RTK oficial e repita.")
    target, checksum = pair
    url = f"https://github.com/rtk-ai/rtk/releases/download/{VERSION}/rtk-oss-{target}.tar.gz"
    binary.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(dir=binary.parent) as tmp:
        archive = Path(tmp) / "rtk.tar.gz"
        with urllib.request.urlopen(url, timeout=60) as response, archive.open("wb") as out:
            shutil.copyfileobj(response, out)
        if hashlib.sha256(archive.read_bytes()).hexdigest() != checksum:
            raise ValueError("SHA-256 do RTK divergente")
        staged = Path(tmp) / "rtk"
        with tarfile.open(archive, "r:gz") as tar:
            members = [m for m in tar.getmembers() if m.isfile() and Path(m.name).name == "rtk"]
            if len(members) != 1:
                raise ValueError("Arquivo RTK inesperado")
            with tar.extractfile(members[0]) as src, staged.open("wb") as out:
                shutil.copyfileobj(src, out)
        staged.chmod(0o755)
        verify(staged)
        # Atomic creation, never overwrite a concurrent/user installation.
        try:
            os.link(staged, binary)
        except FileExistsError:
            pass


def prepare():
    binary = binary_path()
    if not binary.exists():
        if binary.is_symlink():
            raise ValueError(f"Link RTK inválido preservado: {binary}")
        download(binary)
    print(verify(binary), binary, flush=True)
    return binary


def config_path(agent):
    codex = agent == "codex"
    root = Path(os.environ.get("CODEX_HOME" if codex else "CLAUDE_CONFIG_DIR")
                or Path.home() / ("." + agent)).expanduser()
    return root / ("hooks.json" if codex else "settings.json")


def is_owned(item, script, agent):
    try:
        args = shlex.split(item.get("command", ""))
    except ValueError:
        return False
    return len(args) == 5 and args[:2] == ["python3", "-I"] and args[2:4] == [str(script), agent]


def is_external(item, agent):
    try:
        args = shlex.split(item.get("command", ""))
    except ValueError:
        return False
    return len(args) >= 3 and Path(args[0]).name == "rtk" and args[1:3] == ["hook", agent]


def manage(action, agent, dest):
    script = dest.expanduser().resolve() / "global-doc-agent/scripts/rtk_hook.py"
    path = config_path(agent)
    if path.is_symlink():
        raise ValueError(f"Configuração simbólica preservada: {path}")
    raw = path.read_bytes() if path.exists() else None
    data = json.loads(raw) if raw is not None else {}
    hooks = data.get("hooks", {})
    groups = hooks.get("PreToolUse", [])
    owned = external = 0
    kept = []
    for group in groups:
        others = []
        for item in group["hooks"]:
            if item.get("type") == "command" and is_owned(item, script, agent):
                owned += 1
            else:
                if item.get("type") == "command" and is_external(item, agent):
                    external += 1
                others.append(item)
        if others or not group["hooks"]:
            kept.append(dict(group, hooks=others))
    if action == "status":
        binary = binary_path()
        try:
            version = verify(binary)
        except (OSError, ValueError, subprocess.SubprocessError):
            version = "indisponível/incompatível"
        print(f"RTK {agent}: {version}, próprios={owned}, externos={external}, adaptador={script.is_file()}")
        return
    if action == "remove" and not owned:
        print(f"RTK {agent}: sem registros próprios")
        return
    if action == "install":
        if not script.is_file():
            raise ValueError(f"Sincronize primeiro: {script}")
        binary = prepare()
        if not external:
            command = shlex.join(["python3", "-I", str(script), agent, str(binary)])
            kept.append({"matcher": "Bash", "hooks": [
                {"type": "command", "command": command, "timeout": 10}]})
        else:
            print(f"RTK {agent}: hook externo preservado, sem criar duplicata")
    if kept:
        hooks["PreToolUse"] = kept
    else:
        hooks.pop("PreToolUse", None)
    if hooks:
        data["hooks"] = hooks
    else:
        data.pop("hooks", None)
    if raw is not None and json.loads(raw) == data:
        print(f"RTK {agent}: sem mudanças")
        return
    if raw is None and action == "remove":
        return
    path.parent.mkdir(parents=True, exist_ok=True)
    if raw is not None:
        with tempfile.NamedTemporaryFile(dir=path.parent, prefix=path.name + ".bak-",
                                         delete=False) as backup:
            backup.write(raw)
            print("Backup:", backup.name)
    with tempfile.NamedTemporaryFile(dir=path.parent, delete=False) as tmp:
        tmp.write((json.dumps(data, ensure_ascii=False, indent=2) + "\n").encode())
        staged = Path(tmp.name)
    try:
        if (path.read_bytes() if path.exists() else None) != raw:
            raise ValueError("Configuração mudou durante a operação")
        os.replace(staged, path)
    finally:
        staged.unlink(missing_ok=True)
    print(f"RTK {agent}: {action} {path}")


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("action", choices=["install", "remove", "status", "stats"])
    parser.add_argument("agent", choices=["codex", "claude"], nargs="?")
    parser.add_argument("dest", type=Path, nargs="?")
    args = parser.parse_args()
    try:
        if args.action == "stats":
            binary = binary_path()
            verify(binary)
            subprocess.run([str(binary), "gain", "--text"], check=True)
        else:
            if not args.agent or args.dest is None:
                parser.error("Informe agente e destino")
            manage(args.action, args.agent, args.dest)
    except (OSError, ValueError, KeyError, TypeError, AttributeError,
            tarfile.TarError, subprocess.SubprocessError) as exc:
        parser.error(str(exc))


if __name__ == "__main__":
    main()
