#!/usr/bin/env bash
set -euo pipefail

URL_BASE="${1:-http://localhost:8000}"
VERSION_ESPERADA="${2:-}"

echo "1. Comprobando /health en $URL_BASE..."
for i in {1..15}; do
  if curl -fsS "$URL_BASE/health" > /tmp/health.json 2>/dev/null; then
    break
  fi
  sleep 1
done

cat /tmp/health.json
echo ""

grep -q '"estado":"ok"' /tmp/health.json || { echo "ERROR: /health no devuelve estado ok"; exit 1; }

if [ -n "$VERSION_ESPERADA" ]; then
  echo "2. Verificando versión esperada ($VERSION_ESPERADA)..."
  grep -q "\"version\":\"$VERSION_ESPERADA\"" /tmp/health.json || {
    echo "ERROR: La versión desplegada no coincide con $VERSION_ESPERADA"
    exit 1
  }
fi

echo "3. Probando petición válida a POST /consejo-tiempo..."
RESPUESTA_OK=$(curl -fsS -X POST "$URL_BASE/consejo-tiempo" \
  -H "Content-Type: application/json" \
  -d '{"ciudad": "Granada", "temperatura": 19}')

echo "$RESPUESTA_OK"
echo "$RESPUESTA_OK" | grep -q '"Granada"' || { echo "ERROR: Respuesta inesperada"; exit 1; }
echo "$RESPUESTA_OK" | grep -q '"request_id"' || { echo "ERROR: Falta request_id"; exit 1; }

echo "4. Comprobando que una entrada inválida devuelve 422..."
CODIGO_HTTP=$(curl -s -o /dev/null -w "%{http_code}" -X POST "$URL_BASE/consejo-tiempo" \
  -H "Content-Type: application/json" \
  -d '{"ciudad": "Granada", "temperatura": 999}')

if [ "$CODIGO_HTTP" != "422" ]; then
  echo "ERROR: Se esperaba 422 pero se recibió $CODIGO_HTTP"
  exit 1
fi

echo "✅ SMOKE TEST SUPERADO CON ÉXITO"
