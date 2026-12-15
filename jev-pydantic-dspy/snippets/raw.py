import json, os, urllib.request

def judge(state):
    body = json.dumps({"model": "jev-latest", "state": state, "questions": QUESTIONS}).encode()
    req = urllib.request.Request("https://api.typesafe.ai/v1/systemone", data=body, method="POST",
        headers={"Authorization": "Bearer " + os.environ["TYPESAFE_API_KEY"], "Content-Type": "application/json"})
    with urllib.request.urlopen(req, timeout=60) as f:
        data = json.load(f)
    return float(data["answers"]["supports"]["noul"]), float(data["answers"]["undercuts"]["noul"])
