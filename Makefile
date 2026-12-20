.DEFAULT_GOAL := help
.PHONY: dedupe-codex preview-dedupe doctor help update update-codex update-claude

REPO ?= https://github.com/marcondesnilson/codex-skills.git
REF ?= main
CODEX_DIR ?= $(HOME)/.agents/skills
CLAUDE_DIR ?= $(if $(CLAUDE_CONFIG_DIR),$(CLAUDE_CONFIG_DIR),$(HOME)/.claude)/skills

PROJECT ?= $(CURDIR)

help:
	@echo 'make preview-dedupe Simula o arquivamento das duplicatas do Codex'
	@echo 'make dedupe-codex  Arquiva duplicatas do Codex com backup'
	@echo 'make doctor         Lista possíveis duplicidades por agente'
	@echo 'make update         Atualiza as skills do Codex e do Claude Code'
	@echo 'make update-codex   Atualiza apenas o Codex'
	@echo 'make update-claude  Atualiza apenas o Claude Code'

preview-dedupe dedupe-codex:
	@test "$(CODEX_DIR)" = "$(HOME)/.agents/skills" || { echo 'CODEX_DIR personalizado'; exit 1; }
	@python3 scripts/dedupe-codex.py $(if $(filter dedupe-codex,$@),--apply)

doctor:
	@python3 scripts/skills-doctor.py "$(PROJECT)" "$(CODEX_DIR)" "$(CLAUDE_DIR)"

update update-codex update-claude:
	@set -eu; \
	test -n "$$HOME"; \
	tmp=$$(mktemp -d); \
	trap 'rm -rf "$$tmp"' EXIT; \
	git clone --quiet --depth 1 --branch "$(REF)" "$(REPO)" "$$tmp/source"; \
	status=0; \
	for dest in $(if $(filter update update-codex,$@),"$(CODEX_DIR)") $(if $(filter update update-claude,$@),"$(CLAUDE_DIR)"); do \
		printf 'Atualizando %s\n' "$$dest"; \
		python3 scripts/sync-skills.py --source "$$tmp/source" --destination "$$dest" --apply || status=$$?; \
	done; \
	exit "$$status"
