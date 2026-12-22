# Memória compartilhada entre Codex e Claude Code

## Escolher uma única pasta por escopo

- Respeitar a pasta indicada nas instruções locais. Se só existe uma entre `docs/` e `documentation/`, reutilizá-la.
  Se ambas existem, seguir o índice ligado pelo README ou o MOC ativo. Em empate, usar `documentation/` por
  compatibilidade com o fluxo anterior. Sem nenhuma, criar `docs/` apenas ao inicializar ou escrever documentação.
- Preservar nomes, caixa e links existentes. Atualizar páginas equivalentes no lugar, sem criar índices paralelos.
  Não migrar legado, criar pastas vazias ou editar arquivos em consultas e revisões somente leitura.
- Manter nesta pasta todas as novas notas, diagramas e saídas documentais. Arquivos de descoberta dos agentes
  continuam nos locais reconhecidos. Não modificar o bootstrap dos consumidores sem pedido.
- Em monorepo, usar a raiz para contratos comuns e as páginas do módulo para detalhes. Se há um único índice
  central, manter os módulos sob ele conforme as instruções locais. Não replicar o estado entre pastas.
  Em workspace com repositórios Git independentes ou submódulos, inventariar cada repositório afetado,
  mesmo quando o agente foi iniciado na raiz. Documentação/grafos da raiz não substituem a memória
  local de cada projeto. Atualizar a raiz quando houver impacto compartilhado ou quando seu grafo
  agregador indexar os filhos afetados, conforme a política local.

## Inicializar e retomar

Na inicialização, verificar README, manifests, pontos de entrada, testes e CI. Criar ou completar as três notas
abaixo com fatos verificáveis. O índice deve apontar às outras duas. Usar links Markdown relativos compatíveis
com GitHub e Obsidian ou preservar os wikilinks do vault existente. Não depender de plugins.

| Nota padrão | Conteúdo mínimo |
| --- | --- |
| `index.md` | Links para contexto, estado e páginas existentes por módulo ou assunto |
| `context.md` | Objetivo, limites, arquitetura, regras invariantes, caminhos e comandos de validação confirmados |
| `current-state.md` | Data, branch e base verificadas quando disponíveis, último resultado, validação, pendências e próximo passo |

Ao receber “continue de onde paramos”, comparar o estado com a branch, o diff e os testes pertinentes.
Distinguir alterações locais, integradas e publicadas. Não transportar conclusões de outra branch sem conferência.
Preservar trabalho simultâneo de outros agentes. Reabrir o estado antes de editar e conciliar mudanças concorrentes.
Se a próxima ação exige autorização ausente, apontar o limite. Uma nota histórica não concede autorização.

## Graphify automático

Com escrita permitida, resolver o caminho absoluto da pasta desta skill instalada e executar na raiz do
projeto afetado, substituindo a variável pelo caminho real e escolhendo a pasta documental já identificada:

```sh
python3 -I "$SKILL_DIR/scripts/prepare_graphify.py" --docs docs
```

Para a pasta alternativa usar `--docs documentation`. Sem argumento, prioriza `documentation/` existente.
Executar também quando o usuário pedir inicialização ou regularização documental com escrita e
indexação permitidas, mesmo sem editar código. Em cada repositório afetado, executar a partir da sua
raiz real, verificar a presença de `graph.json`, `GRAPH_REPORT.md` e `graph.html` na pasta documental
escolhida e validar a atualização. Não executar em consulta somente leitura, em árvore sem permissão
de indexação ou com restrição explícita.
Verificar exclusões do projeto antes de indexar. Não incluir segredos ou dados restritos.

- O script reutiliza o CLI disponível. Na ausência, instala `graphifyy==0.9.131` com uv ou venv do usuário.
  Não usa sudo, não modifica dependências do produto e não atualiza instalações existentes.
- Instala apenas skills ausentes em `~/.codex/skills` e `~/.claude/skills`, respeitando CODEX_HOME e
  CLAUDE_CONFIG_DIR. O registro é isolado para preservar instruções globais. Não habilitar hooks.
  Se a sessão não redescobrir a skill, usar o CLI impresso diretamente.
- A extração usa `--code-only`, cache incremental e `GRAPHIFY_BACKEND=none`. Ler Markdown diretamente.
  Para consultas usar o mesmo backend, `GRAPHIFY_NO_AUTO_REFRESH=1` e `GRAPHIFY_OUT` com caminho absoluto
  para `graphify-out` na pasta escolhida.
- Depois da extração, o preparador usa `cluster-only --no-viz` sobre uma cópia temporária do
  grafo para gerar `graphify-out/GRAPH_REPORT.md` com nomes locais de comunidades baseados
  nos hubs do código. Mantém `GRAPHIFY_BACKEND=none` (sem API e sem invocar outro agente).
  O exportador próprio produz `graphify-out/graph.html` autossuficiente, com visão por
  módulos derivados de caminhos, comunidades e símbolos, pesquisa, filtros, paginação,
  detalhes de arquivos/linhas e relações. Renderiza até 24 itens por página e até 100
  conexões agregadas mais fortes entre os itens visíveis, mantendo todos os nós e relações
  no conjunto de dados pesquisável. Os nomes são estruturais, não classificações semânticas
  confirmadas. O HTML e o relatório usam o grafo reclusterizado em cópia, sem reescrever o
  `graph.json` original. A assinatura combina o hash do grafo e do exportador; versões
  antigas são regeneradas mesmo quando o código não muda. Se falhar, preservar as saídas
  anteriores e avisar sobre a possível defasagem. `GRAPHIFY_VIZ_NODE_LIMIT=0` desativa o HTML;
  um limite positivo menor que 24 reduz os itens por página.
- Versionar por padrão apenas `graphify-out/graph.json`, `graphify-out/GRAPH_REPORT.md` e
  `graphify-out/graph.html`, junto com a documentação Markdown, para reutilização pela equipe e
  em outras máquinas. O preparador migra a antiga regra exata `/graphify-out/` no `.gitignore`
  documental e mantém ignorado o restante da pasta (cache, manifest, assinaturas locais, temporários
  e futuras saídas auxiliares). Preservar outras regras do projeto; se um artefato continuar ignorado,
  informar a restrição. Não forçar a inclusão com `git add -f`. O `.gitignore` não remove arquivos
  já rastreados; identificar auxiliares rastreados e solicitar decisão antes de desindexá-los.
- Antes de versionar os três artefatos, conferir tamanho, conteúdo, caminhos, exclusões e política
  de distribuição do projeto. O preparador alerta para arquivos acima de 50 MiB e exclusões remanescentes.
  Não incluir dados sensíveis ou artefatos vedados pela política local; não publicar código/grafos
  internos em repositório público sem autorização. Não executar commit/push pelo preparador.
- Após um clone ou pull, usar as notas Markdown e o grafo recebido. A ausência de caches e da
  assinatura local `.visual-state.json` é esperada; o próximo preparo revalida a extração e a
  visualização na máquina atual. Confirmar que o grafo corresponde ao código antes de confiar nele.
- Para consulta humana, abrir `docs/` ou `documentation/` como um vault no Obsidian e abrir
  `graphify-out/graph.html` no navegador. O HTML contém CSS, JavaScript e os dados do próprio
  grafo, sem CDN ou acesso de rede. Não publicar o grafo interno sem autorização.
- Validar relações contra o código e testes. Em erro, integração pendente, bloqueio concorrente ou grafo
  obsoleto, informar a limitação e seguir por pesquisa direta. Não escalar permissões nem ativar APIs pagas.

## Encerrar uma alteração

1. Comparar o comportamento anterior ao resultado, separadamente em cada repositório afetado.
   A mera presença de Markdown antigo não comprova atualização. Reconciliar as notas normativas
   existentes com o diff, contratos e testes, atualizando conteúdo e estado pertinentes. Se a pasta
   documental não existia, inicializar as três notas padrão ou equivalentes definidos pelo projeto.
   Datas, metadados, formatação, notas arquivadas e Graphify gerado não substituem a atualização do
   conteúdo. Quando não houver impacto documental, justificar com os documentos consultados e
   evidências do código; não criar alterações artificiais. Registrar comandos executados e distinguir
   testes pendentes. O hook Stop compara os inventários e pede uma revisão se detectar código alterado
   sem evidência de atualização do corpo das notas ou com Graphify ausente/obsoleto; não avalia
   semanticamente o conteúdo nem cria arquivos por conta própria.
2. Para decisões duradouras, registrar em `decisions/` contexto, alternativas rejeitadas e motivos, escolha,
   consequências e evidência. Marcar decisões substituídas e ligar à sucessora. Manter detalhes no módulo
   correspondente e resumir o estado sem acumular transcrições ou logs.
3. Conferir destinos e âncoras dos links alterados, navegação pelo índice e ausência de segredos no diff.
   Se o código mudou e o grafo não foi atualizado, indicar possível defasagem quando ela afetar a análise.
4. Informar o que mudou, o que foi validado e o próximo passo verificável. Evitar reescrever notas sem mudança real.
