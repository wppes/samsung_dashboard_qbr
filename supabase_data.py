import json
import os
import urllib.error
import urllib.request


def flatten_payload(payload):
    rows = []

    def add_value(path, value):
        if isinstance(value, dict):
            if not value:
                rows.append(
                    {
                        "dataset": path,
                        "row_number": 0,
                        "container_type": "object",
                        "row_data": value,
                    }
                )
                return
            for key, child in value.items():
                add_value(f"{path}.{key}" if path else key, child)
            return

        if isinstance(value, list):
            if not value:
                rows.append(
                    {
                        "dataset": path,
                        "row_number": -1,
                        "container_type": "array",
                        "row_data": None,
                    }
                )
                return
            for index, item in enumerate(value):
                rows.append(
                    {
                        "dataset": path,
                        "row_number": index,
                        "container_type": "array",
                        "row_data": item,
                    }
                )
            return

        rows.append(
            {
                "dataset": path,
                "row_number": 0,
                "container_type": "value",
                "row_data": value,
            }
        )

    if not isinstance(payload, dict):
        raise ValueError("Dashboard payload must be a JSON object")
    for key, value in payload.items():
        add_value(key, value)
    return rows


def restore_payload(rows):
    payload = {}
    grouped = {}
    for row in rows:
        grouped.setdefault(row["dataset"], []).append(row)

    for path, items in grouped.items():
        items.sort(key=lambda item: item["row_number"])
        container_type = items[0]["container_type"]
        if container_type == "array":
            value = [item["row_data"] for item in items if item["row_number"] >= 0]
        else:
            value = items[0]["row_data"]

        parts = path.split(".")
        target = payload
        for part in parts[:-1]:
            target = target.setdefault(part, {})
        target[parts[-1]] = value
    return payload


def upload_payload(payload):
    project_url = os.environ.get("SUPABASE_URL", "").rstrip("/")
    service_key = os.environ.get("SUPABASE_SERVICE_ROLE_KEY", "")
    if not project_url or not service_key:
        raise RuntimeError(
            "Set SUPABASE_URL and SUPABASE_SERVICE_ROLE_KEY before uploading."
        )
    if not project_url.startswith("https://") and not project_url.startswith(
        "http://localhost"
    ):
        raise RuntimeError("SUPABASE_URL must use HTTPS (except for localhost).")

    rows = flatten_payload(payload)
    request = urllib.request.Request(
        f"{project_url}/rest/v1/rpc/replace_dashboard_data",
        data=json.dumps({"p_rows": rows}, ensure_ascii=False).encode("utf-8"),
        headers={
            "apikey": service_key,
            "Authorization": f"Bearer {service_key}",
            "Content-Type": "application/json",
        },
        method="POST",
    )
    try:
        with urllib.request.urlopen(request, timeout=120) as response:
            imported_count = json.loads(response.read().decode("utf-8"))
    except urllib.error.HTTPError as error:
        details = error.read().decode("utf-8", errors="replace")
        raise RuntimeError(
            f"Supabase upload failed (HTTP {error.code}): {details}"
        ) from error
    except urllib.error.URLError as error:
        raise RuntimeError(f"Could not connect to Supabase: {error.reason}") from error

    if imported_count != len(rows):
        raise RuntimeError(
            f"Supabase reported {imported_count} rows, expected {len(rows)}."
        )
    return imported_count
