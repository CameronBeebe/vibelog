import sys, json
sys.path.insert(0, ".")
import harness, tasks
t = tasks.TASKS[sys.argv[1]]
r = harness.run_agent(sys.argv[2], sys.argv[3], t)
s = r.pop("steps")
print(json.dumps(r, indent=1)[:1500])
for x in s[:14]: print(x["k"], str(x.get("t"))[:140].replace("\n"," "), "|", str(x.get("out",""))[:100].replace("\n"," "))
