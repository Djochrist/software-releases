"""Public version hint for the desktop notification; never an installation authorization."""
import re

def latest_typeerror(rows):
    versions = [r["version"] for r in rows if r["app"] == "typeerror-uptodown"]
    if not all(re.fullmatch(r"(0|[1-9][0-9]{0,8})\.(0|[1-9][0-9]{0,8})\.(0|[1-9][0-9]{0,8})", v) for v in versions):
        raise ValueError("Invalid official version")
    return (max(versions, key=lambda v: tuple(map(int, v.split(".")))) if versions else "none") + "\n"
