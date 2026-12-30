"""Check exactly the authorized data schema. No names, IDs or raw payload in logs."""
from pathlib import Path
import json, os, re, sys, unicodedata
KEYS=("partners","helpers","voiceActors")
SECRET_KEYS=("DISCORD_BOT_TOKEN","DISCORD_GUILD_ID","DISCORD_PARTNER_ROLE_ID","DISCORD_HELPER_ROLE_ID","DISCORD_VOICE_ROLE_ID")
class Invalid(ValueError): pass

def reject_duplicate_keys(pairs):
    d={}
    for k,v in pairs:
        if k in d: raise Invalid("duplicate key")
        d[k]=v
    return d

def validate(data, secrets=()):
    if type(data) is not dict or set(data)!=set(KEYS):raise Invalid("schema")
    secrets=tuple(x for x in secrets if x)
    for k in KEYS:
        names=data[k]
        if type(names) is not list or len(names)>500:raise Invalid("role list")
        for n in names:
            if type(n) is not str or not 1<=len(n)<=64 or n.strip()!=n:raise Invalid("display name")
            if any(unicodedata.category(c) in ("Cc","Cs") or (unicodedata.category(c)=="Cf" and c!="\u200d") for c in n):raise Invalid("control chars")
            if re.search(r"\d{17,20}",n) or any(s in n for s in secrets):raise Invalid("possible identifier or secret")
    return data

def validate_file(path,secrets=()):
    p=Path(path)
    if p.is_symlink() or not p.is_file() or p.stat().st_size>140000: raise Invalid("file")
    with p.open(encoding="utf-8") as f:
        return validate(json.load(f,object_pairs_hook=reject_duplicate_keys),secrets)

if __name__=="__main__":
    try:
        p=Path(sys.argv[1])
        validate_file(p,(os.getenv(k,"") for k in SECRET_KEYS))
        if sorted(x.name for x in p.parent.iterdir())!=[p.name]:raise Invalid("extra artifact files")
    except Exception:
        print("VALIDACI�N FALLIDA: no se desplegar� el archivo",file=sys.stderr)
        raise SystemExit(1)
    print("VALIDACI�N OK: �nicamente las tres listas de nombres")
