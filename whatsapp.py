"""Sends messages to the owner through the WhatsApp Cloud API."""
import requests
import config


def _post(payload):
    url = f"https://graph.facebook.com/{config.GRAPH_VERSION}/{config.WA_PHONE_NUMBER_ID}/messages"
    r = requests.post(url, json={"messaging_product": "whatsapp", "to": config.OWNER_WHATSAPP, **payload},
                      headers={"Authorization": f"Bearer {config.WA_TOKEN}"}, timeout=30)
    return r


def send_text(text):
    return _post({"type": "text", "text": {"body": text[:4000]}})


def send_image(url, caption=""):
    return _post({"type": "image", "image": {"link": url, "caption": caption[:1000]}})


def send_document(url, filename, caption=""):
    return _post({"type": "document", "document": {"link": url, "filename": filename, "caption": caption}})


def send_template():
    """Used when the 24-hour chat window has closed (WhatsApp blocks free-form messages then)."""
    return _post({"type": "template", "template": {"name": config.WA_TEMPLATE_NAME,
                                                   "language": {"code": config.WA_TEMPLATE_LANG}}})


def window_closed(resp):
    try:
        return resp.json()["error"]["code"] in (131047, 131026)
    except Exception:
        return False
