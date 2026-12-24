#!/bin/zsh
set -e
cd "$(dirname "$0")"
if curl -fs http://127.0.0.1:8137/ | grep -q 'Метр — оценка аренды'; then
    open http://127.0.0.1:8137/
    exit 0
fi
[[ -d .venv ]] || python3 -m venv .venv
python_path=.venv/bin/python
"$python_path" -c 'import fastapi, uvicorn, sqlalchemy, requests' 2>/dev/null || "$python_path" -m pip install -r requirements-site.txt
(
    for i in {1..30}; do
        if curl -fs http://127.0.0.1:8137/ >/dev/null; then
            open http://127.0.0.1:8137/
            break
        fi
        sleep 1
    done
) &
exec "$python_path" run.py
