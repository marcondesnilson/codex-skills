# Sincronização centralizada das skills

O repositório [`marcondesnilson/skills`](https://github.com/marcondesnilson/skills) é a fonte canônica. `scripts/sync-skills.py`
sincroniza **pastas completas** de skills, incluindo `references/`, `schemas/`
e `scripts/`. Ele requer `--destination`, preserva diferenças locais, não remove
arquivos, não altera código consumidor, `AGENTS.md` nem `CLAUDE.md` e não confirma que uma
sessão já aberta descobriu/recarregou uma skill.

Diretórios `__pycache__` e arquivos `.pyc`/`.pyo` são excluídos antes da leitura
de hashes, comparação de destino, contagem de conflitos e cópia. Registros
legados desses caminhos no manifesto permanecem inertes. O filtro do
sincronizador complementa `.gitignore` (`__pycache__/` e `*.py[co]`); ele não
apaga caches existentes nem limpa o manifesto.

## Caminhos e descoberta

Na documentação pública atual consultada em 2026-11-17, os caminhos manuais
documentados para Codex são `.agents/skills/` no projeto e `~/.agents/skills/`
no escopo do usuário. Ambientes podem manter instalações legadas/customizadas,
como `$CODEX_HOME/skills`. Confirme qual caminho é reconhecido pela versão e
runtime que executarão a tarefa; não presuma descoberta só porque a pasta existe.

Uma skill é uma pasta com `SKILL.md` e recursos opcionais. O `AGENTS.md` contém
orientações para o Codex, mas não instala nem registra skills. Depois de copiar,
confirme a skill no catálogo/contexto do ambiente e, se necessário, inicie uma
nova sessão. A seleção automática continua sendo uma decisão do Codex; para um
fluxo determinístico, solicite a skill explicitamente na tarefa.

Fonte sobre os caminhos: [instalação manual de skills do Codex](https://developers.openai.com/api/reference/cli).

### Claude Code

O Claude Code descobre skills em `.claude/skills/<nome>/SKILL.md` no projeto e
em `~/.claude/skills/<nome>/SKILL.md` no escopo do usuário. O formato da pasta
é o mesmo usado pelo Codex, então a mesma distribuição serve aos dois agentes;
`agents/openai.yaml` é metadado do Codex e é ignorado pelo Claude Code.

O Claude Code lê `CLAUDE.md`, não `AGENTS.md`. Para reaproveitar o bootstrap
existente, crie um `CLAUDE.md` com a linha `@AGENTS.md`. Skills de invocação
explícita são chamadas com `/nome` (por exemplo, `/qa-projects --env=current`
ou `/commit-projects`). Confira a descoberta com `/skills` ou digitando `/`
em uma sessão nova; skills adicionadas durante uma sessão podem exigir reinício.

Fonte: [skills no Claude Code](https://code.claude.com/docs/en/skills).

### Corrigir uma instalação duplicada

Se o catálogo listar `commit-projects` em `~/.agents/skills/` e em
`~/.codex/skills/`, compare as duas pastas completas com
`skills/commit-projects/` neste repositório. Quando forem idênticas e o
catálogo reconhecer as duas, mantenha a instalação em `~/.agents/skills/`
e mova a cópia legada para um backup fora das raízes de descoberta. Se houver
divergências, revise e preserve as customizações antes de consolidar as cópias.
Use um único destino nas próximas sincronizações e confira a entrada em uma
nova sessão do Codex.

## Aplicar a partir de um checkout

Execute no checkout que contém a versão desejada. Sempre informe o destino.

```bash
# Simular; não grava arquivos
python3 scripts/sync-skills.py --source "$PWD" --destination /tmp/skills-check

# Aplicar em um diretório temporário para revisar a cópia completa
python3 scripts/sync-skills.py --source "$PWD" --destination /tmp/skills-check --apply
```

Para validar alterações ainda não publicadas, `--source` deve apontar para
este checkout local. Não clone `main` e trate a cópia como se contivesse mudanças
que ainda não foram publicadas.

Para sincronizar um catálogo Codex ou Claude Code já confirmado, escolha explicitamente o
destino apropriado ao ambiente. Exemplos de destinos documentados:

```bash
# Skill do projeto consumidor (execute na raiz do projeto)
python3 /caminho/skills/scripts/sync-skills.py \
  --source /caminho/skills --destination "$PWD/.agents/skills"

# Catálogo do usuário, se esse caminho estiver reconhecido pelo runtime
python3 /caminho/skills/scripts/sync-skills.py \
  --source /caminho/skills --destination "$HOME/.agents/skills"

# Claude Code: skill do projeto consumidor (execute na raiz do projeto)
python3 /caminho/skills/scripts/sync-skills.py \
  --source /caminho/skills --destination "$PWD/.claude/skills"

# Claude Code: catálogo do usuário
python3 /caminho/skills/scripts/sync-skills.py \
  --source /caminho/skills --destination "$HOME/.claude/skills"
```

Cada destino tem seu próprio manifesto `.codex-skills-sync.json`; para usar os
dois agentes, execute o sincronizador uma vez por destino. O nome do manifesto mantém o prefixo
`codex-skills` por compatibilidade com instalações existentes.

O exemplo não é uma autorização para instalar agora nem substitui a confirmação
do caminho suportado pelo runtime. Não direcione o sincronizador a `~/.agents`,
`~/.codex`, `~/.claude` ou a outro projeto sem decisão explícita para a tarefa.

O primeiro uso **não sobrescreve arquivos existentes**: arquivos diferentes
são conflitos, a menos que seu conteúdo corresponda ao manifesto
`.codex-skills-sync.json`. Arquivos gerenciados recebem atualizações futuras
somente quando o hash local ainda corresponde ao manifesto. Alterações locais
são preservadas, nenhum arquivo é removido automaticamente. Se o destino
divergir, compare e reconcilie com backup antes de adotar a cópia.

## Revisar uma pasta distribuída

Para `frontend-visual-quality` e `qa-projects`, a distribuição deve conter a
pasta completa, incluindo `references/`, `schemas/`, `scripts/` e `agents/` que
existirem:

```text
frontend-visual-quality/
├── SKILL.md
├── references/
├── schemas/
└── scripts/
qa-projects/
├── SKILL.md
└── agents/
    └── openai.yaml
```

Após a sincronização temporária, compare hashes de todos os arquivos e execute
o CLI e os testes offline dentro da pasta copiada. A suíte usa fixtures e
transporte injetado; não precisa de chave nem rede.

## Atualização agendada

O sincronizador não instala cron nem timers. Um operador pode agendar execuções
somente depois de testar e escolher o destino. Fixe uma referência de release
quando aplicável, revise as mudanças de instruções e acompanhe conflitos antes
de aplicar atualizações futuras. Uma atualização de skills não atualiza o
`AGENTS.md`/`CLAUDE.md` dos consumidores e não prova que uma sessão ativa recarregou o
catálogo.
