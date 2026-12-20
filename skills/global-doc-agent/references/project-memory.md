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
  central, manter os módulos sob ele. Não replicar o estado entre pastas.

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

## Consultar Graphify quando agregar informação

Para dependências entre módulos ou impacto incerto, consultar o grafo local se disponível e atualizado.
Verificar a origem e a revisão dos dados. Confirmar relações no código e nos testes, inclusive chamadas dinâmicas.
Sem grafo confiável, pesquisar símbolos, importações, rotas e testes diretamente. Não bloquear a tarefa.

Para geração autorizada, conferir a versão, opções e exclusões locais. Na raiz do escopo, definir antes de iniciar
o processo que executa Graphify, ajustando a primeira linha à pasta escolhida:

```sh
DOC_DIR=docs
export GRAPHIFY_OUT="$PWD/$DOC_DIR/graphify-out"
```

Usar o mesmo destino para leitura e escrita. Conferir suporte a `GRAPHIFY_OUT` e ao modo incremental antes de
atualizar. Se a integração ignorar o destino, usar a busca direta. Excluir a própria saída da análise e manter
`graphify-out/` fora do Git, por exemplo com essa entrada no `.gitignore` dentro da pasta documental.
Não indexar segredos, dados privados ou arquivos alheios ao escopo. Não instalar dependências, ativar hooks,
enviar fontes a serviços externos ou consumir APIs pagas por iniciativa própria.

## Encerrar uma alteração

1. Comparar o comportamento anterior ao resultado. Atualizar apenas as notas afetadas e o estado se houver
   avanço, bloqueio ou mudança de próxima ação. Registrar comandos executados e distinguir testes pendentes.
2. Para decisões duradouras, registrar em `decisions/` contexto, alternativas rejeitadas e motivos, escolha,
   consequências e evidência. Marcar decisões substituídas e ligar à sucessora. Manter detalhes no módulo
   correspondente e resumir o estado sem acumular transcrições ou logs.
3. Conferir destinos e âncoras dos links alterados, navegação pelo índice e ausência de segredos no diff.
   Se o código mudou e o grafo não foi atualizado, indicar possível defasagem quando ela afetar a análise.
4. Informar o que mudou, o que foi validado e o próximo passo verificável. Evitar reescrever notas sem mudança real.
