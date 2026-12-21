.DEFAULT_GOAL := help
.PHONY: sonar sonar-codex sonar-claude docs-visual rtk-status rtk-remove rtk-install rtk-stats self-test hooks-install hooks-remove hooks-status dedupe-codex preview-dedupe doctor help update update-codex update-claude

REPO ?= https://github.com/marcondesnilson/codex-skills.git
REF ?= main
CODEX_DIR ?= $(HOME)/.agents/skills
CLAUDE_DIR ?= $(if $(CLAUDE_CONFIG_DIR),$(CLAUDE_CONFIG_DIR),$(HOME)/.claude)/skills

PROJECT ?= $(CURDIR)
DOCS_DIR ?=
SONAR_AGENT ?= codex
SONAR_MODE ?= pending
SONAR_BRANCH ?=
SONAR_PR ?=

help:
	@echo 'make sonar PROJECT=/caminho/do/projeto [SONAR_AGENT=codex|claude]  Consulta SonarQube (SONAR_MODE=pending|new-code|all)'
	@echo 'make sonar-codex / sonar-claude PROJECT=/caminho/do/projeto        Consulta pelo agente escolhido'
	@echo 'make docs-visual PROJECT=/caminho/do/projeto  Atualiza o grafo e a visualização'
	@echo 'make rtk-status     Verifica instalação e hooks do RTK'
	@echo 'make rtk-stats      Exibe economia estimada do RTK'
	@echo 'make rtk-install    Registra hooks RTK nos dois agentes'
	@echo 'make rtk-remove     Retira nossos hooks RTK'
	@echo 'make self-test      Testa a governança documental em ambiente temporário'
	@echo 'make hooks-status   Verifica o registro dos hooks de documentação'
	@echo 'make hooks-install  Registra hooks das skills já sincronizadas'
	@echo 'make hooks-remove   Retira os registros de documentação'
	@echo 'make preview-dedupe Simula o arquivamento das duplicatas do Codex'
	@echo 'make dedupe-codex  Arquiva duplicatas do Codex com backup'
	@echo 'make doctor         Lista possíveis duplicidades por agente'
	@echo 'make update         Atualiza as skills do Codex e do Claude Code'
	@echo 'make update-codex   Atualiza apenas o Codex'
	@echo 'make update-claude  Atualiza apenas o Claude Code'

preview-dedupe dedupe-codex:
	@test "$(CODEX_DIR)" = "$(HOME)/.agents/skills" || { echo 'CODEX_DIR personalizado'; exit 1; }
	@python3 scripts/dedupe-codex.py $(if $(filter dedupe-codex,$@),--apply)

hooks-install hooks-remove hooks-status:
	@python3 -I scripts/manage-hooks.py $(@:hooks-%=%) codex "$(CODEX_DIR)"
	@python3 -I scripts/manage-hooks.py $(@:hooks-%=%) claude "$(CLAUDE_DIR)"

rtk-install rtk-remove rtk-status:
	@python3 -I scripts/manage-rtk.py $(@:rtk-%=%) codex "$(CODEX_DIR)"
	@python3 -I scripts/manage-rtk.py $(@:rtk-%=%) claude "$(CLAUDE_DIR)"

rtk-stats:
	@python3 -I scripts/manage-rtk.py stats

docs-visual:
	@cd "$(PROJECT)" && python3 -I "$(CURDIR)/skills/global-doc-agent/scripts/prepare_graphify.py" $(if $(DOCS_DIR),--docs "$(DOCS_DIR)") --refresh-visual

sonar sonar-codex sonar-claude:
	@python3 -I scripts/check-sonar.py --agent "$(if $(filter sonar-codex,$@),codex,$(if $(filter sonar-claude,$@),claude,$(SONAR_AGENT)))" --project "$(PROJECT)" --mode "$(SONAR_MODE)" $(if $(SONAR_BRANCH),--branch "$(SONAR_BRANCH)") $(if $(SONAR_PR),--pr "$(SONAR_PR)")

self-test:
	@python3 -I tests/test_documentation_hook.py
	@python3 -I tests/test_rtk.py
	@python3 -I tests/test_graphify_visual.py
	@python3 -I tests/test_sonar_command.py
	@python3 -I tests/test_sonar_pending.py

doctor: hooks-status rtk-status
	@python3 scripts/skills-doctor.py "$(PROJECT)" "$(CODEX_DIR)" "$(CLAUDE_DIR)"

update update-codex update-claude:
	@set -eu; \
	test -n "$$HOME"; \
	tmp=$$(mktemp -d); \
	trap 'rm -rf "$$tmp"' EXIT; \
	git clone --quiet --depth 1 --branch "$(REF)" "$(REPO)" "$$tmp/source"; \
	status=0; \
	for agent in $(if $(filter update update-codex,$@),codex) $(if $(filter update update-claude,$@),claude); do \
		case "$$agent" in codex) dest="$(CODEX_DIR)";; claude) dest="$(CLAUDE_DIR)";; esac; \
		printf 'Atualizando %s\n' "$$dest"; \
		python3 scripts/sync-skills.py --source "$$tmp/source" --destination "$$dest" --apply && \
		python3 -I scripts/manage-hooks.py install "$$agent" "$$dest" && \
		python3 -I scripts/manage-rtk.py install "$$agent" "$$dest" || status=$$?; \
	done; \
	exit "$$status"
