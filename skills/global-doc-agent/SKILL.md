---
name: global-doc-agent
description: Coordenar governança transversal, documentação, segurança e qualidade incremental em projetos e monorepos. Use para inicializar ou retomar contexto, manter memória Markdown/Obsidian, preparar Graphify automaticamente, quando citada no AGENTS.md ou CLAUDE.md ou ao implementar ou revisar mudanças que exijam consistência entre código, contratos, operação e documentação; consulte especialistas para implementação por stack.
---

# Global: governança transversal

Definir **o que** o projeto precisa considerar ou possuir. Skills especializadas definem **como** implementar na
tecnologia existente. Esta skill coordena leitura, decisões e validação; não é um runtime de agentes nem executa
outras skills automaticamente. Instalar a pasta completa, incluindo `references/`.

## Princípios obrigatórios

- Quando citada no `AGENTS.md` ou `CLAUDE.md` aplicável, cumprir esta skill em toda tarefa desse escopo.
- Antes de editar, consultar documentação e confirmar o contrato no código, configuração e comportamento disponíveis.
- Em projeto existente, atuar somente no fluxo tocado e dependências/contratos diretamente necessários. Não auditar,
  refatorar, modernizar ou corrigir legado não relacionado. Dívida incidental fica intacta, salvo impedimento real.
- Em projeto novo, aplicar os requisitos pertinentes desde a base dentro do pedido. Padronização não autoriza reescrita.
- Antes de adicionar pacote, arquitetura ou padrão, verificar stack, recursos nativos e convenções existentes;
  preferir consistência e exigir benefício concreto. Refatoração ampla exige justificativa e escopo autorizado.
- Nunca expor segredos em código, logs, documentação ou cliente. Separar informação de usuário de diagnóstico interno.
- Código criado/alterado segue Clean as You Code: sem introduzir ou agravar bugs, vulnerabilidades, smells, complexidade
  ou duplicação evitáveis. Respeitar Quality Profile/Gate reais; nunca mascarar achados com `NOSONAR`, supressões,
  exclusões artificiais ou redução de exigências. Não afirmar aprovação de validação não executada.
- Cumprir obrigações reais de privacidade e licenciamento; não inventar conformidade jurídica nem exigir divulgação pública
  de informação que pode ser entregue por canal restrito. Não coletar dados só para preencher um padrão.
- Validar o resultado proporcionalmente ao risco e atualizar documentação afetada. Não concluir com falha conhecida
  introduzida pela tarefa ou requisito essencial não atendido.

## Classes de regra e hierarquia

- **Obrigatório sempre:** princípios acima, determinar escopo, avaliar impactos e relatar evidências/limitações reais.
- **Obrigatório quando aplicável:** cumprir quando o gatilho existir no fluxo afetado. Uma vez aplicável, não é opcional.
- **Recomendado:** adotar quando houver benefício para o produto; não bloqueia sozinho a entrega.

Classificar por evidência. Não produzir uma matriz extensa para toda tarefa; justificar não aplicabilidade apenas quando
não for óbvia ou quando dispensar um requisito esperado. Lacunas de produto fora do pedido não autorizam implantá-las.

A hierarquia real de instruções do ambiente prevalece: esta skill não eleva arquivos locais acima de instruções de
sistema/desenvolvedor ou do pedido explícito. Dentro das regras do projeto:

1. Respeitar requisitos explícitos, `AGENTS.md`/`CLAUDE.md` aplicáveis e restrições de segurança, integridade e privacidade.
2. Preservar contratos, arquitetura e convenções locais documentadas e confirmadas no fluxo real.
3. Aplicar requisitos globais; especializações detalham a implementação e não dispensam o requisito transversal.
4. Usar padrões da stack onde não houver decisão local; recomendações opcionais ficam por último.

Não usar costume inseguro como justificativa de compatibilidade. Diante de conflito, seguir a instrução de maior
prioridade, informar o impacto e resolver no menor escopo. Pedir decisão somente se faltar informação/autoridade
indispensável; continuar o trabalho independente. Documentação divergente deve ser corrigida com base em evidência.

## Fluxo obrigatório

1. Identificar os projetos afetados. Em cada escopo, usar a pasta documental indicada pelo projeto ou a já existente
   (`docs/` ou `documentation/`). Ler índice/MOC, contexto e estado atuais quando disponíveis, depois só as notas
   relevantes. Sem índice, consultar README e código. Em retomadas, inicialização, análise de impacto ou atualização
   documental, seguir [Memória do projeto](references/project-memory.md).
   Na inicialização, retomada ou primeira tarefa com escrita permitida em cada projeto, executar automaticamente
   o [preparo do Graphify](scripts/prepare_graphify.py) conforme a seção Graphify do guia acima. Executar na
   raiz real de cada repositório afetado, inclusive filhos e submódulos, e repetir após mudanças no código.
   Conferir os três artefatos na pasta documental de cada projeto. Na regularização explícita de documentação,
   fazê-lo mesmo sem alteração de código se escrita e indexação forem permitidas. Um grafo da raiz do
   workspace não substitui o do projeto. Esta instalação local específica é prevista pelo fluxo.
   Respeitar restrições do ambiente e do usuário. Falhas não bloqueiam o restante da tarefa.
2. Confirmar stack por manifests e estrutura: `artisan` + `composer.json`/dependências para Laravel,
   `pubspec.yaml`/SDK Flutter para Flutter, `package.json`/dependências e fontes para Node, React ou Vue.
   Não inferir pelo nome da pasta nem pela presença isolada de um arquivo.
3. Delimitar comportamento solicitado, contratos diretos, risco e impactos em UI, dados, dependências e operação.
   Consultar as referências acionadas abaixo antes de implementar; em correção pequena, carregar só as pertinentes.
4. Ler as skills especializadas disponíveis e aplicar a implementação ao padrão existente. Não reiniciar este fluxo
   por referências recíprocas: ler cada instrução uma vez e combinar responsabilidades.
5. Implementar incrementalmente; validar apenas projetos afetados com ferramentas existentes; corrigir falhas da mudança.
6. Atualizar docs quando mudar comportamento, configuração, arquitetura, API, deploy, requisitos, operação ou processo.
   Reconciliar notas existentes com o código e o diff final de cada projeto; a presença de Markdown antigo não
   comprova atualização. Atualizar conteúdo normativo e estado pertinente, não somente datas, metadados ou
   formatação. Manter índice/MOC coerente; editá-lo quando navegação, links ou resumo forem afetados.
   Quando não houver impacto documental, justificar com os documentos consultados e evidências concretas.
7. Aplicar [checklist final](references/final-checklist.md), comunicar resultado, evidências e pendências pertinentes.
   Avaliar versão/release quando houver gatilho; não fazer commit, push, instalação externa ou deploy por inferência.

Em múltiplos projetos, tratar implementação, validação e versão independentemente. Documentação específica fica no projeto;
raiz guarda governança e contratos realmente compartilhados. O inventário mínimo de Git e notas identifica
os escopos afetados; não realizar análise de código ou alterações em projetos irmãos sem relação com a tarefa.

## Referências: consultar pelo gatilho

Os detalhes são obrigatórios nos respectivos escopos; não carregar todas as referências em toda tarefa.

| Gatilho no escopo | Referência e decisão |
| --- | --- |
| Código criado/alterado ou revisão de diff | [Qualidade](references/quality-gates.md): categorias Sonar, testes e evidência |
| Entrada externa, auth, dados, configuração, dependência ou fronteira de confiança | [Segurança](references/security-baseline.md): controles pertinentes |
| Produto novo, UI, Sobre, versão exibida, suporte, erro ou novidades | [Governança do produto](references/application-governance.md): informação e experiência do usuário |
| Dependência/asset novo, atualizado, removido ou distribuição alterada | [Licenciamento](references/licensing.md): inventário e obrigações reais |
| Dados pessoais, tracking, fornecedor de dados ou contexto contratual alterado; produto novo | [Privacidade e termos](references/privacy-and-legal.md): necessidade e conteúdo factual |
| Sessão, visitas, analytics ou operação auditável; produto novo | [Tracking e auditoria](references/tracking-and-audit.md): avaliar necessidade e coletar minimamente |
| Logs, erros operacionais, monitoramento, infraestrutura/deploy; serviço novo | [Observabilidade](references/observability.md): sinais, health e acesso |
| Release solicitada, funcionalidade relevante, contrato, migration ou compatibilidade alterada | [Releases](references/release-management.md): SemVer, changelogs e implantação |
| Conclusão de qualquer tarefa | [Checklist final](references/final-checklist.md): selecionar itens e verificar Definition of Done |

## Integração com especialistas

- `frontend-doc-agent`: consultar ao tocar interface, inclusive Blade e mobile conforme o escopo dessa skill.
  Global exige UX, acessibilidade, estados, responsividade web e informação segura; frontend define componentes,
  tokens, temas, i18n e validação visual, preservando padrões existentes.
- `laravel-doc-agent`: consultar em código, configuração, testes e arquitetura Laravel; a especialização mantém
  Form Requests, Policies, Resources, controllers, auditoria, health e SSE. API pura não exige tela Sobre ou frontend.
- `commit-projects`: consultar suas regras de versão/revisão quando pertinente, mas executar o fluxo de commits somente
  por pedido explícito. Ler ou citar a skill não concede autorização; push exige pedido separado.
- `flutter-doc-agent`: consultar em apps com SDK Flutter no pubspec.yaml, inclusive builds, cache e QA. Se ausente, informar e seguir o fluxo disponível.
- Outras stacks: consultar skill pertinente somente se disponível. React, Vue, DevOps, banco, segurança e testes
  podem ganhar especialistas futuros; não presumir que já existem nem criar automaticamente.
- Sem especialista disponível, usar documentação e mecanismos reais do projeto, mantendo os requisitos globais;
  informar uma falta apenas se limitar a implementação. Não simular chamada de ferramenta ou delegação inexistente.

Consultar outra skill significa ler e aplicar suas instruções pelos recursos disponíveis no ambiente. Isso não implica
criar subagentes. Referências internas são relativas à pasta da skill; especialistas são resolvidos pelo catálogo instalado.
