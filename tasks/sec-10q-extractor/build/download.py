import json, time, urllib.request, sys, os
UA = {"User-Agent": "course-research research@example.com"}
k = [x for x in json.load(open(sys.argv[1])) if x["assets"] >= 50e6][:int(sys.argv[3])]
os.makedirs(sys.argv[2], exist_ok=True)
for x in k:
    p = os.path.join(sys.argv[2], f"{x['cik']}.htm")
    if os.path.exists(p):
        continue
    try:
        data = urllib.request.urlopen(urllib.request.Request(x["url"], headers=UA), timeout=120).read()
        open(p, "wb").write(data)
    except Exception as e:
        print("fail", x["name"], e)
    time.sleep(0.2)
print(len(os.listdir(sys.argv[2])), "files")
