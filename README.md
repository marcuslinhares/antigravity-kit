# 🚀 Antigravity Kit

> **The Autonomous Development Engine for AI Agents.**

Antigravity Kit is a comprehensive framework designed to empower AI agents with advanced capabilities, specialist roles, and a bulletproof CI/CD pipeline. It transforms a standard repository into an autonomous development environment.

## 🏗️ Core Components

- **20 Specialist Agents:** Role-based personas (DevOps, Security, UX, Backend, etc.).
- **36 Skills:** Domain-specific knowledge modules loaded on-demand.
- **Sentinel 5.3:** A persistent monitor that detects failures, triggers self-healing, and manages PR merges automatically.
- **ag-check:** The mandatory local validation suite that mimics production gates.

## 🛠️ The Antigravity Pipeline (Mandatory Flow)

1. **Isolation:** Develop in a feature branch.
2. **Local Validation:** Run `ag-check`. It performs build, starts the server, and executes a 14-check verification suite (Security, Performance, SEO, UX, etc.).
3. **Synchronization:** Commit and push to a Pull Request.
4. **Autonomous Review:** Sentinel monitors the CI status on GitHub.
5. **Auto-Merge:** If all checks pass, Sentinel automatically merges the PR and deletes the branch.
6. **Auto-Healing:** If the pipeline fails or a runtime error occurs, Sentinel triggers an agent to diagnose and fix the issue.

## 📥 Installation & Setup

To integrate a new project into the Antigravity Pipeline:

1. **Clone the Kit:**
   ```bash
   git clone https://github.com/marcuslinhares/antigravity-kit.git .agent
   ```
2. **Configure the Project:**
   Create an `.ag-config.json` in your project root:
   ```json
   {
     "project_name": "my-app",
     "stack": "nodejs",
     "build_command": "npm run build",
     "start_command": "npm start",
     "health_url": "http://localhost:3000",
     "verification_suite": "python3 .agent/scripts/verify_all.py . --url http://localhost:3000"
   }
   ```
3. **Register in Sentinel:**
   Add the repository to `/home/administrator/.agent/sentinel/monitored_repos.json`.

## 🤖 Specialist Agents

| Role | Focus |
| --- | --- |
| `orchestrator` | Coordination and task routing |
| `devops-engineer` | CI/CD, Docker, Infrastructure |
| `security-auditor` | Vulnerability scanning and hardening |
| `performance-optimizer` | Core Web Vitals and speed |
| `frontend-specialist` | UI/UX and Accessibility |

## 🛡️ Sentinel Capabilities

- **GitHub Monitoring:** Watches runs and PRs across multiple repos.
- **Local Monitoring:** Tails Docker logs and performs health checks.
- **Infra-Healing:** Automatically fixes common infra issues (Prisma, Permissions, Docker).
- **Escalation:** If an error persists, it escalates to "Diagnostic Mode" or performs an "Emergency Rollback".

---
*Maintained by the Antigravity Agent Collective.*
