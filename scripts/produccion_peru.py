"""Actualiza la producción de hidrocarburos del Perú en la web de MerKo Energy.

Lee el reporte de producción diaria fiscalizada por lote que publica PeruPetro,
calcula promedios y reescribe:
  - data/produccion-peru.json  (agregados)
  - index.html                 (bloque entre <!-- produccion:inicio --> y <!-- produccion:fin -->)
  - produccion-peru.html       (bloque entre <!-- produccion:pagina:inicio --> y <!-- produccion:pagina:fin -->)

Uso:  python scripts/produccion_peru.py            (descarga de PeruPetro)
      python scripts/produccion_peru.py --html F   (usa una copia local de la página)
      python scripts/produccion_peru.py --json F   (usa agregados ya calculados)
Si la descarga o la lectura fallan, termina con error y no toca la web.
"""
import json, os, re, sys, pathlib, datetime, urllib.request, collections

ROOT = pathlib.Path(__file__).resolve().parent.parent
URL = ("https://www.perupetro.com.pe/wps/portal/corporativo/PerupetroSite/estadisticas/"
       "producci%C3%B3n%20hidrocarburos/Produccion_diaria_test/!ut/p/z1/04_Sj9CPykssy0xPLMnMz0vMAfIjo8zi_YxcTTw8TAy93AN8LQwCTUJcvEKADPMQU_1wsAIDHMDRQD-KGP14FEThNz44tRhoRhQhZVF43OFubmSMV4GBmb8pfgWBRmb6BbmhERWemZ4Aqw0TGw!!/dz/d5/L2dBISEvZ0FBIS9nQSEh/")
OPER = {"PETROTAL": "PetroTal", "OIG": "OIG", "UPLAND OIL": "Upland Oil", "UNNA ENERGIA": "UNNA Energía",
        "PETROPERÚ": "Petroperú", "PLUSPETROL": "Pluspetrol", "REPSOL": "Repsol", "OLYMPIC": "Olympic",
        "LAET": "LAET", "INEXPORT": "Inexport", "VIGO ENERGY": "Vigo Energy", "UCAWA": "Ucawa",
        "UNIENERGIA": "Unienergía", "CORPORACION DEL SUR": "Corporación del Sur", "AGUAYTIA": "Aguaytía",
        "PERENCO": "Perenco", "PETROLORETO": "Petroloreto", "MONTERRICO": "Monterrico", "NOREX": "Norex"}
MES = ['', 'enero', 'febrero', 'marzo', 'abril', 'mayo', 'junio', 'julio', 'agosto', 'septiembre', 'octubre', 'noviembre', 'diciembre']
MESC = ['', 'ene', 'feb', 'mar', 'abr', 'may', 'jun', 'jul', 'ago', 'sep', 'oct', 'nov', 'dic']


def descargar():
    url = os.environ.get("FUENTE_URL") or URL
    print("Descargando de", url.split("/wps/")[0])
    req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0 (compatible; MerKoEnergyBot/1.0; +https://www.merkoenergy.com)",
                                               "Accept-Language": "es-PE,es;q=0.9"})
    with urllib.request.urlopen(req, timeout=180) as r:
        return r.read().decode("utf-8", "replace")


def agregar(html):
    m = re.search(r"var rawDiaria\s*=\s*(\{.*?\});\s*\n", html, re.S)
    if not m:
        raise SystemExit("No se encontró rawDiaria en la página de PeruPetro")
    datos = json.loads(m.group(1))["datos"]
    act = re.search(r"Actualizado:\s*(\d{1,2})/(\d{1,2})\s+(\d{1,2}:\d{2})", html)
    M = collections.defaultdict(lambda: {"pet": 0.0, "lgn": 0.0, "gas": 0.0, "dias": set()})
    D = collections.defaultdict(lambda: {"pet": 0.0, "lgn": 0.0, "gas": 0.0})
    LOT = collections.defaultdict(float)
    for r in datos:
        f = r["fecha"][:10]; mo = f[:7]
        cat = "gas" if r["clase_hc"] == "GAS" else ("lgn" if r["hidrocarburo"] == "LIQUIDO GAS NATURAL" else "pet")
        v = (r.get("mcf") or 0) / 1000 if cat == "gas" else (r.get("bbl") or 0)
        M[mo][cat] += v; M[mo]["dias"].add(f); D[f][cat] += v
        LOT[(mo, cat, r["des_lote"].strip().rstrip("."), r["operador"].strip())] += v
    meses = sorted(M)
    if len(meses) < 13:
        raise SystemExit("Datos insuficientes")
    months = [[m, len(M[m]["dias"]), round(M[m]["pet"] / len(M[m]["dias"])), round(M[m]["lgn"] / len(M[m]["dias"])),
               round(M[m]["gas"] / len(M[m]["dias"]))] for m in meses]
    cur = meses[-1]; n = len(M[cur]["dias"])
    dias = sorted(D)[-30:]
    daily = [[d, round(D[d]["pet"]), round(D[d]["lgn"]), round(D[d]["gas"])] for d in dias]
    lots = {}
    for cat, k in (("pet", 5), ("gas", 3), ("lgn", 3)):
        rows = sorted(((l, OPER.get(o, o.title()), round(v / n)) for (mo, c, l, o), v in LOT.items() if mo == cur and c == cat and v > 0),
                      key=lambda x: -x[2])[:k]
        lots[cat] = [list(x) for x in rows]
    hoy = datetime.datetime.now(datetime.timezone(datetime.timedelta(hours=-5)))
    upd = f"{hoy.year}-{int(act.group(2)):02d}-{int(act.group(1)):02d}T{act.group(3)}" if act else hoy.strftime("%Y-%m-%dT%H:%M")
    return {"updated": upd, "last_day": max(M[cur]["dias"]), "months": months, "daily": daily, "lots": lots}


f = lambda v: f"{v:,.0f}"
def pct(a, b):
    p = (a / b - 1) * 100
    return ("+" if p >= 0 else "−") + f"{abs(p):.1f} %"
def dm(s): return f"{int(s[8:10])}/{int(s[5:7])}"


def render(A):
    months = A['months']; cur, prev = months[-1], months[-2]
    y, mo = int(cur[0][:4]), int(cur[0][5:]); last = A['last_day']; upd = A['updated']; L = A['lots']
    yago = next((m for m in months if m[0] == f"{y-1}{cur[0][4:]}"), None)
    pm = MES[int(prev[0][5:])]; d1 = int(last[8:10]); n = cur[1]
    K = [("Petróleo", f(cur[2]) + " bpd", cur[2], prev[2], 2),
         ("Gas natural", f(cur[4]) + " MMPCD", cur[4], prev[4], 4),
         ("Líquidos de gas natural", f(cur[3]) + " bpd", cur[3], prev[3], 3)]
    corte = f"promedio 1–{d1} {MESC[mo]}."

    def spark(i):
        vals = [m[i] for m in months[-12:]]; lo, hi = min(vals), max(vals)
        pts = " ".join(f"{k*100/11:.1f},{38-(v-lo)/(hi-lo or 1)*34:.1f}" for k, v in enumerate(vals))
        return f'<svg class="spark" viewBox="0 0 100 40" preserveAspectRatio="none" aria-hidden="true"><polyline points="{pts}"/></svg>'

    def kpis(withspark):
        out = []
        for name, val, a, b, i in K:
            d = f"{pct(a,b)} vs. promedio de {pm} ({prev[1]} días)"
            if yago: d += f"<br>{pct(a, yago[i])} vs. promedio de {MES[mo]} {y-1} ({yago[1]} días)"
            out.append(f'<div class="kpi"><span class="kl">{name} · {corte}</span><span class="kv">{val}</span><span class="kd">{d}</span>{spark(i) if withspark else ""}</div>')
        return '<div class="kpis">' + "".join(out) + "</div>"

    period = f"Promedio 1–{d1} {MESC[mo]}. {y} ({n} días con datos)"
    act = f"{dm(upd[:10])}/{upd[:4]}"
    foot = (f'{period} · actualizado el {act} · Fuente: <a href="https://www.perupetro.com.pe/" target="_blank" rel="noopener">PeruPetro</a>'
            ' · Datos con fines informativos; prevalece la cifra oficial')
    home = (f'<section class="band prod"><div class="wrap"><div class="split start" style="margin-bottom:28px"><div><div class="rule"></div>'
            f'<p class="kick">Datos oficiales · se actualiza cada día</p><h2>Producción de hidrocarburos del Perú</h2></div>'
            f'<p class="lead">{period}: suma de la producción de esos días dividida entre {n}. Cada variación compara este promedio con el promedio completo del mes indicado. La línea muestra los últimos doce meses.</p></div>'
            f'{kpis(True)}<p class="pfoot">{foot} · <a class="more" href="produccion-peru.html">Ver gráficos y lotes</a></p></div></section>')

    def cols(i, unit, N=24):
        ms = months[-N:]; hi = max(m[i] for m in ms); c = []
        for k, m in enumerate(ms):
            lab = MESC[int(m[0][5:])] + (f" {m[0][2:4]}" if m[0][5:] == "12" else "")
            partial = " partial" if k == N - 1 and m[1] < 28 else ""
            c.append(f'<div class="col{partial}" title="{MESC[int(m[0][5:])]} {m[0][:4]}: {f(m[i])} {unit}"><span class="cv">{f(m[i]) if k in (N-1, N-13) else ""}</span>'
                     f'<span class="cb" style="height:{m[i]/hi*100:.1f}%"></span><span class="cl">{lab if k % 3 == 2 or k == N-1 else ""}</span></div>')
        return '<div class="cols24">' + "".join(c) + "</div>"

    def dcols(i, unit):
        ds = A['daily']; hi = max(d[i] for d in ds)
        return '<div class="cols24 daily">' + "".join(
            f'<div class="col" title="{dm(d[0])}: {f(d[i])} {unit}"><span class="cv"></span><span class="cb" style="height:{d[i]/hi*100:.1f}%"></span>'
            f'<span class="cl">{dm(d[0]) if (len(ds)-1-k) % 7 == 0 else ""}</span></div>' for k, d in enumerate(ds)) + "</div>"

    def bars(rows, unit):
        hi = rows[0][2]
        return '<div class="bars">' + "".join(
            f'<div class="bar"><span class="bn">Lote {l} · {op}</span><span class="bt"><span class="bf" style="width:{v/hi*100:.1f}%"></span></span><span class="bv">{f(v)} {unit}</span></div>'
            for l, op, v in rows) + "</div>"

    top2 = (L['pet'][0][2] + L['pet'][1][2]) / cur[2] * 100
    gas_top = sum(r[2] for r in L['gas']) / cur[4] * 100
    gl = [r[0] for r in L['gas']]
    yy = (" y " + pct(cur[2], yago[2]) + f" frente al mismo mes de {y-1}") if yago else ""
    page = f'''<section class="phead"><div class="wrap"><span class="kick">Datos oficiales · actualizado el {act}</span><h1>Producción de petróleo y gas del Perú</h1><p>Cifras fiscalizadas de PeruPetro por día y por lote, actualizadas automáticamente cada mañana.</p></div></section>
<section class="band"><div class="wrap"><article class="art wide">
<p class="byline">{period}. PeruPetro publica los datos con dos días de desfase.</p>
{kpis(False)}
<h2>Petróleo: {f(cur[2])} barriles diarios en {MES[mo]}</h2>
<p>Promedio mensual de petróleo y condensados, últimos 24 meses. {MES[mo].capitalize()} ({corte}) va {pct(cur[2],prev[2])} frente a {pm}{yy}.</p>
{cols(2, "bpd")}
<h2>Gas natural: {f(cur[4])} millones de pies cúbicos diarios</h2>
<p>Promedio mensual, últimos 24 meses. Los lotes {", ".join(gl[:-1])} y {gl[-1]} aportan el {gas_top:.0f} % del gas del país en {MES[mo]}.</p>
{cols(4, "MMPCD")}
<h2>Lotes que más producen en {MES[mo]}</h2>
<p class="pnote"><b>{period}.</b> Para cada lote, la producción fiscalizada de esos días se suma y se divide entre {n}. Es un promedio parcial del mes: cambia cada día hasta el cierre de {MES[mo]} y puede diferir del promedio mensual final.</p>
<p>Con este corte, los lotes {L['pet'][0][0]} y {L['pet'][1][0]} suman el {top2:.0f} % del petróleo nacional.</p>
<h3>Petróleo (bpd)</h3>{bars(L['pet'], "bpd")}
<h3>Gas natural (MMPCD)</h3>{bars(L['gas'], "MMPCD")}
<h3>Líquidos de gas natural (bpd)</h3>{bars(L['lgn'], "bpd")}
<h2>Últimos 30 días</h2>
<p>El petróleo se fiscaliza cuando se entrega a ductos, barcazas o refinerías, por eso la cifra diaria sube y baja mucho aunque los pozos produzcan de forma estable. Para leer la tendencia conviene mirar el promedio mensual.</p>
<div class="dgrid"><div><h3>Petróleo (bpd)</h3>{dcols(1, "bpd")}</div><div><h3>Gas natural (MMPCD)</h3>{dcols(3, "MMPCD")}</div></div>
<p class="src">Fuente: PeruPetro S.A., reporte de producción diaria fiscalizada por lote. Petróleo incluye condensados. bpd: barriles por día. MMPCD: millones de pies cúbicos por día. LGN: líquidos de gas natural. Los promedios del mes en curso son parciales (suma de los días con datos dividida entre el número de esos días) y cambian cada día hasta el cierre del mes; los meses cerrados se dividen entre sus días calendario. PeruPetro puede corregir cifras después de publicarlas.</p>
<p class="src" style="border:0;margin-top:0;padding-top:0"><b>Aviso.</b> MerKo Energy procesa y presenta estos datos con fines informativos y no los modifica. No constituyen una recomendación de inversión. Ante cualquier diferencia prevalece la cifra oficial de PeruPetro.</p>
<p><a class="more" href="noticias.html">Ver Noticias</a></p>
</article></div></section>'''
    return home, page


def reemplazar(path, tag, contenido):
    s = path.read_text(encoding="utf-8")
    a, b = f"<!-- {tag}:inicio -->", f"<!-- {tag}:fin -->"
    if a not in s or b not in s:
        raise SystemExit(f"Faltan marcadores {tag} en {path.name}")
    i, j = s.index(a) + len(a), s.index(b)
    nuevo = s[:i] + contenido + s[j:]
    if nuevo != s:
        path.write_text(nuevo, encoding="utf-8")


def main():
    args = sys.argv[1:]
    if "--json" in args:
        A = json.loads(pathlib.Path(args[args.index("--json") + 1]).read_text())
    else:
        html = pathlib.Path(args[args.index("--html") + 1]).read_text(encoding="utf-8") if "--html" in args else descargar()
        A = agregar(html)
    home, page = render(A)
    (ROOT / "data").mkdir(exist_ok=True)
    (ROOT / "data" / "produccion-peru.json").write_text(json.dumps(A, ensure_ascii=False, indent=1), encoding="utf-8")
    reemplazar(ROOT / "index.html", "produccion", home)
    reemplazar(ROOT / "produccion-peru.html", "produccion:pagina", page)
    print("OK", A["last_day"], A["months"][-1])
    hoy = datetime.datetime.now(datetime.timezone(datetime.timedelta(hours=-5))).date()
    atraso = (hoy - datetime.date.fromisoformat(A["last_day"])).days
    if "--json" not in args and atraso > 4:
        raise SystemExit(f"AVISO: PeruPetro no publica datos nuevos desde hace {atraso} días (último: {A['last_day']})")


if __name__ == "__main__":
    main()
