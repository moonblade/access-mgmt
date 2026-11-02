from fastapi import FastAPI, Request, HTTPException
from fastapi.responses import HTMLResponse, JSONResponse
from fastapi.staticfiles import StaticFiles
from fastapi.templating import Jinja2Templates
import httpx
import os

app = FastAPI(title="Access Management")
templates = Jinja2Templates(directory="access_mgmt/templates")
app.mount("/static", StaticFiles(directory="access_mgmt/static"), name="static")

AUTHENTIK_URL = os.environ["AUTHENTIK_URL"].rstrip("/")
AUTHENTIK_TOKEN = os.environ["AUTHENTIK_TOKEN"]
MANAGED_GROUPS = ["audiobook", "mdfileshare"]

HEADERS = {"Authorization": f"Bearer {AUTHENTIK_TOKEN}"}


async def ak_get(path: str, params: dict = None) -> dict:
    async with httpx.AsyncClient() as client:
        r = await client.get(f"{AUTHENTIK_URL}/api/v3{path}", headers=HEADERS, params=params)
        r.raise_for_status()
        return r.json()


async def ak_post(path: str, body: dict) -> int:
    async with httpx.AsyncClient() as client:
        r = await client.post(f"{AUTHENTIK_URL}/api/v3{path}", headers=HEADERS, json=body)
        return r.status_code


async def get_group_map() -> dict[str, str]:
    """Returns {group_name: group_pk} for managed groups."""
    data = await ak_get("/core/groups/", {"page_size": 100})
    return {
        g["name"]: g["pk"]
        for g in data["results"]
        if g["name"] in MANAGED_GROUPS
    }


async def get_external_users() -> list[dict]:
    """Returns all Google-federated users."""
    data = await ak_get("/core/users/", {"type": "external", "page_size": 100})
    return data["results"]


async def get_group_member_ids(group_pk: str) -> set[int]:
    data = await ak_get(f"/core/groups/{group_pk}/")
    return {u["pk"] for u in data.get("users_obj", [])}


@app.get("/health")
async def health():
    return {"status": "ok"}


@app.get("/", response_class=HTMLResponse)
async def index(request: Request):
    group_map = await get_group_map()
    users = await get_external_users()

    # Build membership matrix: {user_pk: {group_name: bool}}
    memberships: dict[int, dict[str, bool]] = {u["pk"]: {} for u in users}
    for group_name, group_pk in group_map.items():
        member_ids = await get_group_member_ids(group_pk)
        for user in users:
            memberships[user["pk"]][group_name] = user["pk"] in member_ids

    return templates.TemplateResponse("index.html", {
        "request": request,
        "users": users,
        "groups": MANAGED_GROUPS,
        "memberships": memberships,
    })


@app.post("/access/{group_name}/{user_id}")
async def grant_access(group_name: str, user_id: int):
    if group_name not in MANAGED_GROUPS:
        raise HTTPException(400, "Unknown group")
    group_map = await get_group_map()
    group_pk = group_map.get(group_name)
    if not group_pk:
        raise HTTPException(404, "Group not found in Authentik")
    status = await ak_post(f"/core/groups/{group_pk}/add_user/", {"pk": user_id})
    return JSONResponse({"ok": status == 204}, status_code=200)


@app.delete("/access/{group_name}/{user_id}")
async def revoke_access(group_name: str, user_id: int):
    if group_name not in MANAGED_GROUPS:
        raise HTTPException(400, "Unknown group")
    group_map = await get_group_map()
    group_pk = group_map.get(group_name)
    if not group_pk:
        raise HTTPException(404, "Group not found in Authentik")
    status = await ak_post(f"/core/groups/{group_pk}/remove_user/", {"pk": user_id})
    return JSONResponse({"ok": status == 204}, status_code=200)
