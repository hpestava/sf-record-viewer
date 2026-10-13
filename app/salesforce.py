from fastapi import Request
from simple_salesforce import Salesforce


def get_client(request: Request) -> Salesforce | None:
    access_token = request.session.get("access_token")
    instance_url = request.session.get("instance_url")
    if not access_token or not instance_url:
        return None
    return Salesforce(instance_url=instance_url, session_id=access_token)


def list_sobjects(client: Salesforce) -> list[dict[str, str]]:
    sobjects = client.describe()["sobjects"]
    queryable = [{"name": s["name"], "label": s["label"]} for s in sobjects if s["queryable"]]
    return sorted(queryable, key=lambda s: s["label"])
