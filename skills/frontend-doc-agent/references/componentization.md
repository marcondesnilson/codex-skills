# Componentização e coesão de interfaces

Aplicar antes de implementar e na revisão final de alterações de interface, em web, mobile
ou desktop. Usar os recursos de composição nativos da stack e as convenções já adotadas.

## Reutilizar e extrair desde a implementação

1. Consulte o design system, componentes globais, componentes da feature, tokens e padrões de
   estado existentes no fluxo afetado. Reutilize a unidade compatível antes de criar outra.
2. Planeje a composição da tela por responsabilidades. Use componentes sempre que houver
   uma unidade visual ou de interação identificável e independente, como cabeçalhos, filtros,
   formulários, seções de formulário, tabelas, células com comportamento próprio, cards,
   modais, painéis, paginação, navegação e estados de carregamento, vazio e erro.
3. Crie componentes locais da feature mesmo quando a unidade for usada uma única vez,
   se a extração simplificar a tela principal, permitir teste ou isolar comportamento próprio.
   Promova ao catálogo comum/design system apenas componentes de contrato genuinamente
   compartilhado, verificando os consumidores. Evite duplicar componentes por tela.
4. Mantenha páginas, rotas e telas como coordenadoras de composição, fluxo, navegação e
   integração de alto nível. Mova estado reutilizável, consultas, mutações, validações e
   transformação de dados a hooks, composables, controllers, view models, services ou
   utilitários, conforme a arquitetura existente. Componentes de apresentação recebem
   entradas tipadas e emitem ações claras. Preserve propriedade do estado, ciclo de vida
   e contratos de API. Não crie camadas novas só para preencher uma estrutura.
5. Prefira argumentos e props claros, tokens existentes e composição de componentes. Evite
   componentes com muitas variantes desconectadas, prop drilling excessivo, duplicação de
   markup e wrappers sem responsabilidade. Mantenha elementos triviais juntos quando
   a extração tornaria a leitura mais difícil.

Uma possível organização por feature (adaptar ao projeto):

```text
users/
  pages/UsersPage.tsx
  components/UsersTable.tsx
  components/UsersFilters.tsx
  components/UserForm.tsx
  components/UserDetails.tsx
  hooks/useUsers.ts
  services/users.service.ts
  types/users.types.ts
```

No Flutter, use widgets pequenos e coesos, especialmente para partes com ciclos distintos
de rebuild. Preserve keys, foco, controllers, estado, semântica e construtores const quando
aplicáveis. Não mova controllers ou estado entre widgets de forma que se perca edição ou
ciclo de vida. Em frameworks com SSR/hidratação, preserve os limites server/client existentes.

## Tamanho dos arquivos de interface

As faixas abaixo especializam a diretriz global. Conte linhas físicas no arquivo de origem
formatado (incluindo comentários e linhas em branco), para tornar a revisão consistente.

| Tipo de arquivo | Ideal | Limite de revisão |
| --- | ---: | ---: |
| Componente ou widget | 150 | 300 |
| Página, rota ou tela | 250 | 400 |
| Hook ou composable | 100 | 200 |
| Service, controller de estado ou view model de frontend | 200 | 300 |

- Para arquivos novos, planeje a divisão desde o início. Ao ultrapassar o limite de revisão,
  extraia responsabilidades independentes e reutilize componentes antes de concluir.
  Se ainda houver motivo técnico para manter o arquivo coeso, informe a exceção específica.
- Para arquivos existentes alterados, compare tamanho e responsabilidades antes/depois.
  Se o arquivo já superar o limite, priorize colocar a nova responsabilidade em unidades
  próprias e extrair partes diretamente afetadas quando for seguro. Evite agravar um
  componente/tela gigante com nova lógica ou markup que possa ser separado.
- Acima de 500 linhas, a avaliação de divisão no fluxo tocado é obrigatória. Acima de 800
  linhas, a permanência exige justificativa técnica clara conforme o Global. A existência de
  dívida fora do fluxo solicitado não autoriza refatoração em massa. Se a extração segura
  exigir escopo maior, registre a limitação e a oportunidade de refatoração.
- Não reduza linhas por compactar formatação, eliminar comentários úteis, criar arquivos
  intermediários sem propósito ou esconder código. Arquivos gerados, catálogos, configurações
  e agregadores podem exigir critérios próprios. Respeite as exceções justificadas do Global.
- As regras reais do SonarQube e os contratos do projeto continuam aplicáveis. Avalie também
  complexidade, coesão, acoplamento, duplicação, testabilidade e desempenho.

## Revisão final

- Nos arquivos de interface novos ou modificados, confira tamanho, responsabilidades e se
  as unidades existentes foram reutilizadas. Registre os componentes reutilizados/criados
  e exceções relevantes na entrega. Não gere relatório para arquivos não tocados.
- Valide contratos, eventos, estados assíncronos e erros, navegação, acessibilidade,
  responsividade e aparência renderizada do fluxo conforme as skills de QA aplicáveis.
- Teste os consumidores diretamente afetados quando um componente compartilhado for
  alterado. Preserve a API pública dos componentes, os contratos de backend e os padrões
  visuais do produto. Não introduza redesign ou mudanças de negócio por componentização.
