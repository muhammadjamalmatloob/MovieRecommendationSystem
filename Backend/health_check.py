import urllib.request
try:
    r = urllib.request.urlopen("http://localhost:8000/docs")
    print(f"OK {r.status}")
except Exception as e:
    print(f"FAIL {e}")
