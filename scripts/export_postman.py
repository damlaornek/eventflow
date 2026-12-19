"""Rebuild the runnable Postman collection. No application/database imports."""
import json
from pathlib import Path

items = []


def request(name, method, path, status=200, body=None, checks=()):
    data = {"method": method, "header": [], "url": "{{base_url}}" + path}
    if body is not None:
        data["header"] = [{"key": "Content-Type", "value": "application/json"}]
        data["body"] = {"mode": "raw", "raw": json.dumps(body, ensure_ascii=False),
                        "options": {"raw": {"language": "json"}}}
    items.append({"name": name, "request": data, "event": [{"listen": "test", "script": {
        "type": "text/javascript", "exec": [
            f'pm.test("HTTP {status}", () => pm.response.to.have.status({status}));',
            *checks,
        ]}}]})


def login(role):
    request(f"Login: {role}", "POST", "/login", body={
        "email": "{{" + role + "_email}}", "password": "{{" + role + "_password}}"})


def logout():
    request("Logout", "POST", "/logout", body={})


request("Health", "GET", "/healthz", checks=[
    'pm.test("Ready", () => pm.expect(pm.response.json().status).to.eql("ok"));'])
logout()
request("Anonymous session", "GET", "/api/me", 401)
login("manager")
request("Create test event", "POST", "/api/events", 201, {
    "title": "QA {{run_id}}", "description": "Member 3 acceptance test",
    "location": "Test salonu", "starts_at": "{{future_date}}", "capacity": 1,
}, ['pm.collectionVariables.set("event_id", pm.response.json().event.id);'])
items[-1]["event"].insert(0, {"listen": "prerequest", "script": {"type": "text/javascript", "exec": [
    'pm.collectionVariables.set("run_id", Date.now().toString());',
    'pm.collectionVariables.set("future_date", new Date(Date.now()+7*86400000).toISOString());',
]}})
request("Manager cannot review event", "POST", "/api/events/{{event_id}}/review", 403, {"status": "approved"})
logout()
login("coordinator")
request("Approve event", "POST", "/api/events/{{event_id}}/review", body={"status": "approved"})
logout()
login("student")
request("Read approved event", "GET", "/api/events/{{event_id}}")
request("Apply", "POST", "/api/events/{{event_id}}/apply", 201, {}, [
    'pm.collectionVariables.set("application_id", pm.response.json().application.id);'])
request("Duplicate application", "POST", "/api/events/{{event_id}}/apply", 400, {})
request("Student cannot approve", "POST", "/api/applications/{{application_id}}/status", 403, {"status": "approved"})
logout()
login("manager")
request("List applications", "GET", "/api/events/{{event_id}}/applications")
request("Approve application", "POST", "/api/applications/{{application_id}}/status", body={"status": "approved"})
logout()
login("student")
request("Verify persisted approval", "GET", "/api/my-applications", checks=[
    'const a = pm.response.json().applications.find(a => a.id === Number(pm.collectionVariables.get("application_id")));',
    'pm.test("Student sees approval", () => pm.expect(a && a.status).to.eql("approved"));',
])
logout()
login("manager")
request("Remove only this run's event", "DELETE", "/api/events/{{event_id}}")
logout()

collection = {
    "info": {"name": "EventFlow - Uye 3 kabul testleri",
             "description": "Run in order on a TEST environment. Creates and deletes its own QA event. Set credentials locally; keep cookie jar enabled.",
             "schema": "https://schema.getpostman.com/json/collection/v2.1.0/collection.json"},
    "variable": [{"key": "base_url", "value": "http://127.0.0.1:5000"},
                 *[{"key": f"{r}_{field}", "value": ""} for r in ("manager", "coordinator", "student") for field in ("email", "password")]],
    "item": items,
}
target = Path(__file__).resolve().parents[1] / "docs" / "EventFlow.postman_collection.json"
target.parent.mkdir(parents=True, exist_ok=True)
target.write_text(json.dumps(collection, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
print(f"Exported {len(items)} requests: {target.name}")
