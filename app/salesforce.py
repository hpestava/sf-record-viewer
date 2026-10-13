import math
import re

import httpx
from fastapi import Request
from simple_salesforce import Salesforce
from simple_salesforce.exceptions import SalesforceError

MAX_COLUMNS = 10
MAX_PHONE_COLUMNS = 2
PAGE_SIZE = 25
MAX_OFFSET = 2000
LIGHTNING_OUT_SCRIPT_PATH = "/lightning/lightning.out.latest/index.iife.prod.js"
SKIPPED_FIELD_TYPES = {"address", "location", "base64", "textarea", "id", "reference", "boolean"}


def get_client(request: Request) -> Salesforce | None:
    access_token = request.session.get("access_token")
    instance_url = request.session.get("instance_url")
    if not access_token or not instance_url:
        return None
    return Salesforce(instance_url=instance_url, session_id=access_token)


SYSTEM_FIELDS = {
    "CreatedDate",
    "LastModifiedDate",
    "SystemModstamp",
    "LastActivityDate",
    "LastViewedDate",
    "LastReferencedDate",
    "PhotoUrl",
    "Jigsaw",
    "JigsawCompanyId",
    "CleanStatus",
}

MAIN_OBJECTS = {
    "Account",
    "Asset",
    "Campaign",
    "Case",
    "Contact",
    "Contract",
    "Event",
    "Lead",
    "Opportunity",
    "Order",
    "Pricebook2",
    "Product2",
    "Task",
    "User",
}


def is_business_object(sobject: dict) -> bool:
    return (
        sobject["queryable"]
        and sobject["layoutable"]
        and not sobject["customSetting"]
        and not sobject["deprecatedAndHidden"]
    )


def is_main_object(sobject: dict) -> bool:
    return sobject["custom"] or sobject["name"] in MAIN_OBJECTS


def list_sobjects(client: Salesforce) -> list[dict]:
    sobjects = client.describe()["sobjects"]
    visible = [
        {"name": s["name"], "label": s["label"], "main": is_main_object(s)}
        for s in sobjects
        if is_business_object(s)
    ]
    return sorted(visible, key=lambda s: s["label"].lower())


def main_sobjects(sobjects: list[dict]) -> list[dict]:
    return [s for s in sobjects if s["main"]]


def search_sobjects(sobjects: list[dict], query: str) -> list[dict]:
    text = query.strip().lower()
    if not text:
        return sobjects
    return [s for s in sobjects if text in s["label"].lower() or text in s["name"].lower()]


def is_valid_name(sobject_name: str) -> bool:
    return re.fullmatch(r"[A-Za-z][A-Za-z0-9_]*", sobject_name) is not None


def is_usable_column(field: dict) -> bool:
    if field["nameField"]:
        return True
    if field["name"] in SYSTEM_FIELDS or field["compoundFieldName"]:
        return False
    if field["name"].endswith("Fax"):
        return False
    return field["type"] not in SKIPPED_FIELD_TYPES


def pick_columns(fields: list[dict]) -> list[dict[str, str]]:
    usable = sorted((f for f in fields if is_usable_column(f)), key=lambda f: not f["nameField"])
    columns = []
    phone_columns = 0
    for field in usable:
        if field["type"] == "phone":
            phone_columns += 1
            if phone_columns > MAX_PHONE_COLUMNS:
                continue
        columns.append({"name": field["name"], "label": field["label"]})
    return columns[:MAX_COLUMNS]


def pick_order_field(fields: list[dict]) -> str:
    for field in fields:
        if field["nameField"] and field["sortable"]:
            return field["name"]
    return "Id"


def get_records(client: Salesforce, sobject_name: str, page: int = 1) -> dict:
    description = getattr(client, sobject_name).describe()
    columns = pick_columns(description["fields"])
    total = client.query(f"SELECT COUNT() FROM {sobject_name}")["totalSize"]
    reachable = min(total, MAX_OFFSET + PAGE_SIZE)
    page_count = max(1, math.ceil(reachable / PAGE_SIZE))
    page = min(max(page, 1), page_count)
    offset = (page - 1) * PAGE_SIZE

    field_list = ", ".join(c["name"] for c in columns)
    order_field = pick_order_field(description["fields"])
    result = client.query(
        f"SELECT {field_list} FROM {sobject_name} ORDER BY {order_field} LIMIT {PAGE_SIZE} OFFSET {offset}"
    )
    rows = [[record[c["name"]] for c in columns] for record in result["records"]]
    return {
        "label": description["labelPlural"],
        "columns": columns,
        "rows": rows,
        "offset": offset,
        "total": total,
        "page": page,
        "page_count": page_count,
    }


def error_message(error: SalesforceError) -> str:
    content = error.content
    if isinstance(content, list) and content and "message" in content[0]:
        return content[0]["message"]
    return str(content)


def get_frontdoor_url(request: Request) -> str:
    response = httpx.post(
        f"{request.session['instance_url']}/services/oauth2/singleaccess",
        headers={"Authorization": f"Bearer {request.session['access_token']}"},
    )
    response.raise_for_status()
    return response.json()["frontdoor_uri"]


def lightning_out_script_url(request: Request) -> str:
    return request.session["instance_url"] + LIGHTNING_OUT_SCRIPT_PATH

