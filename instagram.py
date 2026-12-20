"""Publishes a carousel through the official Instagram Graph API."""
import time
import requests
import config

BASE = f"https://graph.facebook.com/{config.GRAPH_VERSION}"


_PAGE_TOKENS = {}


def _token_for(page_id):
    """Use IG_TOKEN if given; otherwise get the Page's token with your long-lived user token.
    A Page token obtained this way does not expire."""
    if config.IG_TOKEN:
        return config.IG_TOKEN
    if page_id not in _PAGE_TOKENS:
        r = requests.get(f"{BASE}/{page_id}", params={"fields": "access_token",
                                                    "access_token": config.IG_USER_TOKEN}, timeout=30).json()
        if "access_token" not in r:
            raise RuntimeError("Could not get Page token: " + str(r.get("error", r)))
        _PAGE_TOKENS[page_id] = r["access_token"]
    return _PAGE_TOKENS[page_id]


def _call(method, path, token, **params):
    params["access_token"] = token
    r = requests.request(method, f"{BASE}/{path}", data=params if method == "POST" else None,
                         params=params if method == "GET" else None, timeout=60)
    data = r.json()
    if "error" in data:
        raise RuntimeError(data["error"].get("message", str(data)))
    return data


def _wait_ready(container_id, token):
    for _ in range(30):
        status = _call("GET", container_id, token, fields="status_code").get("status_code")
        if status == "FINISHED":
            return
        if status == "ERROR":
            raise RuntimeError(f"Instagram could not process media {container_id}")
        time.sleep(3)
    raise RuntimeError("Instagram took too long to process the images")


def publish_carousel(image_urls, caption, ig_user_id, page_id=None):
    token = _token_for(page_id)
    children = []
    for url in image_urls[:10]:  # Instagram allows up to 10 (newer accounts may allow 20)
        cid = _call("POST", f"{ig_user_id}/media", token, image_url=url, is_carousel_item="true")["id"]
        children.append(cid)
    for cid in children:
        _wait_ready(cid, token)
    parent = _call("POST", f"{ig_user_id}/media", token, media_type="CAROUSEL",
                   children=",".join(children), caption=caption[:2200])["id"]
    _wait_ready(parent, token)
    post_id = _call("POST", f"{ig_user_id}/media_publish", token, creation_id=parent)["id"]
    link = _call("GET", post_id, token, fields="permalink").get("permalink", "")
    return post_id, link


def list_carousel_images(ig_user_id, page_id, since, until):
    """Return [(timestamp, [image_url, ...]), ...] for posts between since and until (datetimes, UTC), oldest first."""
    import datetime as _dt
    token = _token_for(page_id)
    out, url = [], f"{BASE}/{ig_user_id}/media"
    params = {"fields": "timestamp,media_type,media_url,children{media_url}", "limit": 50, "access_token": token}
    while url:
        data = requests.get(url, params=params, timeout=60).json()
        if "error" in data:
            raise RuntimeError(data["error"].get("message", str(data)))
        stop = False
        for m in data.get("data", []):
            ts = _dt.datetime.strptime(m["timestamp"], "%Y-%m-%dT%H:%M:%S%z")
            if ts < since:
                stop = True
                break
            if ts >= until:
                continue
            if m.get("media_type") == "CAROUSEL_ALBUM":
                imgs = [c["media_url"] for c in m.get("children", {}).get("data", []) if c.get("media_url")]
            else:
                imgs = [m["media_url"]] if m.get("media_url") else []
            if imgs:
                out.append((ts, imgs))
        url = None if stop else data.get("paging", {}).get("next")
        params = None
    return sorted(out, key=lambda x: x[0])
