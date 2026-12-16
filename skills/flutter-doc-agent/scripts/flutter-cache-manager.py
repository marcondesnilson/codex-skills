"""Controle cooperativo do cache Flutter por projeto. Python 3.9+."""
import argparse
import math
import os
from pathlib import Path
import re
import shutil
import stat
import subprocess
import time

MIB = 1024 ** 2


def check(path):
    info = path.lstat()
    if (stat.S_ISLNK(info.st_mode) or getattr(info, 'st_file_attributes', 0) & 1024
            or (path.is_dir() and path.is_mount())):
        raise ValueError(f'Link ou montagem em {path}')
    return info


def measure(folder):
    info = check(folder)
    latest = info.st_mtime
    size = 0
    for item in folder.iterdir():
        meta = check(item)
        if stat.S_ISDIR(meta.st_mode):
            amount, modified = measure(item)
        elif stat.S_ISREG(meta.st_mode):
            amount, modified = meta.st_size, meta.st_mtime
        else:
            raise ValueError(f'Entrada especial em {item}')
        size += amount
        latest = max(latest, modified)
    return size, latest


def inspect_cache(cache, args, clean=False):
    if not os.path.lexists(cache):
        print('Cache ausente')
        return
    check(cache)
    entries = []
    for folder in cache.iterdir():
        if re.fullmatch('[0-9a-f]{32}', folder.name):
            check(folder)
            if folder.is_dir() and (folder / 'app.dill').is_file():
                size, modified = measure(folder)
                entries.append((modified, folder, size))
    entries.sort(reverse=True)
    total = sum(row[2] for row in entries)
    remaining = total
    cutoff = time.time() - args.days * 86400
    selected = []
    for modified, folder, size in reversed(entries[args.keep:]):
        if modified < cutoff or (total > args.limit_mib * MIB and remaining > args.target_mib * MIB):
            selected.append((folder, size, modified))
            remaining -= size
    print(f'caches={len(entries)} MiB={total/MIB:.2f} candidatos={len(selected)} '
          f'MiB_elegíveis={(total-remaining)/MIB:.2f}')
    for folder, size, modified in selected:
        if args.dry_run or clean:
            print('remover' if clean else 'simular', folder.name)
        if clean:
            check(cache.parent)
            check(cache)
            if measure(folder) != (size, modified):
                raise ValueError('Cache alterado durante a operação')
            shutil.rmtree(folder)
    if clean:
        print(f'MiB_restantes={remaining/MIB:.2f} MiB_removidos={(total-remaining)/MIB:.2f}')


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument('--status', action='store_true')
    mode.add_argument('--dry-run', action='store_true')
    mode.add_argument('--clean', action='store_true')
    mode.add_argument('--run', nargs=argparse.REMAINDER, help='Comando em primeiro plano, por último')
    parser.add_argument('--exclusive', action='store_true', help='Confirma ausência de builds externos')
    parser.add_argument('--keep', type=int, default=10)
    parser.add_argument('--days', type=int, default=7)
    parser.add_argument('--limit-mib', type=float, default=3072)
    parser.add_argument('--target-mib', type=float, default=2048)
    args = parser.parse_args()
    if args.keep < 1 or args.days < 1 or not 0 < args.target_mib < args.limit_mib < math.inf:
        parser.error('Revise limites e retenção')
    if args.clean and not args.exclusive:
        parser.error('Limpeza requer --exclusive')
    if args.run == []:
        parser.error('Informe o comando')
    pub = Path('pubspec.yaml')
    tool = Path('.dart_tool')
    cache = tool / 'flutter_build'
    lock = tool / 'flutter-agent.lock'
    try:
        check(pub)
        if not re.search(r'(?m)^\s*sdk:\s*flutter\s*(?:#.*)?$', pub.read_text(encoding='utf-8')):
            raise ValueError('Execute na raiz do aplicativo Flutter')
        if not os.path.lexists(tool) and args.run is None:
            print('Cache ausente')
            return 0
        tool.mkdir(exist_ok=True)
        check(tool)
        lock.mkdir()
        try:
            inspect_cache(cache, args, args.clean or (args.run is not None and args.exclusive))
            if args.run:
                command = args.run
                if os.name == 'nt':
                    command[0] = shutil.which(command[0]) or command[0]
                result = subprocess.run(command, check=False)
                inspect_cache(cache, args, args.exclusive)
                return result.returncode
        finally:
            lock.rmdir()
    except (OSError, ValueError) as exc:
        parser.error(str(exc))
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
