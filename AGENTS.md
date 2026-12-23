# Agent Instructions for Forge

This repository ships with **pstack** (Lauren Tan's engineering skill stack, `v0.15.31`, MIT) committed under [`.agents/pstack/`](.agents/pstack/) and [`.agents/skills/`](.agents/skills/).

## Default Workflow for Every Task & PR

1. **Start with `poteto-mode`:** Read and follow [`.agents/skills/poteto-mode/SKILL.md`](.agents/skills/poteto-mode/SKILL.md) before designing, editing, or opening a PR.
2. **Read Forge boundaries:** Read [`.agents/pstack/FORGE.md`](.agents/pstack/FORGE.md) before running services, editing storage, or writing tests.
3. **Use your runtime adapter:**
   - Google Antigravity: [`.agents/pstack/ANTIGRAVITY_ADAPTER.md`](.agents/pstack/ANTIGRAVITY_ADAPTER.md) (and [`.agents/rules/pstack.md`](.agents/rules/pstack.md))
   - OpenAI Codex / cloud agents: [`.agents/pstack/CODEX_ADAPTER.md`](.agents/pstack/CODEX_ADAPTER.md)
4. **Apply the core engineering skills when relevant:**
   - Design before nontrivial changes: `architect`
   - Bug fixes & root causes: `principle-fix-root-causes`, `tdd`
   - Minimal, clean diffs: `principle-laziness-protocol`, `principle-boundary-discipline`, `principle-subtract-before-you-add`
   - Verification & evidence: `principle-prove-it-works`, `principle-test-behavior-not-implementation`, `show-me-your-work`
   - Codebase exploration & review: `how`, `why`, `interrogate`, `no-comments`

## Hard Rules for Cloud Agents Launching PRs

- **Do not modify or remove `.agents/pstack/` or `.agents/skills/`** unless explicitly asked.
- **Keep PRs small, cohesive, and verifiable.** Do not bundle unrelated refactors, dead-code sweeps, or formatting churn.
- **Preserve public interfaces, data safety, and real error visibility.** Never add silent `except Exception: pass` fallbacks, fake implementations, or hardcoded developer paths.
- **Isolate tests.** Do not mutate live `forge.db` or `outputs/edge_buffer.db` in new tests. Use temporary SQLite DB paths.
- **Prove it works before opening the PR:** Run relevant Python tests (`.venv/Scripts/python.exe -m unittest discover -s tests -p "test_*.py"` on Windows, or equivalent pytest/unittest in Linux) and frontend checks (`npm run lint` and `npm run build` inside `dashboard/`) when touched. Report actual command outputs — never claim untested paths are verified.
