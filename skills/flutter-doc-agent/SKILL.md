---
name: flutter-doc-agent
description: Use ao desenvolver, diagnosticar, documentar, compilar ou testar aplicações Flutter, incluindo Dart, Android com ADB, iOS, desktop, web, QA e manutenção segura de .dart_tool/flutter_build. Compatível com Codex e Claude Code.
---

# Desenvolvimento Flutter

Leia as instruções aplicáveis em AGENTS.md e CLAUDE.md. Combine com global-doc-agent quando disponível. Aplique somente ao aplicativo e ao fluxo envolvidos. Em monorepos, localize o pubspec.yaml com dependência do SDK Flutter e execute ali. Dart puro não ativa este fluxo.

## Antes de alterar

1. Confira alterações locais, versão fixada do SDK (inclusive FVM), plataformas, CI, flavors e comandos oficiais. Preserve o trabalho existente. Para documentação pura, dispense builds e manutenção.
2. Para builds ou QA, leia [controle de cache](references/cache.md). Use o mesmo gerenciador para ambos os agentes. Inspecione antes e depois, inclusive se a execução falhar. Use limpeza automática apenas em workspace exclusivo autorizado. Não instale hooks globais.
3. Registre comportamento inicial e escreva um teste que reproduza o defeito ou especifique a mudança. Faça a menor alteração, valide e refatore mantendo os testes verdes.

## Implementação

- Preserve arquitetura, injeção de dependências, roteamento, gerenciamento de estado e contratos existentes. Separe UI, regras e acesso a dados. Evite novas dependências sem justificar compatibilidade, licença e custo por plataforma.
- Respeite null safety e lints. Libere streams, timers e controllers, confira mounted após await antes de usar contexto. Cubra falhas, carregamento, vazio e repetição de ações.
- Para UI, combine frontend-doc-agent e frontend-visual-quality quando disponíveis. Aplique a referência de componentização do frontend: reutilize o design system e extraia widgets para unidades visuais e comportamentos independentes, mesmo quando específicos da tela. Preserve const, keys e estado quando aplicável. Teste escalas de texto, teclado, áreas seguras, contraste, semântica e tamanhos reais. Siga o design do projeto.
- Use como meta até 150 linhas por widget (revisão acima de 300) e 250 por tela (revisão acima de 400). Em arquivos novos ou tocados, extraia seções e lógica independente quando seguro; preserve rebuilds, foco, controllers e ciclo de vida. Justifique exceções e não refatore legado alheio ao fluxo.
- Para dados offline, teste reinício, migração, reconexão, conflitos e retentativas idempotentes. Isole dados por conta. Preserve filas pendentes. Nunca registre tokens ou dados pessoais, nem trate dart-define como cofre de segredos. Solicite permissões mínimas.
- Para desempenho, compare o mesmo cenário e dispositivo em profile. Meça frames, alocações e memória após ciclos repetidos. Investigue rebuilds, imagens e trabalho síncrono antes de otimizar.

## Validação e entrega

Siga [QA por plataforma](references/qa.md) e qa-projects para QA completo. Não substitua testes por limpeza ou reutilização de APK. Preserve gates, ambientes e escopo definidos pelo projeto. Atualize documentação vinculada e notas Obsidian existentes com antes/depois. Altere versão, changelog e build number conforme a política de release. Não publique nem faça commit implicitamente.

Informe SDK, alvo, comandos, resultados, limitações, métricas antes/depois e motivo de eventual manutenção adiada. Diferencie evidência de hipótese.
