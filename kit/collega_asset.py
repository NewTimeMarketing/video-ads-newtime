"""Collega il progetto alla cartella asset (CARTELLA_ASSET / ASSET_DRIVE_ID nel .env, vedi kit/config.py).
Crea nel progetto i collegamenti elencati in kit/asset.json e, per ogni ad, quelli verso
<asset>/prodotti/<prodotto>/ads/<ad>/ (cartelle lavoro/ e video/, più eventuali file sparsi: voce/, motion/, mix_labiale.wav).
Così il progetto resta leggero e gli script usano sempre gli stessi percorsi (materiali/…, cast/…, ads/<ad>/lavoro…).
Uso: python3 kit/collega_asset.py              crea i collegamenti mancanti
     python3 kit/collega_asset.py --verifica   controlla soltanto e riferisce"""
import json, os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from config import cartella_asset, leggi
R = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
CFG = json.load(open(os.path.join(R, "kit", "asset.json")))
verifica = "--verifica" in sys.argv
WINDOWS = os.name == "nt"

# Su Windows i collegamenti simbolici chiedono la Modalità sviluppatore: per le cartelle
# si usano le giunzioni (nessun permesso richiesto); i file singoli non si collegano
# e si leggono direttamente dalla cartella asset.
def e_collegamento(p):
    return os.path.islink(p) or (WINDOWS and os.path.isjunction(p))

def togli_collegamento(p):
    if WINDOWS and os.path.isjunction(p):
        os.rmdir(p)          # toglie solo la giunzione, non tocca la cartella su Drive
    else:
        os.unlink(p)

def collega(dst, src):
    if WINDOWS and os.path.isdir(dst):
        import _winapi
        _winapi.CreateJunction(dst, src)
    else:
        os.symlink(dst, src)

A = cartella_asset()
if not A:
    sys.exit("ASSET: cartella asset non trovata su questo computer (non impostata o non esiste). "
             f"Su Drive è {leggi().get('ASSET_DRIVE_URL') or '(link non impostato)'}. Chiedere all'utente se Google Drive per desktop "
             "è installato e la cartella è sincronizzata, o dove si trova; poi: python3 kit/config.py CARTELLA_ASSET \"<percorso>\".")

def funnel_di(ad):
    return next((f for k, f in CFG["funnel"].items() if k in ad), None)

coppie = [(p, os.path.join(A, d)) for p, d in CFG["collegamenti"].items()]
for ad in sorted(os.listdir(os.path.join(R, "ads"))):
    if ad.startswith("_") or not os.path.isdir(os.path.join(R, "ads", ad)):
        continue
    f = funnel_di(ad)
    if not f:
        print(f"ASSET: {ad}: funnel sconosciuto, aggiungerlo a 'funnel' in kit/asset.json"); continue
    base = os.path.join(A, "prodotti", f, "ads", ad)
    for sub in ("lavoro", "video"):
        coppie.append((os.path.join("ads", ad, sub), os.path.join(base, sub)))
    if os.path.isdir(base):   # file sparsi già nella cartella asset dell'ad
        for root, dirs, files in os.walk(base):
            rel_root = os.path.relpath(root, base)
            if rel_root.split(os.sep)[0] in ("lavoro", "video"):
                dirs[:] = []; continue
            for x in files:
                if x == ".DS_Store": continue
                rel = os.path.normpath(os.path.join(rel_root, x))
                coppie.append((os.path.join("ads", ad, rel), os.path.join(root, x)))

mancanti, creati, ok, errori, file_su_drive = [], 0, 0, [], []
for p, dst in coppie:
    src = os.path.join(R, p)
    parti = os.path.normpath(p).split(os.sep)
    if parti[0] == "ads" and parti[-1] in ("lavoro", "video") and not verifica:
        os.makedirs(dst, exist_ok=True)       # le cartelle di lavoro delle ads si creano se mancano
    if not os.path.exists(dst):
        mancanti.append(dst); continue
    if WINDOWS and not os.path.isdir(dst) and not os.path.islink(src):
        file_su_drive.append(p); continue     # file singolo: su Windows si legge dalla cartella asset
    if e_collegamento(src):
        if os.path.realpath(src) == os.path.realpath(dst):
            ok += 1; continue
        if verifica:
            errori.append(f"{p} punta altrove"); continue
        togli_collegamento(src)
    elif os.path.exists(src):
        errori.append(f"{p} esiste già come file o cartella vera: spostarlo nella cartella asset (kit/sposta_media.py)"); continue
    if verifica:
        errori.append(f"{p}: collegamento mancante"); continue
    os.makedirs(os.path.dirname(src), exist_ok=True)
    collega(dst, src); creati += 1

print(f"ASSET: cartella {A}")
print(f"ASSET: {ok} collegamenti a posto" + ("" if verifica else f", {creati} creati"))
for e in errori: print("ASSET: " + e)
if file_su_drive:
    print(f"ASSET: {len(file_su_drive)} file singoli non collegati (su Windows si leggono dalla cartella asset, in prodotti/<prodotto>/ads/<ad>/):")
    for f in file_su_drive: print("ASSET:   " + f)
for m in mancanti:
    if os.path.basename(m.rstrip("/\\")) not in ("lavoro", "video"):
        print("ASSET: manca nella cartella asset: " + os.path.relpath(m, A))
if verifica and errori:
    print("ASSET: lanciare python3 kit/collega_asset.py per sistemare i collegamenti.")
