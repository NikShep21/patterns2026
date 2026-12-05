#!/usr/bin/env bash
set -eo pipefail

ingredient_id=${1:-}
base_url=${2:-http://127.0.0.1:8000}
entities="${base_url%/}/api/entities"

if [ -z "$ingredient_id" ]; then
    ingredient_id=$(curl -fsS "$entities/nomenclature" | python -X utf8 -c '
import json
import sys

for item in json.load(sys.stdin):
    if item["name"] == "Яйцо":
        print(item["id"])
        break
else:
    sys.exit(1)
')
fi

echo 'До удаления'
curl -fsS "$entities/recipe"
echo
curl -fsS -X DELETE -w 'DELETE: HTTP %{http_code}\n' "$entities/nomenclature/$ingredient_id"
echo 'После удаления'
curl -fsS "$entities/recipe"
echo
