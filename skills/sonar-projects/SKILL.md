---
name: sonar-projects
description: Consultar sob demanda o SonarQube já configurado para o projeto atual ou selecionado, usando o MCP e as credenciais existentes do agente. Use para verificar Quality Gate, análise por branch ou PR, problemas, métricas, cobertura, duplicação e hotspots. Invocação explícita com $sonar-projects (Codex) ou /sonar-projects (Claude Code). Consulta somente leitura por padrão; nova análise apenas se solicitada.
---

# Verificação SonarQube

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

## Evidências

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
publicar resultados no SonarQube configurado. Reutilize o comando documentado/autorizado, sem
instalar scanners ou mudar a configuração por iniciativa própria. Não dispare workflow externo
sem autorização para esse disparo. Aguarde a tarefa de processamento da análise, consulte o gate
da análise concluída e não declare aprovação apenas pelo exit code de envio. Se não houver meios,
informe a limitação sem modificar configuração. Correções no código exigem solicitação específica.

## Entrega

Apresente uma tabela por projeto com chave, referência consultada, última análise, correspondência
com HEAD, Quality Gate (o valor/status do servidor) e cobertura/duplicação disponíveis. Em seguida,
liste condições reprovadas e achados prioritários com arquivo, linha, regra, impacto e recomendação.
Disponibilize o link retornado pelo Sonar quando possível, sem tokens ou parâmetros sensíveis.
Diferencie claramente **APROVADO PELO SONAR**, **REPROVADO PELO SONAR**, **SEM ANÁLISE**,
**NÃO CONFIGURADO** e **INCONCLUSIVO**. O status remoto é específico da versão analisada, não
constitui aprovação do código local sem evidência correspondente.

Referências de comportamento: [SonarQube MCP](https://docs.sonarsource.com/sonarqube-mcp-server),
[lista de ferramentas](https://github.com/SonarSource/sonarqube-mcp-server) e Web API da instância.
