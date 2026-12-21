---
name: sonar-projects
description: Verificar sob demanda mudanças Git pendentes (padrão), New Code ou o projeto completo no SonarQube configurado, usando o MCP e as credenciais existentes do agente. Use para verificar Quality Gate, análise por branch ou PR, problemas, métricas, cobertura, duplicação e hotspots. Invocação explícita com $sonar-projects (Codex) ou /sonar-projects (Claude Code). Modos --pending, --new-code e --all; sem publicação ou correção por padrão, scanner apenas se solicitado.
---

# Verificação SonarQube

## Escolher o modo

Aceite apenas um modo explícito. Sem parâmetro, use **--pending**.

| Modo | Escopo |
| --- | --- |
| `--pending` | Mudanças locais ainda não commitadas (staged, unstaged e untracked) |
| `--new-code` | New Code da referência analisada no Sonar, segundo a definição vigente do servidor |
| `--all` | Análise remota completa do projeto selecionado |

Não substitua um modo pelo outro. `--branch` e `--pr` selecionam a referência remota; em
`--pending` servem somente como contexto, sem ampliar o diff local. Não há aprovação oficial
de Quality Gate das pendências até existir análise comprovadamente correspondente.

## Escopo e identificação

Execute a verificação apenas quando solicitada. Use o projeto atual ou os caminhos explicitamente indicados.
Em monorepos, identifique projetos Sonar distintos no escopo e apresente resultados separados. Não consulte
toda a instância nem projetos irmãos sem relação.

1. Leia as instruções e os índices documentais pertinentes. Verifique raiz do Git, branch atual e commit.
   Informe alterações locais, sem modificar arquivos.
2. Localize a configuração real: `sonar-project.properties`, workflows CI, Makefile, Gradle/Maven,
   outros manifests e documentação do projeto. Confirme `sonar.projectKey`, servidor e organização
   quando aplicável. Não presuma a chave a partir do nome da pasta.
3. Se não houver configuração ou a chave estiver ambígua, sinalize **NÃO CONFIGURADO** ou
   **INCONCLUSIVO** conforme a evidência. Se possível, use a busca do MCP limitada à chave ou ao nome
   identificado; somente aceite associação inequívoca. Não crie projetos ou configure o SonarQube.
4. Use a branch solicitada (`--branch <nome>`), PR explícito (`--pr <id>`) ou branch local quando
   disponível no Sonar. Descubra branches/PRs analisados. Não substitua silenciosamente uma branch
   ausente pela principal. Se só houver análise da principal, mostre-a separadamente, sem aprovar
   a branch atual. Opções de branch e PR são mutuamente exclusivas.

## Modo pending (padrão)

1. Execute o inventário de cada repositório Git pertinente usando o script da pasta instalada
   desta skill (resolver o caminho real), na raiz ou subpasta selecionada:
   `python3 -I <pasta-da-skill>/scripts/pending_git.py --project .`.
   Em workspace com repositórios/submódulos independentes, execute também nos repositórios
   afetados; deduplique raízes e não examine projetos irmãos não solicitados.
   O script lista status XY e caminhos Git, inclusive arquivos novos não ignorados e conflitos.
   Se não houver alterações pendentes no escopo, informe **SEM ALTERAÇÕES PENDENTES** e encerre
   sem analisar legado ou consultar o projeto inteiro.
2. Inspecione `git diff --cached --no-ext-diff --no-textconv` (index), `git diff --no-ext-diff --no-textconv`
   (worktree) e, quando HEAD existir, `git diff HEAD --no-ext-diff --no-textconv`, sempre limitando aos
   caminhos relevantes e mantendo a saída completa. Inspecione os arquivos não rastreados pertinentes.
   Considere exclusões do Sonar e linguagens configuradas; não envie segredos, binários ou dependências.
   Em renomes, relacione origem e destino; em exclusões revise o impacto sem enviar arquivo inexistente.
   Sem HEAD, use o index e os arquivos atuais. Conflitos não resolvidos impedem conclusão positiva.
3. Determine as linhas adicionadas/modificadas pelos hunks. Se index e worktree divergirem, identifique
   qual conteúdo foi analisado e o que iria ao commit se ele fosse feito agora; preserve ambas as versões.
   Não confunda remoção de linhas com ausência de impacto. Leia contexto necessário para entender o
   código e detectar regressões causadas pelas mudanças, sem exigir correção de dívida não relacionada.
4. Para arquivos elegíveis, prefira a análise local do Sonar disponibilizada pelo MCP/IDE conectado
   (por exemplo, `analyze_file_list` quando realmente disponível); use `analyze_code_snippet` se
   suportado e autorizado pelo MCP configurado. Para precisão, forneça o conteúdo completo do arquivo
   selecionado apenas ao analisador autorizado, filtrando conclusões ao diff e impactos demonstráveis.
   Não habilite análise avançada paga, não publique uma análise remota e não instale ferramentas
   automaticamente. Se a análise Sonar local não estiver disponível, use análise estática local
   já existente, quando puder executá-la sem escrita, e revisão do diff. Identifique a ferramenta
   e evidência; não chame revisão manual de resultado oficial SonarQube.
5. A consulta remota existente pode servir de referência para regras/perfil e issues de arquivos
   afetados, quando disponíveis. Não alegue que uma issue remota é nova nas pendências sem
   confirmar o código local. Não liste o inventário de problemas de arquivos fora do diff.
   Mesmo um gate remoto aprovado não comprova pendências analisadas.
6. Entregue contagem de arquivos, status staged/unstaged/untracked, achados dentro do diff com
   arquivo/linha, ferramenta, severidade/impacto, evidência e recomendação, cobertura da análise
   local e limitações. Classifique **SEM ACHADOS NAS PENDÊNCIAS ANALISADAS**, **ACHADOS NAS
   PENDÊNCIAS** ou **INCONCLUSIVO** conforme evidências. Resultados remotos são contexto separado;
   não declare o gate de alterações pendentes aprovado sem análise correspondente.

## Modos new-code e all

Em `--new-code`, consulte condições e métricas de New Code e restrinja issues ao período de
New Code da referência analisada (por exemplo, `inNewCodePeriod` quando suportado). Informe
a definição/baseline e não trate métricas Overall como New Code. Em `--all`, inclua também
Overall e issues de todo o projeto selecionado. Nos dois modos aplique as consultas abaixo.

## Consultar com a autenticação existente

Prefira o MCP SonarQube já registrado no agente. Descubra os nomes e parâmetros efetivamente disponíveis;
os exemplos das versões oficiais incluem `search_my_sonarqube_projects`, `list_branches`,
`list_pull_requests`, `get_project_quality_gate_status`, `search_sonar_issues_in_projects`,
`get_component_measures`, `search_security_hotspots` e `show_security_hotspot`.

Se o MCP não oferecer alguma consulta, use a Web API documentada da instância apenas quando houver
autenticação já disponível e autorizada no ambiente. Verifique a versão e os endpoints expostos pela
instância. Não exiba, copie ou solicite tokens já configurados, não leia arquivos de credenciais
para extrair segredos e não envie credenciais a servidor diferente do configurado. Se não houver
acesso, informe exatamente qual consulta ficou pendente. Nunca simule resultados.

## Evidências remotas

Aplicar integralmente aos modos remotos; em pending, consultar apenas o contexto necessário.

- Consulte o Quality Gate real para a chave e referência identificadas. Registre cada condição,
  limite, valor observado e resultado para New Code/Overall conforme o servidor.
- Consulte data e, se exposto, commit/revisão da última análise. Compare com o HEAD local e
  alterações não commitadas. Se não for possível comprovar correspondência, indique análise
  remota existente e estado local não validado. Data sozinha não demonstra igualdade de commits.
- Consulte issues abertas/relevantes, severidade ou impacto de qualidade, regras, caminho/linha e
  mensagens. Separe New Code de legado quando o servidor o permitir. Respeite paginação; relate
  totais e limite de detalhes efetivamente consultados. Priorize segurança, confiabilidade e
  manutenibilidade conforme a versão (categorias clássicas ou Multi-Quality Rule).
- Consulte hotspots pendentes/revisados quando disponíveis (ou issues de segurança nas versões que
  os migraram). Não marque como seguro ou revisado. Obtenha cobertura, duplicação, métricas de
  qualidade de código e condições de gate disponíveis; métricas ausentes são indisponíveis, não zero.
- Não altere issues, hotspots, Quality Profiles, Quality Gates, branches ou projeto. Não execute
  scanner, build, deploy, push ou commit na consulta padrão. Não atualize a documentação local
  em uma tarefa somente leitura.

## Nova análise opcional

Apenas quando o usuário pedir nova análise (por exemplo, `--scan`), verifique o scanner ou
pipeline existente do projeto, escopo, servidor e referência. A execução pode consumir recursos e
publicar resultados no SonarQube configurado. Um scanner normal pode analisar o projeto inteiro; em pending, delimite o relatório ao diff e deixe claro o escopo efetivo da análise. Reutilize o comando documentado/autorizado, sem
instalar scanners ou mudar a configuração por iniciativa própria. Não dispare workflow externo
sem autorização para esse disparo. Aguarde a tarefa de processamento da análise, consulte o gate
da análise concluída e não declare aprovação apenas pelo exit code de envio. Se não houver meios,
informe a limitação sem modificar configuração. Correções no código exigem solicitação específica.

## Entrega

Nos modos remotos, apresente uma tabela por projeto com chave, referência consultada, última análise, correspondência
com HEAD, Quality Gate (o valor/status do servidor) e cobertura/duplicação disponíveis. Em seguida,
liste condições reprovadas e achados prioritários com arquivo, linha, regra, impacto e recomendação.
Disponibilize o link retornado pelo Sonar quando possível, sem tokens ou parâmetros sensíveis.
Diferencie claramente **APROVADO PELO SONAR**, **REPROVADO PELO SONAR**, **SEM ANÁLISE**,
**NÃO CONFIGURADO** e **INCONCLUSIVO**. O status remoto é específico da versão analisada, não
constitui aprovação do código local sem evidência correspondente.

Referências de comportamento: [SonarQube MCP](https://docs.sonarsource.com/sonarqube-mcp-server),
[lista de ferramentas](https://github.com/SonarSource/sonarqube-mcp-server) e Web API da instância.
