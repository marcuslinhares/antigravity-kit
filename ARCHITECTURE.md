# Antigravity Kit Architecture

> Comprehensive AI Agent Capability Expansion Toolkit

---

## ⚡ GOLDEN RULE: Development Pipeline
**MANDATORY FLOW:**
1. **Develop** in a separate branch.
2. **Validate** locally using `ag-check .` (Checklist Runner).
3. **Synchronize** via GitHub Pull Request.
4. **Autonomous Management:** The agent monitors CI results. If passed, it performs the merge and follows the deployment.
5. **Auto-Correction:** In case of CI failure, the agent investigates and fixes without human intervention.
6. **Deploy** via Automated Workflows (GHCR/Actions) - NEVER manually.

---

## 🛡️ Security Gates (Autonomous Mode)
- **Branch Protection:** Must be enabled manually on GitHub to enforce CI passing.
- **Quality Gate:** CI must include `npm audit`, `lint`, `test`, `build` and `E2E`.
- **Dependabot:** Weekly security updates for dependencies and actions.


Antigravity Kit is a modular system consisting of:

- **20 Specialist Agents** - Role-based AI personas
- **36 Skills** - Domain-specific knowledge modules
- **11 Workflows** - Slash command procedures

---

## 🏗️ Directory Structure

```plaintext
.agent/
├── ARCHITECTURE.md          # This file
├── agents/                  # 20 Specialist Agents
├── skills/                  # 36 Skills
├── workflows/               # 11 Slash Commands
├── rules/                   # Global Rules
└── scripts/                 # Master Validation Scripts
```
