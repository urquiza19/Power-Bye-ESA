#!/usr/bin/env python3
"""
CLI simples para conectar no Power BI e listar informacoes da conta/workspace.

Autenticacao: Service Principal (Entra ID / Azure AD)
"""

from __future__ import annotations

import argparse
import json
import os
import sys
import urllib.error
import urllib.parse
import urllib.request
from typing import Any, Iterable


POWER_BI_SCOPE = "https://analysis.windows.net/powerbi/api/.default"
POWER_BI_BASE_URL = "https://api.powerbi.com/v1.0/myorg"


def get_token(tenant_id: str, client_id: str, client_secret: str) -> str:
    token_url = f"https://login.microsoftonline.com/{tenant_id}/oauth2/v2.0/token"
    payload = urllib.parse.urlencode(
        {
            "client_id": client_id,
            "client_secret": client_secret,
            "scope": POWER_BI_SCOPE,
            "grant_type": "client_credentials",
        }
    ).encode("utf-8")

    request = urllib.request.Request(
        token_url,
        data=payload,
        method="POST",
        headers={"Content-Type": "application/x-www-form-urlencoded"},
    )

    try:
        with urllib.request.urlopen(request) as response:
            token_payload = json.loads(response.read().decode("utf-8"))
    except urllib.error.HTTPError as exc:
        body = exc.read().decode("utf-8", errors="replace")
        raise RuntimeError(
            f"Falha ao obter token OAuth2 ({exc.code}): {body}"
        ) from exc

    access_token = token_payload.get("access_token")
    if not access_token:
        raise RuntimeError("Resposta de token sem 'access_token'.")

    return access_token


def api_request(
    endpoint: str,
    token: str,
    method: str = "GET",
    payload: dict[str, Any] | None = None,
) -> dict[str, Any]:
    url = f"{POWER_BI_BASE_URL}{endpoint}"
    body = json.dumps(payload).encode("utf-8") if payload is not None else None

    headers = {"Authorization": f"Bearer {token}", "Accept": "application/json"}
    if payload is not None:
        headers["Content-Type"] = "application/json"

    request = urllib.request.Request(url, data=body, method=method, headers=headers)

    try:
        with urllib.request.urlopen(request) as response:
            content = response.read().decode("utf-8")
            if not content.strip():
                return {}
            return json.loads(content)
    except urllib.error.HTTPError as exc:
        body_text = exc.read().decode("utf-8", errors="replace")
        raise RuntimeError(
            f"Erro na API {method} {endpoint} ({exc.code}): {body_text}"
        ) from exc


def list_groups(token: str) -> list[dict[str, Any]]:
    response = api_request("/groups", token)
    return response.get("value", [])


def list_workspace_assets(token: str, workspace_id: str) -> dict[str, list[dict[str, Any]]]:
    assets: dict[str, list[dict[str, Any]]] = {}
    for key in ("datasets", "reports", "dashboards", "dataflows"):
        response = api_request(f"/groups/{workspace_id}/{key}", token)
        assets[key] = response.get("value", [])
    return assets


def render_table(title: str, items: Iterable[dict[str, Any]], columns: list[str]) -> None:
    rows = list(items)
    print(f"\n{title}")
    print("-" * len(title))
    if not rows:
        print("Sem registros.")
        return

    widths = {col: len(col) for col in columns}
    for row in rows:
        for col in columns:
            widths[col] = max(widths[col], len(str(row.get(col, ""))))

    header = " | ".join(col.ljust(widths[col]) for col in columns)
    separator = "-+-".join("-" * widths[col] for col in columns)
    print(header)
    print(separator)
    for row in rows:
        line = " | ".join(str(row.get(col, "")).ljust(widths[col]) for col in columns)
        print(line)


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="Conecta no Power BI e lista informacoes por linha de comando."
    )
    parser.add_argument(
        "--tenant-id",
        default=os.getenv("POWERBI_TENANT_ID"),
        help="Tenant ID do Entra ID (ou env POWERBI_TENANT_ID).",
    )
    parser.add_argument(
        "--client-id",
        default=os.getenv("POWERBI_CLIENT_ID"),
        help="Client ID da App Registration (ou env POWERBI_CLIENT_ID).",
    )
    parser.add_argument(
        "--client-secret",
        default=os.getenv("POWERBI_CLIENT_SECRET"),
        help="Client Secret da App Registration (ou env POWERBI_CLIENT_SECRET).",
    )
    parser.add_argument(
        "--workspace-id",
        help="Se informado, lista datasets/reports/dashboards/dataflows deste workspace.",
    )
    parser.add_argument(
        "--json",
        action="store_true",
        help="Exibe resultado final em JSON (alem das tabelas).",
    )
    return parser.parse_args()


def validate_required(name: str, value: str | None) -> str:
    if value:
        return value
    raise ValueError(
        f"Parametro obrigatorio ausente: {name}. Informe via argumento ou variavel de ambiente."
    )


def main() -> int:
    args = parse_args()

    try:
        tenant_id = validate_required("--tenant-id", args.tenant_id)
        client_id = validate_required("--client-id", args.client_id)
        client_secret = validate_required("--client-secret", args.client_secret)
    except ValueError as exc:
        print(f"Erro: {exc}", file=sys.stderr)
        return 2

    try:
        token = get_token(tenant_id, client_id, client_secret)
        groups = list_groups(token)
    except RuntimeError as exc:
        print(f"Erro: {exc}", file=sys.stderr)
        return 1

    render_table("Workspaces", groups, ["id", "name", "isOnDedicatedCapacity"])

    output: dict[str, Any] = {"workspaces": groups}

    if args.workspace_id:
        try:
            assets = list_workspace_assets(token, args.workspace_id)
        except RuntimeError as exc:
            print(f"Erro: {exc}", file=sys.stderr)
            return 1

        render_table("Datasets", assets["datasets"], ["id", "name", "configuredBy"])
        render_table("Reports", assets["reports"], ["id", "name", "datasetId", "webUrl"])
        render_table("Dashboards", assets["dashboards"], ["id", "displayName", "isReadOnly"])
        render_table("Dataflows", assets["dataflows"], ["objectId", "name", "configuredBy"])
        output["workspace_assets"] = assets

    if args.json:
        print("\nJSON")
        print("----")
        print(json.dumps(output, indent=2, ensure_ascii=False))

    return 0


if __name__ == "__main__":
    raise SystemExit(main())
