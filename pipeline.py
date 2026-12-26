"""Local CI/CD pipeline: test, package, verify, deploy, rollback."""
import argparse
import hashlib
import json
import os
from pathlib import Path
import re
import subprocess
import sys
import tempfile
import zipfile

ROOT=Path(__file__).resolve().parent
VERSION=re.compile(r"[0-9]+\.[0-9]+\.[0-9]+\Z")


def validated_version(version):
    if not VERSION.fullmatch(version): raise ValueError("version must be x.y.z")
    return version


def digest(path):return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def build(version,work,source=ROOT):
    version=validated_version(version)
    work=Path(work);source=Path(source)
    # No artifact is produced if this command fails.
    subprocess.run([sys.executable,"-m","unittest","-v","test_service"],cwd=source,check=True)
    work.mkdir(parents=True,exist_ok=True)
    artifact=work/f"service-{version}.pyz"
    if artifact.exists() or artifact.with_suffix(".sha256").exists(): raise FileExistsError("release exists")
    text=(source/"service.py").read_text()
    replaced,n=re.subn(r'^VERSION="[^"]+"$',f'VERSION="{version}"',text,flags=re.M)
    if n!=1:raise ValueError("missing version marker")
    info=zipfile.ZipInfo("__main__.py",(2020,1,1,0,0,0))
    info.external_attr=0o100644 << 16
    with zipfile.ZipFile(artifact,"x",zipfile.ZIP_DEFLATED) as archive:
        archive.writestr(info,replaced,compress_type=zipfile.ZIP_DEFLATED)
    artifact.with_suffix(".sha256").write_text(digest(artifact)+"\n")
    return artifact


def validate_artifact(artifact,expected_version):
    artifact=Path(artifact)
    version=validated_version(expected_version)
    check_file=artifact.with_suffix(".sha256")
    if digest(artifact)!=check_file.read_text().strip():raise ValueError("artifact checksum mismatch")
    with zipfile.ZipFile(artifact) as f:
        if f.namelist()!=["__main__.py"] or f.testzip() is not None: raise ValueError("unexpected package structure")
    # Invoke ONLY artifacts built by this trusted local training pipeline.
    p=subprocess.run([sys.executable,str(artifact)],capture_output=True,text=True,check=True,timeout=5)
    data=json.loads(p.stdout)
    if data!={"status":"ok","version":version}:raise ValueError("release smoke test failed")
    return data


def deploy(work,version):
    work=Path(work)
    version=validated_version(version)
    data=validate_artifact(work/f"service-{version}.pyz",version)
    # Activate only after smoke test, using an atomic pointer update.
    fd,tmp=tempfile.mkstemp(prefix=".current-",dir=work)
    try:
        with os.fdopen(fd,"w") as f:f.write(version+"\n")
        os.replace(tmp,work/"current.txt")
    finally:
        if os.path.exists(tmp):os.unlink(tmp)
    return data


def current(work):
    version=(Path(work)/"current.txt").read_text().strip()
    return validate_artifact(Path(work)/f"service-{validated_version(version)}.pyz",version)


def drill():
    with tempfile.TemporaryDirectory(prefix="ci-cd-") as tmp:
        w=Path(tmp)
        build("1.0.0",w);first=deploy(w,"1.0.0")
        build("1.1.0",w);second=deploy(w,"1.1.0")
        build("1.2.0",w)
        with (w/"service-1.2.0.pyz").open("ab") as f:f.write(b"LAB-TAMPER")
        rejected=False
        try:deploy(w,"1.2.0")
        except ValueError:rejected=True
        unchanged=current(w)
        rollback=deploy(w,"1.0.0")
        return {"first":first,"second":second,"corrupted_release_rejected":rejected,
                "active_after_rejection":unchanged,"rollback":rollback,
                "scope":"local tested build and deployment pointer; no remote service or GitHub Actions run"}


if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("command",choices=["build","deploy","current","drill"])
    p.add_argument("--version",default="1.0.0")
    p.add_argument("--work",default="releases")
    a=p.parse_args()
    if a.command=="build": print(build(a.version,a.work))
    elif a.command=="deploy": print(deploy(a.work,a.version))
    elif a.command=="current": print(current(a.work))
    else:print(json.dumps(drill(),indent=2))
