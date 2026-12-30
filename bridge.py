"""Bot REST oficial de s�lo lectura. No publica archivos ni registra/invita bots."""
import argparse, json, os, pathlib, random, time, unicodedata
from urllib.request import Request, build_opener, HTTPRedirectHandler
from urllib.error import HTTPError, URLError

API="https://discord.com/api/v10"
class NoRedirect(HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        return None

class Discord:
    def __init__(self,token):
        if not token or any(c.isspace() for c in token):
            raise ValueError("DISCORD_BOT_TOKEN ausente o inv�lido")
        self.token=token
        self.opener=build_opener(NoRedirect())
    def get(self, path):
        for intento in range(7):
            try:
                req=Request(API+path,headers={"Authorization":"Bot "+self.token,"User-Agent":"PurruRangosDiscord/1.0","Accept":"application/json"})
                with self.opener.open(req,timeout=25) as r:
                    raw=r.read(16*1024*1024+1)
                    if len(raw)>16*1024*1024: raise RuntimeError("Respuesta demasiado grande")
                    data=json.loads(raw)
                    if r.headers.get("X-RateLimit-Remaining")=="0":
                        time.sleep(max(0,float(r.headers.get("X-RateLimit-Reset-After","1")))+0.1)
                    return data
            except HTTPError as e:
                if e.code==429:
                    try: delay=float(json.loads(e.read(8192)).get("retry_after",e.headers.get("Retry-After","5")))
                    except (ValueError,TypeError): delay=5
                    time.sleep(max(1,delay)+.2)
                elif 500<=e.code<=599: time.sleep(min(60,2**intento)+random.random())
                else: raise RuntimeError(f"Discord HTTP {e.code}; revisa bot, intent y roles") from None
            except (URLError,TimeoutError): time.sleep(min(60,2**intento)+random.random())
        raise RuntimeError("Discord no disponible tras reintentos")

def clean(s):
    if not isinstance(s,str): return ""
    # Controls and directional overrides hidden; preserve emoji ZWJ/variation selectors.
    s=''.join(c if c=='\u200d' or unicodedata.category(c) not in ('Cc','Cf','Cs') else ' ' for c in s)
    return ' '.join(s.split())[:64].strip()

def snapshot(fetch,guild,partner,helper,voice):
    # Validate roles before paginating. A removed/mistyped role is configuration error, not empty list.
    roles=fetch(f"/guilds/{guild}/roles")
    role_ids={r["id"] for r in roles}
    if not {partner,helper,voice}<=role_ids or len({partner,helper,voice})!=3: raise RuntimeError("IDs de rol inexistentes o iguales")
    lists=[[],[],[]]; seen=set(); after="0"
    while True:
        page=fetch(f"/guilds/{guild}/members?limit=1000&after={after}")
        if not isinstance(page,list) or len(page)>1000: raise RuntimeError("P�gina inv�lida")
        highest=int(after)
        for member in page:
            u=member["user"]; uid=u["id"]; highest=max(highest,int(uid))
            if uid in seen: continue
            seen.add(uid)
            if u.get("bot") or member.get("pending"): continue
            rs=member["roles"]
            if not any(role in rs for role in (partner,helper,voice)): continue
            name=clean(member.get("nick") or u.get("global_name") or u.get("username"))
            if not name: raise RuntimeError("Miembro sin nombre v�lido")
            rs=member["roles"]
            for role,arr in zip((partner,helper,voice),lists):
                if role in rs: arr.append(name)
        if len(page)<1000: break
        if highest<=int(after): raise RuntimeError("Paginaci�n sin progreso")
        after=str(highest)
    for arr in lists:
        if len(arr)>500: raise RuntimeError("M�s de 500 integrantes: no se truncar� la lista")
        arr.sort(key=lambda s:(s.casefold(),s))
    return {"partners":lists[0],"helpers":lists[1],"voiceActors":lists[2]}

def write_atomic(path,obj):
    path=pathlib.Path(path);path.parent.mkdir(parents=True,exist_ok=True)
    tmp=path.with_suffix(path.suffix+".tmp")
    try:
        with tmp.open("w",encoding="utf-8",newline="\n") as f:
            json.dump(obj,f,ensure_ascii=False,separators=(",",":"));f.write("\n");f.flush();os.fsync(f.fileno())
        os.replace(tmp,path)
    finally:
        if tmp.exists():tmp.unlink()

def main():
    p=argparse.ArgumentParser();p.add_argument("--salida",default="salida/rangos.json");p.add_argument("--intervalo",type=int,default=60);p.add_argument("--una-vez",action="store_true");a=p.parse_args()
    ids=[os.getenv(k,"") for k in ("DISCORD_GUILD_ID","DISCORD_PARTNER_ROLE_ID","DISCORD_HELPER_ROLE_ID","DISCORD_VOICE_ROLE_ID")]
    if not all(x.isascii() and x.isdecimal() and 17<=len(x)<=20 for x in ids): p.error("Configura los cuatro IDs locales")
    try: d=Discord(os.getenv("DISCORD_BOT_TOKEN",""))
    except ValueError as e: p.error(str(e))
    while True:
        try:
            data=snapshot(d.get,*ids);write_atomic(a.salida,data)
            print(f"Actualizaci�n OK: {len(data['partners'])} partners, {len(data['helpers'])} helpers, {len(data['voiceActors'])} actores",flush=True)
        except Exception as e:
            # Never print HTTP bodies, token, IDs or names. Preserve last successful snapshot.
            print(f"Actualizaci�n fallida ({type(e).__name__}); se conserva �ltimo archivo v�lido",flush=True)
            if a.una_vez: return 1
        if a.una_vez: return 0
        time.sleep(max(60,a.intervalo))

if __name__=="__main__": raise SystemExit(main())

