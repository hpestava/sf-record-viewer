from fastapi import Request
from simple_salesforce import Salesforce


def get_client(request: Request) -> Salesforce | None:
    access_token = request.session.get("access_token")
    instance_url = request.session.get("instance_url")
    if not access_token or not instance_url:
        return None
    return Salesforce(instance_url=instance_url, session_id=access_token)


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
    return sorted(visible, key=lambda s: s["label"])


def main_sobjects(sobjects: list[dict]) -> list[dict]:
    return [s for s in sobjects if s["main"]]


def search_sobjects(sobjects: list[dict], query: str) -> list[dict]:
    text = query.strip().lower()
    if not text:
        return sobjects
    return [s for s in sobjects if text in s["label"].lower() or text in s["name"].lower()]
