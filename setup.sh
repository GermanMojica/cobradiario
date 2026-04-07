#!/bin/bash
set -e
GREEN='\033[0;32m'; BLUE='\033[0;34m'; YELLOW='\033[1;33m'; RED='\033[0;31m'; NC='\033[0m'
echo -e "${BLUE}╔════════════════════════════════════════╗"
echo -e "║   CobraDiario v2 — Setup macOS         ║"
echo -e "╚════════════════════════════════════════╝${NC}"

echo -e "\n${YELLOW}[1/5] Verificando dependencias...${NC}"
for cmd in python3 node npm; do
  command -v $cmd &>/dev/null && echo -e "${GREEN}✓ $cmd: $(${cmd} --version 2>&1 | head -1)${NC}" || { echo -e "${RED}✗ $cmd no encontrado${NC}"; exit 1; }
done

echo -e "\n${YELLOW}[2/5] Backend Python...${NC}"
cd backend
[ ! -d "venv" ] && python3 -m venv venv && echo -e "${GREEN}✓ venv creado${NC}" || echo -e "${GREEN}✓ venv existente${NC}"
source venv/bin/activate
pip install --upgrade pip --quiet
pip install -r requirements.txt --quiet
echo -e "${GREEN}✓ Dependencias instaladas${NC}"
if [ ! -f ".env" ]; then
  SECRET=$(python3 -c "import secrets; print(secrets.token_hex(32))")
  cat > .env << EOF
SECRET_KEY=${SECRET}
ALGORITHM=HS256
ACCESS_TOKEN_EXPIRE_MINUTES=480
DATABASE_URL=sqlite+aiosqlite:///./cobradiario.db
CORS_ORIGINS=["http://localhost:4321","http://127.0.0.1:4321"]
EOF
  echo -e "${GREEN}✓ .env creado${NC}"
fi
deactivate; cd ..

echo -e "\n${YELLOW}[3/5] Frontend Node...${NC}"
cd frontend
[ ! -d "node_modules" ] && npm install --silent && echo -e "${GREEN}✓ Dependencias instaladas${NC}" || echo -e "${GREEN}✓ node_modules existente${NC}"
mkdir -p public/styles && cp src/styles/global.css public/styles/global.css
echo -e "${GREEN}✓ CSS copiado${NC}"
cd ..

echo -e "\n${YELLOW}[4/5] Scripts de inicio...${NC}"
cat > start-backend.sh << 'EOF'
#!/bin/bash
cd backend && source venv/bin/activate && uvicorn app.main:app --reload --host 0.0.0.0 --port 8000
EOF
chmod +x start-backend.sh

cat > start-frontend.sh << 'EOF'
#!/bin/bash
cd frontend && npm run dev
EOF
chmod +x start-frontend.sh

cat > start-all.sh << 'EOF'
#!/bin/bash
echo ""
echo "╔═════════════════════════════════════════╗"
echo "║     CobraDiario v2 — Iniciando...       ║"
echo "╠═════════════════════════════════════════╣"
echo "║  Backend:  http://localhost:8000        ║"
echo "║  Frontend: http://localhost:4321        ║"
echo "║  API Docs: http://localhost:8000/docs   ║"
echo "╚═════════════════════════════════════════╝"
echo ""
trap 'kill $(jobs -p) 2>/dev/null; exit' SIGINT SIGTERM EXIT
./start-backend.sh &
sleep 4
./start-frontend.sh &
wait
EOF
chmod +x start-all.sh
echo -e "${GREEN}✓ Scripts creados${NC}"

echo -e "\n${YELLOW}[5/5] Listo!${NC}"
echo -e "\n${GREEN}✅ Setup completado${NC}\n"
echo -e "${BLUE}══════════════════════════════════════${NC}"
echo -e "  Iniciar:  ${GREEN}./start-all.sh${NC}"
echo -e "  App:      http://localhost:4321"
echo -e "  API Docs: http://localhost:8000/docs"
echo -e "${YELLOW}  Admin:    admin / admin123${NC}"
echo -e "${BLUE}══════════════════════════════════════${NC}\n"
