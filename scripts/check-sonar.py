"""Run an on-demand read-only SonarQube check through an already configured agent."""
import argparse
from pathlib import Path
import shutil
import subprocess
import sys


PROMPT = (
    "Use a skill instalada sonar-projects. Verifique somente este projeto (diretório atual) "
    "ou os componentes Sonar configurados dentro dele. Faça uma verificação somente leitura "
    "usando preferencialmente o MCP SonarQube e a autenticação já configurados. "
    "Identifique chave e referência; quando consultar resultados remotos, informe data e "
    "correspondência com HEAD. Se não configurado ou sem acesso, informe. Não altere arquivos, "
    "não execute scanner ou workflow, não altere resultados no Sonar, não faça commit e não exponha chaves."
)


MODES = {
    "pending": (
        " Modo --pending (padrão): execute o inventário Git da skill, revise apenas staged, "
        "unstaged e untracked no escopo, considerando linhas alteradas e impactos diretos. "
        "Se não houver pendências, encerre. Use o analisador local Sonar disponível e/ou "
        "análise local já existente sem escrita. Resultados remotos são apenas contexto; "
        "não alegue gate oficial do diff sem análise correspondente."
    ),
    "new-code": (
        " Modo --new-code: consulte somente New Code da referência Sonar analisada, "
        "segundo a definição do servidor; diferencie Overall e alterações Git locais."
    ),
    "all": " Modo --all: consulte também Overall e todos os achados do projeto selecionado.",
}


def command(agent, branch=None, pr=None, mode="pending"):
    prompt = PROMPT + MODES[mode]
    if branch:
        prompt += f" Consulte a branch exata {branch!r}."
    if pr:
        prompt += f" Consulte o pull request exato {pr!r}."
    if agent == "codex":
        return ["codex", "exec", "--sandbox", "read-only", prompt]
    return ["claude", "-p", prompt]


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--agent", choices=["codex", "claude"], default="codex")
    parser.add_argument("--project", type=Path, required=True)
    parser.add_argument("--mode", choices=tuple(MODES), default="pending")
    refs = parser.add_mutually_exclusive_group()
    refs.add_argument("--branch")
    refs.add_argument("--pr")
    args = parser.parse_args()
    try:
        project = args.project.expanduser().resolve(strict=True)
        if not project.is_dir():
            parser.error("PROJECT precisa apontar para uma pasta")
        if not shutil.which(args.agent):
            parser.error(f"{args.agent} não encontrado no PATH")
        return subprocess.run(command(args.agent, args.branch, args.pr, args.mode), cwd=project).returncode
    except OSError as exc:
        parser.error(str(exc))


if __name__ == "__main__":
    sys.exit(main())
