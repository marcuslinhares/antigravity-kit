# 🚀 Antigravity Kit

**The Autonomous Development Engine for AI Agents.**

Framework completo para capacitar agentes de IA com capacidades avançadas, papéis especializados e um pipeline CI/CD robusto. Transforma um repositório padrão em um ambiente de desenvolvimento autônomo.

## 🏗️ Componentes Principais

- **20 Agentes Especialistas:** Personas baseadas em papéis (DevOps, Security, UX, Backend, etc.)
- **36 Skills:** Módulos de conhecimento específicos carregados sob demanda
- **Sentinel 5.3:** Monitor persistente que detecta falhas, aciona auto-cura e gerencia merges de PR automaticamente
- **ag-check:** Suite de validação local obrigatória que simula os gates de produção

## 🛠️ Pipeline Antigravity (Fluxo Obrigatório)

1. **Isolamento:** Desenvolva em uma feature branch
2. **Validação Local:** Execute `ag-check` — build, start do servidor e 14 verificações (Security, Performance, SEO, UX, etc.)
3. **Sincronização:** Commit e push para um Pull Request
4. **Revisão Autônoma:** Sentinel monitora o status do CI no GitHub
5. **Auto-Merge:** Se todos os checks passam, Sentinel faz merge automático e deleta a branch
6. **Auto-Healing:** Se o pipeline falhar, Sentinel aciona um agente para diagnosticar e corrigir

## 📥 Instalação

```bash
git clone https://github.com/marcuslinhares/antigravity-kit.git .agent
```

Crie um `.ag-config.json` no seu projeto:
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

## 🤖 Agentes Especialistas

| Papel | Foco |
|---|---|
| `orchestrator` | Coordenação e roteamento de tarefas |
| `devops-engineer` | CI/CD, Docker, Infraestrutura |
| `security-auditor` | Scan de vulnerabilidades e hardening |
| `performance-optimizer` | Core Web Vitals e velocidade |
| `frontend-specialist` | UI/UX e Acessibilidade |

## 🛡️ Capacidades do Sentinel
- Monitoramento de runs e PRs no GitHub
- Monitoramento local de logs Docker e health checks
- Infra-healing automático (Prisma, Permissões, Docker)
- Escalation para "Diagnostic Mode" ou "Emergency Rollback"

## 🔗 Projetos Gerados
- [AutoLegal MicroSaaS](https://github.com/marcuslinhares/autolegal-microsaas) — Gerador de documentos legais via AI

---
*Maintained by the Antigravity Agent Collective.*
