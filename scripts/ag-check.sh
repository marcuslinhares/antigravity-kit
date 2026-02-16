#!/bin/bash
set -e

# Cores para output
RED='\033[0;31m'
GREEN='\033[0;32m'
BLUE='\033[0;34m'
YELLOW='\033[1;33m'
NC='\033[0m' # No Color

echo -e "${BLUE}🚀 [Antigravity Check] Iniciando verificação de conformidade total via Suite Absoluta...${NC}"

# 0. Single Agent Lock (Concurrency Guard)
LOCK_FILE=".agent/AGENT_LOCK"
if [ -f "$LOCK_FILE" ]; then
    OLD_PID=$(cat "$LOCK_FILE")
    if ps -p "$OLD_PID" > /dev/null 2>&1; then
        echo -e "${RED}❌ [Antigravity Check] BLOQUEADO: Outro agente já está operando neste projeto (PID: $OLD_PID).${NC}"
        echo "🚨 O protocolo Single Agent Lock impede o desenvolvimento simultâneo para evitar conflitos."
        exit 1
    else
        echo -e "${YELLOW}⚠️ Removendo trava antiga (stale lock) do processo $OLD_PID...${NC}"
        rm -f "$LOCK_FILE"
    fi
fi

# Create new lock
mkdir -p .agent
echo $$ > "$LOCK_FILE"

# 1. Branch Protection Check
CURRENT_BRANCH=$(git rev-parse --abbrev-ref HEAD 2>/dev/null || echo "not-a-git-repo")
PROTECTED_BRANCHES="main master develop prod staging"

if [[ $PROTECTED_BRANCHES =~ $CURRENT_BRANCH ]]; then
    echo -e "${RED}❌ [Antigravity Check] ERRO: Você está na branch protegida '$CURRENT_BRANCH'.${NC}"
    echo "🚨 O protocolo exige desenvolvimento em branches secundárias com Pull Request."
    rm -f "$LOCK_FILE"
    exit 1
fi

# Detect project configuration
if [ -f ".ag-config.json" ]; then
    echo -e "${GREEN}⚙️  Configuração .ag-config.json detectada.${NC}"
    BUILD_CMD=$(jq -r '.build_command // "npm run build"' .ag-config.json)
    START_CMD=$(jq -r '.start_command // "npm start"' .ag-config.json)
    HEALTH_URL=$(jq -r '.health_url // "http://localhost:3000"' .ag-config.json)
    VERIFY_CMD=$(jq -r '.verification_suite // "python3 .agent/scripts/verify_all.py . --url http://localhost:3000"' .ag-config.json)
    STACK=$(jq -r '.stack // "unknown"' .ag-config.json)
else
    echo -e "${YELLOW}⚠️ Nenhum arquivo .ag-config.json encontrado. Usando defaults Node.js...${NC}"
    if [ ! -f "package.json" ]; then
        echo -e "${RED}❌ Nenhum projeto compatível detectado.${NC}"
        rm -f "$LOCK_FILE"
        exit 1
    fi
    BUILD_CMD="npm run build"
    START_CMD="npm start"
    HEALTH_URL="http://localhost:3000"
    VERIFY_CMD="python3 .agent/scripts/verify_all.py . --url http://localhost:3000"
    STACK="nodejs"
fi

echo -e "${GREEN}📦 Stack: $STACK detectada. Preparando ambiente para Full Verification...${NC}"

# 2. Build the project
echo -e "${YELLOW}🏗️  Executando comando de build: $BUILD_CMD ...${NC}"
if ! eval $BUILD_CMD; then
    echo -e "${RED}❌ Erro no Build!${NC}"
    rm -f "$LOCK_FILE"
    exit 1
fi

# 3. Start server in background
echo -e "${YELLOW}🌐 Iniciando servidor: $START_CMD ...${NC}"
eval $START_CMD > /dev/null 2>&1 &
SERVER_PID=$!

# Cleanup function to ensure server is killed and lock is removed
cleanup() {
    echo -e "${BLUE}🧹 Finalizando servidor (PID: $SERVER_PID) e removendo trava...${NC}"
    kill $SERVER_PID || true
    rm -f "$LOCK_FILE"
}
trap cleanup EXIT

# 4. Wait for server to be responsive
echo -e "${YELLOW}⏳ Aguardando servidor em $HEALTH_URL ...${NC}"
MAX_RETRIES=30
RETRY_COUNT=0
while ! curl -s $HEALTH_URL > /dev/null; do
    sleep 2
    RETRY_COUNT=$((RETRY_COUNT+1))
    if [ $RETRY_COUNT -ge $MAX_RETRIES ]; then
        echo -e "${RED}❌ Servidor não respondeu após 60 segundos.${NC}"
        exit 1
    fi
done

# 5. Run Full Verification Suite
echo -e "${YELLOW}🧪 Executando suite de verificação: $VERIFY_CMD ...${NC}"
eval $VERIFY_CMD

echo -e "${GREEN}✅ [Antigravity Check] SUCESSO ABSOLUTO! O código passou em todos os checks da suite completa.${NC}"
