
#!/usr/bin/env python3

import json
import os
import sys
import uuid
import urllib.error
import urllib.request


API_URL = "https://api.v2hub.net/api/v1/users/singup_singin/"

USERNAME = "guest"
PASSWORD = "guest"


def request_json(url, data=None, headers=None, method=None):
    if data is not None:
        data = json.dumps(data).encode("utf-8")

    req = urllib.request.Request(
        url,
        data=data,
        headers=headers or {},
        method=method,
    )

    with urllib.request.urlopen(req, timeout=60) as response:
        raw = response.read()

    return json.loads(raw.decode("utf-8"))


def get_configs():
    body = {
        "username": USERNAME,
        "password": PASSWORD,
        "uuid": str(uuid.uuid4()),
    }

    headers = {
        "Content-Type": "application/json",
        "Accept": "application/json",
        "User-Agent": "okhttp/4.12.0",
    }

    data = request_json(API_URL, body, headers)

    if not isinstance(data, dict):
        raise RuntimeError("API returned invalid JSON")

    configs = data.get("configs")

    if not isinstance(configs, list):
        raise RuntimeError(
            "API response does not contain configs list:\n"
            + json.dumps(data, ensure_ascii=False, indent=2)
        )

    result = []

    for item in configs:
        if not isinstance(item, dict):
            continue

        config = item.get("config")

        if isinstance(config, str) and config.strip():
            result.append(config.strip())

    if not result:
        raise RuntimeError("No configs received from API")

    # Убираем полные дубликаты, сохраняя порядок.
    result = list(dict.fromkeys(result))

    return result


def update_gist(content):
    token = os.environ.get("GH_TOKEN")
    gist_id = os.environ.get("GIST_ID")

    if not token:
        raise RuntimeError("GH_TOKEN is not set")

    if not gist_id:
        raise RuntimeError("GIST_ID is not set")

    body = {
        "files": {
            "v2hub.txt": {
                "content": content
            }
        }
    }

    headers = {
        "Authorization": "Bearer " + token,
        "Accept": "application/vnd.github+json",
        "Content-Type": "application/json",
        "User-Agent": "v2hub-actions",
        "X-GitHub-Api-Version": "2022-11-28",
    }

    url = "https://api.github.com/gists/" + gist_id

    return request_json(
        url,
        data=body,
        headers=headers,
        method="PATCH",
    )


def main():
    try:
        configs = get_configs()

        # Каждый конфиг на отдельной строке.
        content = "\n".join(configs) + "\n"

        update_gist(content)

        print("Successfully updated Gist")
        print("Configs:", len(configs))
        print("Characters:", len(content))

    except urllib.error.HTTPError as e:
        print("HTTP error:", e.code, file=sys.stderr)

        try:
            print(e.read().decode("utf-8"), file=sys.stderr)
        except Exception:
            pass

        sys.exit(1)

    except Exception as e:
        print("ERROR:", e, file=sys.stderr)
        sys.exit(1)


if __name__ == "__main__":
    main()
