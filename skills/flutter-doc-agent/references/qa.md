# Validação Flutter

- Execute o formatador Dart nos arquivos alterados, flutter analyze, testes focados e a suíte exigida pela CI. Preserve regras SonarQube e cobertura. Teste regras com unitários, estados e acessibilidade com widgets e fluxos críticos com integração.
- Android físico — confira adb devices -l e flutter devices. Selecione explicitamente o serial autorizado. Execute flutter test integration_test/<teste>.dart -d <serial> ou o runner do projeto. Verifique instalação, início a frio, retorno do segundo plano, permissões e falha de rede. Colete apenas logs relevantes do app, sem dados sensíveis. Não limpe dados do dispositivo. Diferencie emulador de hardware real.
- iOS — valide Xcode e assinatura no macOS, selecione o destino e teste permissões e retomada. Registre quando só houver simulador.
- Web e desktop — use o destino disponível, teste redimensionamento, teclado, foco e plugins específicos. Compile somente os alvos pertinentes. Informe plataformas indisponíveis.
- Em QA real, siga current/isolated de qa-projects. Verifique regressão do fluxo anterior, resultado persistido e logs. Não confunda compilação com teste funcional. Não altere dados reais para validar.
