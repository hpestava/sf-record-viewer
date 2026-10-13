from fastapi import Request
from simple_salesforce import Salesforce


def get_client(request: Request) -> Salesforce | None:
    access_token = request.session.get("access_token")
    instance_url = request.session.get("instance_url")
    if not access_token or not instance_url:
        return None
    return Salesforce(instance_url=instance_url, session_id=access_token)


def is_business_object(sobject: dict) -> bool:
    return (
        sobject["queryable"]
        and sobject["layoutable"]
        and not sobject["customSetting"]
        and not sobject["deprecatedAndHidden"]
    )


def list_sobjects(client: Salesforce) -> list[dict[str, str]]:
    sobjects = client.describe()["sobjects"]
    visible = [{"name": s["name"], "label": s["label"]} for s in sobjects if is_business_object(s)]
    return sorted(visible, key=lambda s: s["label"])


def search_sobjects(sobjects: list[dict[str, str]], query: str) -> list[dict[str, str]]:
    text = query.strip().lower()
    if not text:
        return sobjects
    return [s for s in sobjects if text in s["label"].lower() or text in s["name"].lower()]
