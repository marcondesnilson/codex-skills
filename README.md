# Skills

Repositório público de skills reutilizáveis para projetos com Codex e Claude Code.

## Atualizar as skills pelo Makefile

Na raiz do repositório, com Make, Git e Python 3 instalados, escolha um comando.

| Comando | Destino padrão |
| --- | --- |
| `make update` | Codex e Claude Code |
| `make update-codex` | `~/.agents/skills` |
| `make update-claude` | `~/.claude/skills` ou `$CLAUDE_CONFIG_DIR/skills` |

Cada comando baixa a branch `main` em uma pasta temporária e aplica a sincronização sem alterar
o checkout local. O comando conjunto usa a mesma revisão para os dois agentes. Em caso de conflito,
preserva o arquivo local, tenta os demais destinos e retorna erro. Para personalizar os caminhos,
use por exemplo `make update-codex CODEX_DIR="$HOME/.codex/skills"`. Execute `make` para ver a ajuda.

### RTK para reduzir a saída de comandos

`make update`, `make update-codex` e `make update-claude` também preparam o RTK e registram
um hook PreToolUse global para o destino atualizado. A primeira instalação exige acesso ao GitHub:
baixa a edição OSS v1.4.0 para Linux/macOS x86-64 ou ARM64, confere o SHA-256 fixado e instala
em `~/.local/bin/rtk`, sem sudo. Se já existir um RTK compatível, reutiliza-o. Não atualiza
o binário existente automaticamente, não ativa telemetria, proxy, pipelines ou APIs pagas.
Instalações externas conservam suas configurações. Em falha de download, as skills e os hooks
documentais já sincronizados permanecem instalados e o update informa o erro.

Para não alterar AGENTS.md/CLAUDE.md, não executamos `rtk init`; usamos o adaptador
`global-doc-agent/scripts/rtk_hook.py` com o hook nativo. Ele preserva a entrada original
quando há falha, comandos compostos, formatos de máquina, leitura direta de código ou diff completo.
O RTK pode mostrar um lembrete de hook ausente por não reconhecer o adaptador; confira pelo
`make rtk-status`. O comando de saída integral é `rtk bypass <comando>` (use o caminho absoluto
se o binário estiver fora do PATH). Em QA crítico, use a saída integral. Hooks RTK nativos já
configurados pelo usuário são preservados e não recebem um segundo registro equivalente.

| Comando | Função |
| --- | --- |
| `make rtk-status` | Verifica versão e registros |
| `make rtk-stats` | Mostra a economia estimada |
| `make rtk-install` | Instala/registra RTK nos dois destinos sincronizados |
| `make rtk-remove` | Remove apenas os registros próprios, preserva binário e histórico |
| `make self-test` | Testa documentação e regras RTK sem rede |

Depois da atualização, reinicie os agentes e revise o novo PreToolUse em `/hooks` no Codex.
Os hooks existentes, arquivos de instruções de projetos e o Graphify são preservados.
Os números de `rtk gain` estimam economia da saída de comandos, não o consumo total da sessão.

### Hooks globais de documentação

Após atualizar este checkout, `make update` sincroniza as skills e registra os hooks de cada agente
cuja sincronização terminou sem conflito. Os comandos individuais fazem o mesmo apenas no destino escolhido.
Use somente fontes confiáveis, pois o script sincronizado executa nas sessões do usuário.
O instalador usa `~/.codex/hooks.json` e `~/.claude/settings.json`, respeita CODEX_HOME e CLAUDE_CONFIG_DIR,
salva um backup ao lado do JSON existente antes de alterá-lo e preserva comandos de terceiros.
Use Python 3.9+ em shell POSIX. Configurações devem ser JSON válido e não podem ser links simbólicos.

Reabra os agentes e revise os registros no Codex com `/hooks`. A confiança depende de aprovação no agente.
`make hooks-status` e `make doctor` mostram registros e presença do script, sem comprovar autorização.
`make hooks-remove` retira os comandos dos caminhos configurados. Use antes de mudar destinos.
`make hooks-install` registra as cópias locais. Um novo update registra os hooks novamente.

SessionStart e UserPromptSubmit orientam o agente a aplicar global-doc-agent sem editar AGENTS.md ou CLAUDE.md.
Os dois eventos iniciais também fornecem o caminho absoluto de `prepare_graphify.py` para o agente executar
na raiz do projeto afetado, com escrita e indexação permitidas. O próprio agente executa o preparador
durante a tarefa; o usuário não precisa chamar make, mencionar documentação ou solicitar o grafo.
O comando prepara Graphify ausente, gera ou atualiza o grafo, o relatório e o HTML.
O executável pode estar em um ambiente isolado fora do PATH.
Stop pede uma revisão uma vez por solicitação quando detectar alteração de código sem evidência de
atualização da documentação normativa ou sem `graph.json`, `GRAPH_REPORT.md`, `graph.html` ou
assinatura visual atual na mesma pasta documental. O inventário identifica o Git raiz, repositórios
independentes imediatamente abaixo da raiz (inclusive quando o workspace não é Git) e submódulos
inicializados declarados em `.gitmodules`. Cada repositório é verificado separadamente: Markdown/grafo
existentes na raiz não satisfazem as exigências de um filho, e gitlinks não são tratados como código
local. Compara também o HEAD para detectar código commitado durante a tarefa.

A verificação de Markdown compara hashes do corpo normalizado das notas; ignora frontmatter, alterações
apenas de datas de revisão reconhecidas, espaços, comentários HTML, notas arquivadas e saídas Graphify.
Uma nova pasta documental deve ter índice, contexto e estado ou equivalentes previstos na política local.
Se nenhuma nota precisar mudar, o agente deve justificar isso com evidências, sem fabricar alterações.
O grafo precisa ser reprocessado após as alterações de código detectadas. Se ausente, a revisão informa
a raiz específica e exige que o próprio agente execute o preparador, sem pedir comandos ao usuário.
Pedidos explícitos de inicialização/regularização documental com escrita e indexação permitidas também
orientam a gerar Graphify mesmo que não haja alterações de código.

Execute `make self-test` para reproduzir os casos em repositórios temporários. O hook salva apenas
metadados, hashes e caminhos em ~/.cache/codex-skills/doc-hooks. O inventário tem orçamento de tempo e
tamanho de notas para não travar o agente; não percorre dependências ou todos os diretórios arbitrários.
Em inventário incompleto, solicita conferência manual quando possível. Sem Git, confiança no hook,
estado inicial ou em operações concorrentes, a detecção pode ser parcial. As verificações não comprovam
a exatidão semântica do Markdown nem do grafo. O agente escreve as notas e executa o preparador
quando permitido; o hook não altera arquivos do projeto. Falhas legítimas ou escopos excluídos devem ser
informados sem bloquear indefinidamente o trabalho.

### Diagnosticar duplicidades

Execute `make doctor PROJECT="/caminho/do/projeto"` na raiz deste repositório. Sem PROJECT, o diagnóstico
considera o diretório atual. Ele lista candidatos por agente nas pastas pessoais e nas pastas do projeto
até a raiz Git, incluindo o caminho legado `$CODEX_HOME/skills` (por padrão `~/.codex/skills`).
Usa o campo simples `name` ou o nome da pasta e compara apenas o conteúdo de `SKILL.md`.
Confira também scripts e referências antes de retirar uma cópia. O diagnóstico não altera arquivos,
não consulta plugins e não confirma quais caminhos a sessão carregou.

### Arquivar duplicatas do Codex

Com o checkout atualizado, rode `make update-codex`, `make preview-dedupe` e depois `make dedupe-codex`.
Confira com `make doctor` e reabra o Codex. Apenas os caminhos padrão são aceitos.
Para cada skill do checkout, o comando exige que a pasta em `~/.agents/skills` corresponda ao repositório
(ignora caches Python). A pasta inteira em `~/.codex/skills`, inclusive se divergente, vai para o backup
indicado em `~/.local/state/codex-skills/backups/`. Revise diferenças antes de aproveitar personalizações.
Para restaurar uma pasta, mova-a de volta ao caminho original se estiver livre. Isso pode reintroduzir
a duplicidade. O comando não altera o Claude Code.

### Visualização da documentação

Com a skill atualizada, o mesmo preparador que gera o grafo também cria
`graphify-out/graph.html` e `graphify-out/GRAPH_REPORT.md` dentro de `docs/` ou `documentation/`.
A extração continua local. O relatório Graphify usa os nomes dos hubs reais do código, sem IA
ou chamadas pagas. O novo HTML autossuficiente permite navegar por módulos (caminhos relativos),
comunidades e símbolos, pesquisar arquivos e nomes, filtrar tipos, inspecionar relações e linhas
de origem, e alternar o tema. Para grafos grandes, o mapa mostra até 24 itens por página e até
100 conexões agregadas mais fortes entre os itens visíveis; todos os nós e relações continuam
consultáveis por pesquisa e detalhes. Os nomes são estruturais, não classificações semânticas
confirmadas. O HTML é reutilizado somente se o grafo e o exportador permanecerem iguais.
Se a exportação falhar, o agente pode seguir com o JSON e deve informar a possível defasagem
da visualização. Não é necessário instalar biblioteca de frontend nem acessar a internet.

Para compartilhar a memória documental e a visualização entre máquinas e com a equipe, o preparador
permite versionar três arquivos: `graphify-out/graph.json`, `graphify-out/GRAPH_REPORT.md` e
`graphify-out/graph.html`. Na próxima preparação do projeto, migra automaticamente a regra antiga
`/graphify-out/` do `.gitignore` documental e configura uma lista de exceções para esses três arquivos.
Caches, manifest, estado visual e outras saídas auxiliares permanecem ignorados. Outras regras do
projeto são preservadas; o preparador avisa se alguma saída continuar ignorada ou ultrapassar 50 MiB.
Revise conteúdo, dados sensíveis e tamanho antes de incluir os arquivos no commit. Não force arquivos
ignorados e não desindexe arquivos já rastreados sem autorização. O preparador não executa git add,
commit ou push. Depois de clonar ou atualizar o projeto, os três arquivos versionados ficam disponíveis
sem reconstrução inicial; o próximo preparo valida e recompõe os caches locais conforme necessário.

Para consultar Markdown, abra a pasta documental existente como vault no Obsidian. Não é necessário
criar outro vault nem alterar AGENTS.md, CLAUDE.md ou configurações Obsidian existentes.
Para ver dependências, abra `graphify-out/graph.html` num navegador. O arquivo contém os dados
e a interface, sem CDN. Não publique arquivos internos. `GRAPHIFY_VIZ_NODE_LIMIT=0` mantém a
visualização desabilitada; um valor positivo menor que 24 reduz o tamanho de cada página.

Para preparar a visualização imediatamente, na raiz deste repositório execute:

```sh
make docs-visual PROJECT="/caminho/do/projeto"
```

O comando usa `documentation/` se existir, ou `docs/`; use `DOCS_DIR=docs` ou
`DOCS_DIR=documentation` para escolher explicitamente. Ele força a exportação visual e retorna
erro se o HTML não for gerado, preservando o grafo. `make self-test` inclui os testes da exportação
e, quando Node.js está instalado, um teste de contrato das interações JavaScript sem dependências
adicionais. O uso normal do HTML não exige Node.js.

### Verificar SonarQube por projeto

Use dentro do projeto quando desejar verificar o SonarQube configurado.

- Codex — `$sonar-projects` (pendências do Git)
- Claude Code — `/sonar-projects` (pendências do Git)

| Modo | Escopo |
| --- | --- |
| `--pending` (padrão) | Diff local do index/working tree, arquivos não rastreados e impactos diretos |
| `--new-code` | New Code da referência analisada, conforme definição no SonarQube |
| `--all` | Análise remota do projeto completo, incluindo Overall |

O modo pending usa o inventário Git distribuído com a skill e preserva as diferenças entre staged e
unstaged. Sem mudanças, informa que não existem pendências. Usa a análise local Sonar disponível pelo
MCP/IDE configurado e, se ausente, a análise local ou revisão do diff, identificando limitações.
Um gate remoto não aprova automaticamente código local ainda não analisado. Não publica análise por padrão.

Os modos remotos consultam a análise existente com a autenticação configurada no agente. É possível
indicar um projeto, `--branch <nome>` ou `--pr <id>`. Nova análise pode ser solicitada explicitamente
na skill com `--scan`, conforme a configuração existente; o scanner pode analisar escopo maior
que o diff. Não são feitas correções automáticas.

Também é possível executar pela raiz deste repositório, usando o agente instalado no terminal:

```sh
make sonar PROJECT="/caminho/do/projeto"                         # pending (Codex)
make sonar-claude PROJECT="/caminho/do/projeto"                  # pending (Claude Code)
make sonar-codex PROJECT="/caminho/do/projeto" SONAR_MODE=new-code SONAR_BRANCH=develop
make sonar-claude PROJECT="/caminho/do/projeto" SONAR_MODE=all
```

`make sonar` usa Codex por padrão; `SONAR_AGENT=claude` seleciona Claude Code.
`SONAR_MODE` aceita pending, new-code ou all. `SONAR_BRANCH` e `SONAR_PR` selecionam referências
remotas e não alteram o escopo local em pending.
O comando inicia uma sessão de agente, com o consumo normal de sua assinatura/API, sem copiar chaves,
sem ativar permissões extras e sem executar scanner. A disponibilidade do MCP e as autorizações existentes
dependem do agente. Se uma consulta exigir interação, use a skill na sessão interativa.
O exit code é o da execução do agente, e o resultado da verificação é apresentado no relatório.
Não é uma etapa de CI que bloqueia merges.

## Skills disponíveis

- [sonar-projects](skills/sonar-projects/SKILL.md) (consulta SonarQube sob demanda)
- [global-doc-agent](skills/global-doc-agent/SKILL.md) (governança e memória compartilhada)
- laravel-doc-agent
- [flutter-doc-agent](skills/flutter-doc-agent/SKILL.md) (Flutter, QA em dispositivos e cache compartilhado entre agentes)
- frontend-doc-agent
- frontend-visual-quality (criação, redesign, refinamento e inspeção visual real)
- qa-projects (QA funcional, visual, UX e regressão com current/isolated)
- commit-projects

## Memória do projeto

Após sincronizar a pasta completa de `global-doc-agent`, execute na raiz do projeto consumidor:

- Codex — `$global-doc-agent Inicialize a memória do projeto e valide os links.`
- Claude Code — `/global-doc-agent Inicialize a memória do projeto e valide os links.`

Basta inicializar uma vez por projeto. Ambos leem as mesmas notas em `docs/` ou `documentation/`.
Para retomar, peça “Continue de onde paramos e confirme o estado no Git”. Mantenha as instruções de uso
obrigatório abaixo para novas sessões. O [guia de memória](skills/global-doc-agent/references/project-memory.md)
explica como preservar o índice Obsidian e preparar o Graphify automaticamente.

Com a skill atualizada e ativa, em tarefas com escrita, o agente executa o
[preparador](skills/global-doc-agent/scripts/prepare_graphify.py). Requer Python 3 com uv ou venv/pip
e acesso ao pacote na primeira instalação. O CLI é compartilhado pelos dois agentes do mesmo usuário.
A extração local usa apenas código, sem API de IA. O grafo fica em `graphify-out/` dentro da pasta
documental. Se o preparo falhar, o agente segue com Markdown e busca direta. Sincronizar a skill,
por si só, não executa o preparador.

## Compatibilidade: Codex e Claude Code

As skills seguem o formato aberto de Agent Skills (pasta com `SKILL.md` com frontmatter `name`/`description` e
recursos opcionais), lido tanto pelo Codex quanto pelo Claude Code. O mesmo conteúdo é distribuído para os dois agentes;
somente o local de instalação, o arquivo de instruções do projeto e a forma de invocação explícita mudam.

| | Codex | Claude Code |
| --- | --- | --- |
| Skills do projeto | `.agents/skills/<nome>/` | `.claude/skills/<nome>/` |
| Skills do usuário | `~/.agents/skills/<nome>/` | `~/.claude/skills/<nome>/` |
| Instruções do projeto | `AGENTS.md` | `CLAUDE.md` (pode importar o `AGENTS.md` com `@AGENTS.md`) |
| Invocação explícita | `$qa-projects --env=current` | `/qa-projects --env=current` |
| Metadados extras | `agents/openai.yaml` (exibição na interface) | ignorado; não interfere |

As instruções das skills se referem ao "agente" e leem `AGENTS.md` e `CLAUDE.md` aplicáveis. Os helpers Python de
`frontend-visual-quality` usam caminhos relativos à pasta da skill e funcionam igualmente nos dois agentes. O valor
`review_received_for_codex_evaluation` retornado pelo helper é um identificador de contrato preservado por
compatibilidade; ele vale para qualquer agente.

## Uso obrigatório no projeto

Instalar/copiar uma skill não garante que ela será selecionada ou aplicada. O `AGENTS.md` (Codex) ou o `CLAUDE.md`
(Claude Code) pode instruir o agente a usar uma skill disponível; nenhum deles instala nem registra skills. Para tornar
seu uso uma instrução do projeto, cite-a no arquivo que governa os arquivos envolvidos. Use um bootstrap explícito:

```md
# Skills obrigatórias

- Sempre use `global-doc-agent` antes de alterar este projeto.
- Use também `flutter-doc-agent` ao tocar aplicativos Flutter. Para invocar diretamente, use `$flutter-doc-agent` no Codex ou `/flutter-doc-agent` no Claude Code.
- Use também `laravel-doc-agent` em qualquer tarefa que toque código, configuração, testes ou documentação Laravel.
- Use também `frontend-doc-agent` em qualquer tarefa que toque frontend, interface ou experiência visual.
- Use `frontend-visual-quality` quando a tarefa altera apresentação ou interação em web, desktop ou aplicativo. Backend sem impacto na interface, documentação e refatorações internas seguem o QA aplicável ao seu escopo.
- As instruções dessas skills são obrigatórias dentro do escopo em que forem citadas.
- Em código existente, aplique-as somente ao fluxo e aos arquivos tocados e às dependências diretas necessárias.
- Não audite, procure problemas, refatore ou corrija áreas não relacionadas; a adequação do legado deve ser gradual.
- Todo código criado ou alterado deve respeitar o Quality Profile e o Quality Gate SonarQube do projeto, sem novos problemas no New Code e sem mascarar achados com supressões.
```

Mantenha esse arquivo no repositório e ajuste o escopo com arquivos `AGENTS.md` mais específicos quando necessário.
Para que o Claude Code siga o mesmo bootstrap sem duplicá-lo, crie um `CLAUDE.md` ao lado de cada `AGENTS.md`:

```md
@AGENTS.md
```

O Claude Code lê `CLAUDE.md` (não `AGENTS.md`) e expande a importação `@AGENTS.md`. Instruções exclusivas do Claude Code
podem ser adicionadas abaixo da importação.

Na prática:

- sempre aplicar `global-doc-agent`
- aplicar `laravel-doc-agent` quando a mudança for no backend Laravel
- aplicar `frontend-doc-agent` quando a mudança for no frontend

As três skills distinguem projetos novos de existentes. Em projetos existentes, uma tarefa pequena não autoriza
uma varredura geral: as regras devem ser cumpridas no código tocado e em seus contratos diretos, mantendo dívida
legada não relacionada fora da alteração.

Todas também adotam o modelo Clean as You Code do SonarQube: código novo ou alterado deve passar sem novos bugs,
vulnerabilidades, code smells ou duplicações, com Security Hotspots revisados e cobertura conforme o Quality Gate
configurado no projeto. Achados antigos no Overall Code permanecem fora do escopo até que o fluxo correspondente
seja tocado ou exista um pedido explícito de saneamento.

A hierarquia de qualidade mantém a política tecnológica agnóstica no `global-doc-agent`: confiabilidade, segurança,
manutenibilidade, complexidade, duplicação, Security Hotspots, testes/cobertura, dívida técnica, tratamento de erros,
código morto e o checklist obrigatório de conclusão. `laravel-doc-agent` e `frontend-doc-agent` apenas complementam essa
base com verificações próprias de suas stacks, sem repetir ou substituir a política global. Os limites de cobertura de
80% e duplicação inferior a 3% no New Code são referências quando o projeto não definir valores próprios; o Quality
Profile e o Quality Gate reais sempre prevalecem.

O `laravel-doc-agent` documenta padrões obrigatórios para evitar controllers gigantes:
controllers devem apenas orquestrar HTTP, enquanto regra de negócio, validação, autorização, queries,
serialização e integrações devem ficar em services/actions/use cases e recursos próprios do Laravel.
Também deixa explícito que mudanças Laravel devem usar o ecossistema do framework sempre que possível:
Form Requests, Policies, API Resources, Jobs, queues, Events, Listeners, Observers, Notifications,
Commands, Schedule, Service Providers, casts, scopes e demais primitivas nativas adequadas ao fluxo.
Para APIs, também orienta a evitar rotas redundantes: variações de listagem, busca, status, período,
ordenação ou tipo devem virar filtros validados no endpoint canônico antes de se criar uma nova rota.
Para SSE, centraliza rotas explícitas sob `/streams`, usa Observer após commit e Redis Streams para publicação,
replay e reconexão sem polling no banco. O contrato completo fica na
[referência SSE da skill Laravel](skills/laravel-doc-agent/references/sse.md).

O `commit-projects` é uma skill operacional de invocação explícita. Use `$commit-projects` (Codex) ou `/commit-projects` (Claude Code) quando quiser revisar o
diff completo, revisar a qualidade do New Code e dos contratos diretamente afetados, reconciliar a documentação, aplicar
SemVer e criar um commit local. Essa revisão procura problemas evidentes de confiabilidade, segurança, manutenção,
complexidade, duplicação, tratamento de erros e testes somente no escopo tocado; não é uma auditoria geral do repositório.
Apenas instalar ou citar essa skill na documentação não autoriza commits, e ela nunca executa push sem um pedido separado
e explícito.

Quando o projeto define notas de release, o `commit-projects` prepara os textos em português do Brasil após atualizar
o `VERSION`. A nota técnica segue o formato do projeto. Se houver uma nota prevista para o aplicativo e a mudança
afetar usuários, a skill prepara um texto próprio para esse público. As notas aplicáveis entram no mesmo commit da
versão que descrevem. Consulte o [procedimento da skill](skills/commit-projects/SKILL.md#release-governance-integration).

## Arquitetura e carregamento progressivo

O `global-doc-agent` coordena **o que** considerar; especialistas definem **como** implementar. A consulta entre skills
é leitura e aplicação de instruções disponíveis no catálogo do ambiente, não um mecanismo automático de subagentes.
Não existe requisito de instalar especialistas futuros. A ausência de um especialista é suprida pela documentação
real do projeto, com limitações informadas quando relevantes.

```text
skills/
├── global-doc-agent/
│   ├── SKILL.md
│   └── references/
│       ├── application-governance.md
│       ├── final-checklist.md
│       ├── licensing.md
│       ├── observability.md
│       ├── privacy-and-legal.md
│       ├── quality-gates.md
│       ├── release-management.md
│       ├── security-baseline.md
│       └── tracking-and-audit.md
├── flutter-doc-agent/ (SKILL.md, references/, scripts/, tests/)
├── frontend-doc-agent/SKILL.md
├── frontend-visual-quality/
│   ├── SKILL.md
│   ├── references/
│   ├── schemas/
│   └── scripts/
├── qa-projects/
│   ├── SKILL.md
│   └── agents/
│       └── openai.yaml
├── laravel-doc-agent/
│   ├── SKILL.md
│   └── references/sse.md
└── commit-projects/SKILL.md
```

O [ponto de entrada Global](skills/global-doc-agent/SKILL.md) contém princípios críticos, hierarquia, fluxo e tabela de
referências com gatilhos. Ler detalhes somente quando acionados: código leva a qualidade; dependência leva a segurança
e licenças; dados pessoais levam a privacidade; release/migration leva a compatibilidade e implantação. O checklist final
é sempre consultado, mas só seus itens pertinentes são aplicados.

Regras são **obrigatórias sempre**, **obrigatórias quando aplicáveis** ou **recomendadas**. Um requisito condicional
não vira opcional quando seu gatilho existe; tampouco autoriza reformar módulos fora do pedido. Sobre, suporte, termos,
licenças e informações de release podem ser oferecidos dentro da aplicação ou por canais empresariais restritos.
Existência não implica publicação na Internet. Nenhum segredo ou diagnóstico interno deve ir para interfaces comuns.

Exemplo: pedido de novo relatório Blade → ler docs e confirmar contratos → Global avalia dados, acesso e release →
Laravel implementa consulta/autorização/serialização → frontend implementa componentes, estados, temas e acessibilidade →
validar comportamento e renderização → atualizar docs/notas pertinentes → checklist contextual. Commit só por pedido.

## Distribuição e instalação completa

Cada skill é uma **pasta distribuível**, não apenas seu `SKILL.md`. Manter os nomes e copiar suas referências junto.
Links internos usam Markdown relativo e não dependem de vault Obsidian; documentação dos projetos consumidores segue
seu padrão local, incluindo MOCs, frontmatter e backlinks quando adotados.

Para preparar um pacote a partir deste checkout, sem instalar ou sobrescrever configurações:

```sh
tar -czf /tmp/skills-2.1.0.tar.gz skills
```

Esse comando empacota o checkout presente, inclusive alterações ainda não publicadas; o nome não comprova release.
Os caminhos documentados atualmente para Codex são `.agents/skills/` no projeto e `~/.agents/skills/` no escopo
do usuário; instalações existentes também podem usar um `CODEX_HOME` ou catálogo legado/customizado. Para Claude Code,
os caminhos são `.claude/skills/` no projeto e `~/.claude/skills/` no escopo do usuário. Confirme o caminho
reconhecido pelo runtime que executará a skill. Mantenha `--destination` explícito, compare o destino existente e
preserve customizações locais. Depois de copiar a pasta completa, confirme que a sessão/catálogo reconheceu a skill;
abra uma sessão nova se necessário. Nem a cópia garante seleção automática, nem citar o nome no `AGENTS.md`/`CLAUDE.md` a instala.

Para sincronizar apenas em um diretório temporário durante o desenvolvimento desta branch:

```sh
python3 scripts/sync-skills.py --source "$PWD" --destination /tmp/skills-check --apply
```

Use o checkout local em `--source` para testar mudanças ainda não publicadas. Não clone `main` para validar alterações
que só existem neste checkout. O sincronizador preserva arquivos divergentes e não remove instalações antigas.

Os exemplos antigos de download raw de um único `SKILL.md` foram retirados: já omitiam `references/sse.md` e agora
omitiriam as políticas modulares do Global. Não assumir que um comando de chat ou instalador transfere referências;
validar a capacidade e o resultado no ambiente utilizado. Este repositório não sincroniza instalações automaticamente.

## Versão e transição para 2.0.0

`VERSION` identifica a distribuição das skills. O histórico usa SemVer (`1.0.0`, `1.1.0`, `1.2.0`) e arquivo sem newline.
A evolução para `2.0.0` altera o contrato distribuído: o Global exige referências e o consumidor que instalava só o
arquivo principal deve passar a instalar a pasta inteira. Diagnósticos detalhados de health/status passam a exigir
acesso operacional autorizado; integrações que dependiam de detalhes públicos precisam se adaptar quando esse fluxo
for atualizado. Não realizar migração geral dos projetos legados por instalar a skill.

Novidades: governança de produto, Sobre/suporte, separação de informação interna, licenciamento, privacidade/termos,
releases, segurança, auditoria e Definition of Done contextual. Tracking passa a exigir finalidade demonstrada;
auditoria Laravel é aplicada a operações justificadas. Temas, i18n, qualidade e contrato SSE são preservados.

A versão identifica esta evolução das skills; seu registro em Git não implica publicação ou instalação externa.
No fluxo de `commit-projects`, a classificação é calculada pelo diff completo contra HEAD, sem incrementar novamente
sobre um número previamente preparado. Nesta evolução, a base `1.2.0` resulta em `2.0.0` por um único incremento MAJOR.
Não há migration de banco neste repositório documental.

A [revisão estrutural e cenários A–J](docs/governance-review.md) registra preservações, conflitos resolvidos e limites da
validação. As referências são normativas; o relatório é evidência desta revisão, não um segundo conjunto de regras.

## Incremento local 2.1.0

Este incremento MINOR adiciona QA funcional/visual com modos `current` e `isolated`, evidência ligada ao build servido,
um gate de aceite visual e operações opcionais para direção, conteúdo e imagens. As chamadas à Responses API usam
`store=false`; chamadas às Images API enviam os campos suportados pelo endpoint. A distribuição também passa a excluir
caches Python do sincronizador. Esta classificação descreve o diff local sobre `2.0.0`; não declara publicação ou release.

## Incremento local 2.2.0

Este incremento MINOR torna as skills compatíveis com Claude Code além do Codex. As instruções passam a se referir ao
agente de forma neutra, leem `AGENTS.md` e `CLAUDE.md` aplicáveis e documentam a invocação explícita nos dois formatos
(`$qa-projects`/`/qa-projects`). O `scripts/sync-skills.py`, retirado no commit `109ad99` e ainda referenciado pela
documentação e pelo teste de distribuição, volta ao repositório e aceita destinos do Claude Code. O repositório passa a
se chamar `skills`; o manifesto `.codex-skills-sync.json` mantém o nome por compatibilidade com instalações existentes.
Esta classificação descreve o diff local sobre `2.1.2`; não declara publicação ou release.

## Incremento local 2.2.1

O `Makefile` usa `marcondesnilson/skills` como endereço padrão para atualizar as skills do Codex e do Claude Code. Os nomes dos manifestos e os caminhos de estado das instalações existentes seguem compatíveis.

## Qualidade visual de frontend

A skill [`frontend-visual-quality`](skills/frontend-visual-quality/SKILL.md) complementa `frontend-doc-agent` quando houver impacto na apresentação ou interação. Correções somente funcionais e tarefas sem mudança de interface não exigem auditoria visual completa. A pasta distribuível contém instruções, referências, schemas e um CLI opcional para revisão pela Responses API; chamadas reais exigem autorização por tarefa e permissão separada de execução. O navegador/MCP captura e inspeciona a aplicação real; a skill orienta o agente (Codex ou Claude Code), que avalia achados e implementa correções confirmadas.

Chrome DevTools MCP ou outra ferramenta de navegador adequada pode inspecionar e capturar a renderização real. Nenhuma ferramenta é presumida disponível e nenhuma ausência deve ser coberta por screenshots fictícios. Quando uma tarefa afeta apresentação ou interação, a revisão visual externa é requisito de aceite: sem autorização ou evidência, o resultado é `BLOCKED` salvo falha confirmada (`FAIL`). Chamadas à Responses API enviam somente entradas explicitamente selecionadas, usam `store=false` e exigem autorização e configuração de custo por tarefa; operações da Images API também exigem autorização e enviam apenas campos suportados pelo endpoint. O helper offline não comprova chamada real à API nem qualidade visual de aplicação.

A integração de responsabilidades, fingerprints de build, evidência de aceite e limites está em
[Frontend design QA](docs/frontend-design-qa-integration.md). A skill `qa-projects` preserva a escolha de ambiente em
cada execução (`current`/`isolated`) e não roda somente por ser lida ou editada.


## Fluxo autônomo de implementação visual (qualquer frontend)

Para instruir um projeto consumidor, disponibilize as **pastas completas** das skills e declare no `AGENTS.md` aplicável
(com um `CLAUDE.md` que importe `@AGENTS.md` para o Claude Code):

```md
- Use `global-doc-agent` nas tarefas deste projeto.
- Use `frontend-doc-agent` sempre que tocar interface web ou nativa.
- Use `frontend-visual-quality` para alterações de apresentação ou interação em qualquer plataforma.
- Em redesign autorizado, permita reconstruir a camada visual do escopo solicitado; preserve comportamento e contratos.
- Valide a renderização real e as interações com as ferramentas disponíveis; informe limitações sem inventar evidências.
```

O ciclo de fidelidade visual está centralizado nas skills e funciona com Vue, Nuxt, React, Next.js, Blade, Flutter ou outra stack compatível. Stitch/MCP, Impeccable e Playwright são integrações condicionais, não pré-requisitos universais. Em sistemas configuráveis ou multi-tenant, preserve contratos e consumidores existentes; não associe layouts fixos a domínios.

Um `AGENTS.md` orienta o Codex e um `CLAUDE.md` orienta o Claude Code, mas nenhum deles registra nem instala uma skill. Atualizar este repositório **não atualiza automaticamente** cópias em outros ambientes. Copie/sincronize a pasta completa para um caminho reconhecido, confirme sua descoberta e mantenha o bootstrap no `AGENTS.md`/`CLAUDE.md` pertinente.

## Sincronização centralizada

Para distribuir atualizações das pastas completas das skills para o catálogo local do Codex ou do Claude Code, consulte [o guia de sincronização](docs/skills-sync.md). O processo usa dry-run por padrão, preserva modificações locais e permite agendamento opcional após validação. Atualizar o catálogo não altera automaticamente o AGENTS.md ou o CLAUDE.md dos projetos.
