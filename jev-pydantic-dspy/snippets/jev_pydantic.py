import json, os, urllib.request
from jev_models import SystemOneRequest, SystemOneResponse

def judge(state):
    request = SystemOneRequest(state=state, questions=QUESTIONS)   # typos rejected here
    req = urllib.request.Request("https://api.typesafe.ai/v1/systemone", data=json.dumps(request.to_wire()).encode(),
        method="POST", headers={"Authorization": "Bearer " + os.environ["TYPESAFE_API_KEY"], "Content-Type": "application/json"})
    with urllib.request.urlopen(req, timeout=60) as f:
        resp = SystemOneResponse.model_validate(json.load(f)).check_against(request)
    return resp.answers["supports"].noul, resp.answers["undercuts"].noul, resp.model
