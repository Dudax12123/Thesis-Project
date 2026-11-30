import json, os, re
D = os.path.dirname(os.path.abspath(__file__))
it = {i["id"]: i for i in json.load(open(os.path.join(D, "items.json"), encoding="utf-8"))}
strip = lambda t: re.sub(r"\\begin\{(equation|subequations)\}.*?\\end\{(equation|subequations)\}", "", t, flags=re.S)
w = lambda t: len([x for x in strip(t).split() if x != "%"])
o, n = it["I-1"]["edits"][0][1:]
print("prose words old", w(o), "new", w(n))
