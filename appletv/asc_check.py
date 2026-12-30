"""Apple side: is the key good, and does the app entry accept Apple TV builds? Read-only."""
import json, os, re, sys, time, urllib.request, urllib.error
import jwt

def clean_p8(raw):
    body = re.sub(r"-----(BEGIN|END)[^-]*-----", "", raw.replace("\\n", "\n"))
    body = re.sub(r"[^A-Za-z0-9+/=]", "", body)
    return "-----BEGIN PRIVATE KEY-----\n" + "\n".join(body[i:i + 64] for i in range(0, len(body), 64)) + "\n-----END PRIVATE KEY-----\n"

P8 = clean_p8(os.environ["ASC_KEY_P8"])
if len(sys.argv) > 2 and sys.argv[1] == "--write-key":
    open(sys.argv[2], "w").write(P8); print("key file written"); sys.exit(0)
KEY, ISS = os.environ["ASC_KEY_ID"].strip(), os.environ["ASC_ISSUER_ID"].strip()

def get(path):
    now = int(time.time())
    t = jwt.encode({"iss": ISS, "iat": now, "exp": now + 900, "aud": "appstoreconnect-v1"}, P8,
                   algorithm="ES256", headers={"kid": KEY, "typ": "JWT"})
    req = urllib.request.Request("https://api.appstoreconnect.apple.com" + path, headers={"Authorization": "Bearer " + t})
    try:
        with urllib.request.urlopen(req) as r: return r.status, json.loads(r.read())
    except urllib.error.HTTPError as e:
        return e.code, json.loads(e.read() or b"{}")

s, apps = get("/v1/apps?filter[bundleId]=com.wood29.avoniotv")
if s != 200 or not apps.get("data"):
    print("app entry: missing", s); sys.exit(1)
app = apps["data"][0]
print("app entry: found,", app["attributes"]["name"])
s, v = get(f"/v1/apps/{app['id']}/appStoreVersions?limit=50")
platforms = sorted({x["attributes"]["platform"] for x in v.get("data", [])})
print("platforms:", ", ".join(platforms) or f"none ({s})")
print("Apple TV:", "ready" if "TV_OS" in platforms else "not added")
s, b = get(f"/v1/builds?filter[app]={app['id']}&sort=-uploadedDate&limit=5&include=preReleaseVersion")
pre = {i["id"]: i["attributes"] for i in b.get("included", [])}
for x in b.get("data", []):
    p = pre.get((x["relationships"].get("preReleaseVersion", {}).get("data") or {}).get("id"), {})
    print("build", p.get("platform"), p.get("version"), x["attributes"]["version"], x["attributes"]["processingState"])
s, c = get("/v1/certificates?limit=50")
print("certificates:", [(x["attributes"]["certificateType"]) for x in c.get("data", [])])
