#!/usr/bin/env python3
"""Validate one app folder of the Harness Store Sandbox: python3 .github/scripts/validate_app.py apps/<id>
Standard library only, no network."""
import json, os, re, sys

KEYS = ["id", "name", "tagline", "description", "version", "image", "port", "icon", "homepage", "source"]

def main(folder):
    errors = []
    folder = folder.rstrip("/")
    app_id = os.path.basename(folder)
    if not re.fullmatch(r"[a-z0-9][a-z0-9-]*", app_id):
        errors.append(f"folder name '{app_id}' must be lowercase letters, digits and dashes")
    extra = sorted(set(os.listdir(folder)) - {"app.json", "compose.yaml"}) if os.path.isdir(folder) else []
    if not os.path.isdir(folder):
        return [f"{folder} is not a folder"]
    if extra:
        errors.append(f"unexpected files: {', '.join(extra)}")
    try:
        meta = json.load(open(os.path.join(folder, "app.json"), encoding="utf-8"))
    except FileNotFoundError:
        return errors + ["app.json is missing"]
    except json.JSONDecodeError as e:
        return errors + [f"app.json is not valid JSON: {e}"]
    for k in KEYS:
        if k not in meta:
            errors.append(f"app.json: '{k}' is missing")
    for k in set(meta) - set(KEYS):
        errors.append(f"app.json: unknown key '{k}'")
    if meta.get("id") != app_id:
        errors.append(f"app.json: id '{meta.get('id')}' must equal the folder name '{app_id}'")
    if len(str(meta.get("tagline", ""))) > 80:
        errors.append("app.json: tagline is longer than 80 characters")
    if not isinstance(meta.get("port"), int):
        errors.append("app.json: port must be a number")
    for k in ("icon", "homepage", "source"):
        if k in meta and not str(meta[k]).startswith("https://"):
            errors.append(f"app.json: {k} must be an https:// link")
    if "icon" in meta and not str(meta["icon"]).lower().endswith(".png"):
        errors.append("app.json: icon must be a .png link")
    image, version = str(meta.get("image", "")), str(meta.get("version", ""))
    tag = image.rsplit(":", 1)[1] if ":" in image.split("/")[-1] else ""
    if not tag or tag == "latest":
        errors.append(f"app.json: image '{image}' must be pinned to a version tag")
    elif version and not tag.endswith(version):
        errors.append(f"app.json: image tag '{tag}' does not match version '{version}'")
    try:
        compose = open(os.path.join(folder, "compose.yaml"), encoding="utf-8").read()
    except FileNotFoundError:
        return errors + ["compose.yaml is missing"]
    images = re.findall(r"^\s*image:\s*['\"]?([^'\"\s#]+)", compose, re.M)
    if not images:
        errors.append("compose.yaml: no image found")
    for img in images:
        last = img.split("/")[-1]
        if "@sha256:" in img:
            continue
        if ":" not in last or last.endswith(":latest"):
            errors.append(f"compose.yaml: image '{img}' must be pinned (no latest)")
    if image and image not in images:
        errors.append(f"compose.yaml: the main image '{image}' from app.json is not used")
    return errors

if __name__ == "__main__":
    if len(sys.argv) != 2:
        print("usage: validate_app.py apps/<id>"); sys.exit(2)
    errs = main(sys.argv[1])
    for e in errs:
        print("ERROR", e)
    print("OK" if not errs else f"{len(errs)} error(s)")
    sys.exit(1 if errs else 0)
