# Cache compartilhado por Codex e Claude Code

Use Python 3.9+ na raiz do app. Nos exemplos, substitua G pelo caminho absoluto de scripts/flutter-cache-manager.py relativo à pasta desta skill. No Windows use py -3 se necessário. Não copie o script para o app.

- Diagnóstico inicial e final — `python3 G --status`
- Simulação — `python3 G --dry-run`
- Build coordenado sem exclusão — `python3 G --run flutter build apk --debug`
- Build com manutenção antes e depois — `python3 G --exclusive --run flutter build apk --debug`
- Limpeza pontual autorizada — `python3 G --clean --exclusive`

Passe opções do gerenciador antes de --run. Use o comando real do projeto em primeiro plano, inclusive FVM, sem processos destacados. Em projetos com scripts de QA próprios, envolva a chamada externa uma única vez. Não aninhe gerenciadores. Não execute flutter clean dentro do bloqueio.

## Exclusividade

O diretório .dart_tool/flutter-agent.lock é criado atomicamente pelos dois agentes. Se ocupado, aguarde a outra tarefa terminar. Após interrupção, confira processos, IDE e CI antes de remover manualmente um bloqueio vazio comprovadamente órfão. Não quebre bloqueios automaticamente.

O bloqueio é cooperativo. IDE, Gradle, CI e sessões externas podem ignorá-lo. Use --exclusive somente em workspace controlado, com autorização para manutenção e garantia de que nenhuma execução externa usa ou iniciará uso do cache durante o fluxo. Na dúvida, use apenas status e simulação. Não use em árvores compartilhadas não confiáveis, com montagens internas ou alterações concorrentes. Não há modo de forçar exclusão. Instalar a skill não agenda tarefas.

## Política

Somente diretórios de 32 caracteres hexadecimais minúsculos com app.dill entram na contagem. O tamanho é lógico em MiB. A modificação mais recente da pasta ou de seus arquivos aproxima a atividade, sem medir leituras. Proteja os 10 mais recentes. Entre os demais, remova os modificados há mais de 7 dias e, acima de 3072 MiB, os mais antigos até atingir 2048 MiB ou esgotar os elegíveis. A proteção prevalece. Ajustes por chamada com --keep, --days, --limit-mib e --target-mib. Preserve build/, lockfiles, SDK, dependências, caches globais e artefatos de entrega.

## Diagnóstico de crescimento

Em reprodução controlada compare três execuções idênticas, sem alterações paralelas. Registre quantidade, MiB, duração e hashes novos. Compare separadamente com o comando real de QA. Verifique mudanças em engine, diretório de saída, target, flavor e defines gerados pela IDE ou pipeline. Compare nomes e valores redigidos sem divulgar segredos. debug_android_application.stamp indica Android debug e não identifica quem iniciou a compilação. Não atribua a causa sem reproduzir. Prefira hot reload quando suficiente e builds incrementais. Reutilize binários somente com código, recursos, configuração e destino comprovadamente compatíveis.
