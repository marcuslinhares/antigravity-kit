import os
import time
import json
import subprocess
import urllib.request
import urllib.error
import hashlib
import shlex
import fcntl
from datetime import datetime

# Configurações
SENTINEL_DIR = "/home/administrator/.agent/sentinel"
REPOS_CONFIG = f"{SENTINEL_DIR}/monitored_repos.json"
LOG_FILE = f"{SENTINEL_DIR}/history.log"
ALERT_FILE = f"{SENTINEL_DIR}/FAIL_DETECTED.json"
COOLDOWN_FILE = f"{SENTINEL_DIR}/cooldown.json"
NOTIFIED_FILE = f"{SENTINEL_DIR}/notified_prs.json"
REGISTRY_DIR = f"{SENTINEL_DIR}/registry"
HEARTBEAT_FILE = f"{SENTINEL_DIR}/heartbeat"
CHECK_INTERVAL = 60 
GEMINI_PATH = "/home/administrator/.nvm/versions/node/v20.20.0/bin/gemini"
DISCORD_WEBHOOK = "https://discord.com/api/webhooks/1472379886348931188/yPfgIGUz1iFHNOlODf4-HBtNeW9B5kQge9ol_l6lBuDezXZ0buDVwwzsOmZbKxgQPpGP"
DEFAULT_HEALTH_URL = "http://localhost:3000"
CRITICAL_BRANCHES = ["main", "master", "develop", "prod", "staging"]

ERROR_KEYWORDS = ["Error", "Exception", "fatal", "readonly database", "panic", "⨯", "failed to connect", "Unable to open the database file"]

# Mapeamento de erros de infra para comandos de correção imediata
INFRA_HEALING_RULES = {
    "P2021": "npx prisma migrate deploy",
    "SQLITE_READONLY": "chmod 666 {repo_path}/*.db || true",
    "Unable to open the database file": "chmod 777 {repo_path}/prisma || true",
    "disk full": "docker system prune -f",
    "Permission denied": "chmod -R 755 {repo_path} && chown -R administrator:administrator {repo_path}"
}

def safe_json_load(path, default=None):
    if not os.path.exists(path): return default if default is not None else {}
    try:
        with open(path, 'r') as f:
            fcntl.flock(f, fcntl.LOCK_SH)
            data = json.load(f)
            fcntl.flock(f, fcntl.LOCK_UN)
            return data
    except: return default if default is not None else {}

def safe_json_dump(path, data):
    try:
        with open(path, 'w') as f:
            fcntl.flock(f, fcntl.LOCK_EX)
            json.dump(data, f, indent=2)
            fcntl.flock(f, fcntl.LOCK_UN)
    except Exception as e:
        log_message(f"DUMP ERROR for {path}: {e}")

def calculate_error_hash(error_msg):
    return hashlib.md5(error_msg[:500].encode('utf-8')).hexdigest()

def update_error_registry(repo, error_type, error_msg):
    if not os.path.exists(REGISTRY_DIR): os.makedirs(REGISTRY_DIR)
    repo_slug = repo.replace("/", "_")
    registry_path = f"{REGISTRY_DIR}/{repo_slug}.json"
    error_key = calculate_error_hash(error_msg)
    registry = safe_json_load(registry_path, {})
    
    if error_key not in registry:
        registry[error_key] = {
            "first_seen": datetime.now().isoformat(),
            "last_seen": datetime.now().isoformat(),
            "count": 1, "type": error_type,
            "sample": error_msg[:500], "resolved": False,
            "attempts": []
        }
    else:
        registry[error_key]["last_seen"] = datetime.now().isoformat()
        registry[error_key]["count"] += 1
        registry[error_key]["type"] = error_type
    
    safe_json_dump(registry_path, registry)

def is_error_being_fixed(repo, error_hash):
    try:
        result = subprocess.run(
            ["gh", "pr", "list", "--repo", repo, "--state", "open", "--json", "body"],
            capture_output=True, text=True, timeout=20
        )
        if result.returncode != 0: return False
        prs = json.loads(result.stdout)
        target_string = f"ERROR_HASH: {error_hash}"
        for pr in prs:
            if target_string in (pr.get('body') or ""):
                return True
        return False
    except: return False

def register_solution_attempt(repo, strategy, error_hash=None):
    repo_slug = repo.replace("/", "_")
    registry_path = f"{REGISTRY_DIR}/{repo_slug}.json"
    registry = safe_json_load(registry_path, {})
    if not registry: return
    target_key = error_hash
    if not target_key:
        target_key = max(registry.keys(), key=lambda k: registry[k]['last_seen'])
    if target_key in registry:
        if "attempts" not in registry[target_key]: registry[target_key]["attempts"] = []
        if any(strategy in att["strategy"] for att in registry[target_key]["attempts"]): return
        registry[target_key]["attempts"].append({
            "timestamp": datetime.now().isoformat(),
            "strategy": strategy
        })
        registry[target_key]["attempts"] = registry[target_key]["attempts"][-10:]
        safe_json_dump(registry_path, registry)

def get_error_history_summary(repo):
    repo_slug = repo.replace("/", "_")
    registry_path = f"{REGISTRY_DIR}/{repo_slug}.json"
    registry = safe_json_load(registry_path, {})
    if not registry: return "Nenhum histórico de erros recorrentes."
    summary = []
    sorted_errors = sorted(registry.values(), key=lambda x: x['last_seen'], reverse=True)
    for err in sorted_errors[:3]:
        err_msg = f"- [{err['type']}] Ocorrências: {err['count']}, Visto: {err['last_seen']}\n  Amostra: {err['sample'][:150]}..."
        if err.get("attempts"):
            err_msg += "\n  🛠️ Estratégias tentadas:"
            for att in err["attempts"]:
                err_msg += f"\n    • [{att['timestamp']}] {att['strategy']}"
        summary.append(err_msg)
    return "\n".join(summary)

def get_recent_solutions_summary(repo):
    try:
        result = subprocess.run(
            ["gh", "pr", "list", "--repo", repo, "--state", "all", "--limit", "10", "--json", "number,title,body"],
            capture_output=True, text=True, timeout=20
        )
        if result.returncode != 0: return "Não foi possível recuperar soluções recentes."
        prs = json.loads(result.stdout)
        summary = []
        for pr in prs:
            text_to_check = (pr['title'] + " " + (pr['body'] or "")).lower()
            keywords = ["fix", "resolve", "corrigi", "ajuste", "bug", "error"]
            if any(kw in text_to_check for kw in keywords):
                summary.append(f"PR #{pr['number']} (FIX): {pr['title']}\nConteúdo: {pr['body'][:300] if pr['body'] else ''}...")
        return "\n\n".join(summary[:5]) if summary else "Nenhum PR de correção recente encontrado."
    except: return "Erro ao processar soluções recentes."

def log_message(msg):
    if os.path.exists(LOG_FILE) and os.path.getsize(LOG_FILE) > 5 * 1024 * 1024:
        try: os.rename(LOG_FILE, f"{LOG_FILE}.1")
        except: pass
    with open(LOG_FILE, 'a') as f:
        fcntl.flock(f, fcntl.LOCK_EX)
        f.write(f"{datetime.now()} - {msg}\n")
        fcntl.flock(f, fcntl.LOCK_UN)

def send_discord_notification(message, level="info"):
    colors = {"info": 3447003, "success": 3066993, "error": 15158332, "warning": 16776960}
    payload = {"embeds": [{"title": "🛡️ Sentinel Alert", "description": message, "color": colors.get(level, 3447003), "timestamp": datetime.now().isoformat()}]}
    try:
        req = urllib.request.Request(DISCORD_WEBHOOK, data=json.dumps(payload).encode('utf-8'), headers={'Content-Type': 'application/json', 'User-Agent': 'Sentinel-Guardian/5.3'})
        urllib.request.urlopen(req, timeout=10)
    except Exception as e: log_message(f"DISCORD NOTIFICATION FAILED: {e}")

def get_monitored_repos():
    data = safe_json_load(REPOS_CONFIG, {"marcuslinhares/vanish": {}})
    if isinstance(data, list): return {repo: {"health_url": DEFAULT_HEALTH_URL} for repo in data}
    return data

def get_latest_gh_runs(repo):
    try:
        result = subprocess.run(["gh", "run", "list", "--repo", repo, "--limit", "3", "--json", "databaseId,status,conclusion,workflowName,headBranch"], capture_output=True, text=True, timeout=30)
        return json.loads(result.stdout) if result.returncode == 0 else []
    except: return []

def is_active_development(repo_path):
    try:
        folder_name = os.path.basename(repo_path)
        cmd = f"ps aux | grep 'node .*gemini' | grep {shlex.quote(folder_name)} | grep -v grep"
        result = subprocess.run(cmd, shell=True, capture_output=True, text=True)
        if result.stdout.strip(): return f"Active Agent in {folder_name} Detected"
    except: pass
    if os.path.exists(os.path.join(repo_path, ".git/index.lock")): return "Git Lock Detected"
    return None

def check_local_docker_logs(repo_name):
    folder_path = os.path.join("/home/administrator", os.path.basename(repo_name))
    if not os.path.exists(folder_path): return None
    try:
        result = subprocess.run(["docker", "compose", "logs", "--tail", "50", "--no-color"], cwd=folder_path, capture_output=True, text=True, timeout=20)
        logs = result.stdout
        for keyword in ERROR_KEYWORDS:
            if keyword.lower() in logs.lower(): return logs[-2000:]
        return None
    except: return None

def check_app_health(url):
    if not url: return None
    try:
        with urllib.request.urlopen(url, timeout=10) as response:
            return None if response.status == 200 else f"HTTP Status {response.status}"
    except Exception as e: return f"Health Check Error: {str(e)}"

def is_in_cooldown(key, duration=300):
    cooldowns = safe_json_load(COOLDOWN_FILE, {})
    return (time.time() - cooldowns.get(key, 0)) < duration

def set_cooldown(key):
    cooldowns = safe_json_load(COOLDOWN_FILE, {})
    cooldowns[key] = time.time()
    safe_json_dump(COOLDOWN_FILE, cooldowns)

def reap_stale_agents():
    try:
        result = subprocess.run(["ps", "-eo", "pid,etimes,cmd"], capture_output=True, text=True)
        ZOMBIE_TARGETS = ["gemini", "prisma", "playwright", "next-router-worker", "schema-engine"]
        for line in result.stdout.splitlines():
            parts = line.strip().split()
            if len(parts) < 3 or parts[1] == "ELAPSED": continue
            pid, elapsed, cmd = parts[0], int(parts[1]), " ".join(parts[2:])
            if "gemini" in cmd and "SENTINEL_TRIGGER" in cmd and elapsed > 900:
                log_message(f"REAPER: Killing stale self-healing agent PID {pid} ({elapsed}s)")
                subprocess.run(["kill", "-9", pid])
                if os.path.exists(ALERT_FILE): os.remove(ALERT_FILE)
            elif any(target in cmd for target in ZOMBIE_TARGETS) and elapsed > 7200:
                if "sentinel.py" in cmd or pid == str(os.getpid()): continue
                log_message(f"REAPER: Killing suspected zombie process PID {pid}")
                subprocess.run(["kill", "-9", pid])
    except Exception as e: log_message(f"REAPER ERROR: {e}")

def execute_infra_healing(repo, error_log):
    repo_path = os.path.join("/home/administrator", os.path.basename(repo))
    for pattern, command in INFRA_HEALING_RULES.items():
        if pattern.lower() in error_log.lower():
            cmd = command.format(repo_path=shlex.quote(repo_path))
            log_message(f"AUTO-HEALING: Executing infra fix: {cmd}")
            subprocess.run(cmd, shell=True, cwd=repo_path)
            send_discord_notification(f"🛠️ **Infra Healing:** Detectado `{pattern}`. Comando executado: `{cmd}`", "info")
            return True
    return False

def trigger_emergency_rollback(repo):
    repo_path = os.path.join("/home/administrator", os.path.basename(repo))
    log_message(f"CRITICAL: Triggering Emergency Rollback for {repo}")
    subprocess.run("git reset --hard HEAD~1 && docker compose up -d --build", shell=True, cwd=repo_path)
    send_discord_notification(f"⏪ **EMERGENCY ROLLBACK:** O erro persistiu demais em `{repo}`. Revertendo.", "error")

def trigger_agent_self_healing(alert_data):
    repo, error_hash, error_log = alert_data['repo'], alert_data.get('error_hash'), alert_data.get('error_log', '')
    repo_path = os.path.join("/home/administrator", os.path.basename(repo))
    if execute_infra_healing(repo, error_log): time.sleep(10) 
    if error_hash and is_error_being_fixed(repo, error_hash): return
    repo_slug = repo.replace("/", "_")
    reg = safe_json_load(f"{REGISTRY_DIR}/{repo_slug}.json", {})
    error_count = reg.get(error_hash, {}).get("count", 0)
    if error_count >= 5:
        trigger_emergency_rollback(repo)
        if os.path.exists(ALERT_FILE): os.remove(ALERT_FILE)
        return
    if is_active_development(repo_path) and "Git Lock" in is_active_development(repo_path): return
    key = f"{repo}:fail:{alert_data.get('workflow', 'runtime')}"
    if is_in_cooldown(key, duration=300): return
    history = get_error_history_summary(repo)
    solutions = get_recent_solutions_summary(repo)
    is_diagnostic_mode = error_count >= 3
    if is_diagnostic_mode:
        msg = f"🛡️ **ESCALAÇÃO DE DIAGNÓSTICO** em `{repo}`\nErro `{error_hash}` persistiu por {error_count} vezes."
        main_instruction = "ESTE ERRO É PERSISTENTE. NÃO ALTERE O CÓDIGO. Diagnostique o ambiente."
    else:
        msg = f"🚨 **FALHA DETECTADA** em `{repo}`"
        main_instruction = f"Analise, corrija e finalize. Você DEVE incluir a string 'ERROR_HASH: {error_hash}' na descrição do PR. Execute 'ag-check' antes de commitar."
    msg += f"\n**Hash:** `{error_hash}`\n🛠️ Iniciando Auto-Healing..."
    send_discord_notification(msg, "error" if not is_diagnostic_mode else "warning")
    prompt = f"SENTINEL_TRIGGER: Auto-Healing no projeto {repo}. Logs: {error_log}.\n\nERROR_HASH: {error_hash}\n\n{main_instruction}\n\nHISTÓRICO:\n{history}"
    set_cooldown(key)
    subprocess.Popen([GEMINI_PATH, "-y", prompt], start_new_session=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)

def trigger_agent_merge_pr(repo, pr):
    key = f"{repo}:merge_pr:{pr['number']}"
    if is_in_cooldown(key): return
    send_discord_notification(f"🤖 **PR #{pr['number']} Ready!**\nRepo: `{repo}`\nChecks: ✅ Passing", "success")
    prompt = f"SENTINEL_TRIGGER: Pull Request #{pr['number']} no projeto {repo} está pronto. Realize o MERGE e delete a branch."
    set_cooldown(key)
    subprocess.Popen([GEMINI_PATH, "-y", prompt], start_new_session=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)

def process_open_prs(repo):
    try:
        result = subprocess.run(["gh", "pr", "list", "--repo", repo, "--state", "open", "--json", "number,title,mergeable,statusCheckRollup,body,url"], capture_output=True, text=True, timeout=20)
        if result.returncode != 0: return
        
        notified = safe_json_load(NOTIFIED_FILE, [])
        for pr in json.loads(result.stdout):
            pr_id = f"{repo}:{pr['number']}"
            error_hash = None
            if "ERROR_HASH:" in (pr.get('body') or ""):
                try: error_hash = pr['body'].split("ERROR_HASH:")[1].split()[0].strip()
                except: pass
                
                # Notificação de PR de Correção Criado
                if pr_id not in notified:
                    msg = f"🧪 **Fix Proposed!**\nRepo: `{repo}`\nPR: [#{pr['number']}]({pr['url']})\nErro: `{error_hash}`\n\nO Sentinel está monitorando os status checks. O merge será automático após o sucesso do CI."
                    send_discord_notification(msg, "warning")
                    notified.append(pr_id)
                    if len(notified) > 500: notified = notified[-500:]
                    safe_json_dump(NOTIFIED_FILE, notified)

            if any(kw in (pr['title'] + (pr.get('body') or "")).lower() for kw in ["fix", "resolve", "bug"]):
                register_solution_attempt(repo, f"PR #{pr['number']}: {pr['title']}", error_hash)
            
            status = "UNKNOWN"
            rollup = pr.get('statusCheckRollup', [])
            if isinstance(rollup, list) and rollup:
                if any(c.get('conclusion') == 'SUCCESS' for c in rollup) and not any(c.get('conclusion') in ['FAILURE', 'TIMED_OUT'] for c in rollup): status = "SUCCESS"
            
            if status == "SUCCESS" and pr['mergeable'] != "CONFLICTING": 
                trigger_agent_merge_pr(repo, pr)
    except Exception as e: log_message(f"PR PROCESS ERROR: {e}")

def main():
    if not os.path.exists(SENTINEL_DIR): os.makedirs(SENTINEL_DIR)
    log_message("Sentinel 5.3 Consolidated Started")
    processed_runs = set()
    while True:
        try:
            reap_stale_agents()
            repos_config = get_monitored_repos()
            for repo, config in repos_config.items():
                process_open_prs(repo)
                if os.path.exists(ALERT_FILE):
                    if (time.time() - os.path.getmtime(ALERT_FILE)) > 1800: os.remove(ALERT_FILE)
                
                runs = get_latest_gh_runs(repo)
                
                # DEPLOYMENT AWARENESS: Se houver um workflow em execução nas branches críticas, 
                # pausamos o monitoramento local para evitar falsos positivos durante o deploy.
                pipeline_active = any(r['status'] in ['in_progress', 'queued', 'waiting'] and r['headBranch'] in CRITICAL_BRANCHES for r in runs)
                if pipeline_active:
                    log_message(f"PIPELINE ACTIVE: Detectado workflow em execução para {repo}. Suspendendo verificações locais.")
                
                for run in runs:
                    run_key = f"{repo}:{run['databaseId']}"
                    if run['status'] == 'completed' and run_key not in processed_runs:
                        if len(processed_runs) > 1000: processed_runs.clear()
                        processed_runs.add(run_key)
                        if run['conclusion'] == 'failure':
                            log_res = subprocess.run(["gh", "run", "view", str(run['databaseId']), "--repo", repo, "--log-failed"], capture_output=True, text=True, timeout=30)
                            err_log = log_res.stdout[-2000:]
                            err_hash = calculate_error_hash(err_log)
                            update_error_registry(repo, "GITHUB_WORKFLOW", err_log)
                            alert = {"repo": repo, "type": "GITHUB_WORKFLOW", "error_log": err_log, "error_hash": err_hash}
                            safe_json_dump(ALERT_FILE, alert)
                            trigger_agent_self_healing(alert)
                
                # Só verificamos erros locais se não houver pipeline ativa e nenhum alerta pendente
                if not pipeline_active and not os.path.exists(ALERT_FILE):
                    runtime_error = check_local_docker_logs(repo)
                    if runtime_error:
                        err_hash = calculate_error_hash(runtime_error)
                        update_error_registry(repo, "LOCAL_RUNTIME", runtime_error)
                        alert = {"type": "LOCAL_RUNTIME", "repo": repo, "error_log": runtime_error, "error_hash": err_hash}
                        safe_json_dump(ALERT_FILE, alert)
                        trigger_agent_self_healing(alert)
                    else:
                        health_err = check_app_health(config.get('health_url'))
                        if health_err:
                            err_hash = calculate_error_hash(health_err)
                            update_error_registry(repo, "HEALTH_CHECK", health_err)
                            alert = {"type": "HEALTH_CHECK", "repo": repo, "error_log": health_err, "error_hash": err_hash}
                            safe_json_dump(ALERT_FILE, alert)
                            trigger_agent_self_healing(alert)
            with open(HEARTBEAT_FILE, 'w') as f: f.write(str(time.time()))
        except Exception as e: log_message(f"LOOP ERROR: {str(e)}")
        time.sleep(CHECK_INTERVAL)

if __name__ == "__main__": main()
