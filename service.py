"""Small synthetic internal service packaged by the pipeline."""
import json
import sys

VERSION="1.0.0"

def health(version=VERSION):
    return {"status":"ok","version":version}

if __name__=="__main__":
    print(json.dumps(health()))
