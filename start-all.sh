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
