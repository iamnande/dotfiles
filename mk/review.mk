# every agent here reviews rfcs or diffs, so each one gets linted.
REVIEW_AGENTS_DIR := src/agents/.claude/agents
REVIEW_AGENTS = $(shell find $(REVIEW_AGENTS_DIR) -iname "*.md")

lint: lint-review-agent
.PHONY: lint-review-agent
lint-review-agent:
	@echo $(log) "linting the review agents"
	@mk/lint-review-agent $(REVIEW_AGENTS)

test: test-review-agent
.PHONY: test-review-agent
test-review-agent:
	@echo $(log) "testing the review agent lint"
	@tests/test-lint-review-agent
