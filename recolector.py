import gzip, json, time, urllib.request
from pathlib import Path
from urllib.parse import unquote_plus

MUNDO = "es149"  # Lemnos
DATOS = Path("datos")

def descargar(nombre):
    url = f"https://{MUNDO}.grepolis.com/data/{nombre}.txt.gz"
    pet = urllib.request.Request(url, headers={"User-Agent": "grepo-stats"})
    with urllib.request.urlopen(pet, timeout=60) as r:
        texto = gzip.decompress(r.read()).decode("utf-8")
    return [l.split(",") for l in texto.splitlines() if l]

def num(v):
    return int(v) if v else 0

def guardar(ruta, filas):
    # Una línea por registro: así el repositorio crece mucho menos
    ruta.parent.mkdir(parents=True, exist_ok=True)
    cuerpo = ",\n".join(json.dumps(f, ensure_ascii=False) for f in filas)
    ruta.write_text(f"[\n{cuerpo}\n]\n", encoding="utf-8")

def leer(ruta):
    return json.loads(ruta.read_text(encoding="utf-8")) if ruta.exists() else []

def main():
    ahora = int(time.time())
    atq = {num(f[1]): num(f[2]) for f in descargar("player_kills_att")}
    dfn = {num(f[1]): num(f[2]) for f in descargar("player_kills_def")}
    tot = {num(f[1]): num(f[2]) for f in descargar("player_kills_all")}

    jugadores = sorted(({
        "id": num(f[0]), "nombre": unquote_plus(f[1]), "alianza": num(f[2]),
        "puntos": num(f[3]), "ranking": num(f[4]), "ciudades": num(f[5]),
        "atq": atq.get(num(f[0]), 0), "def": dfn.get(num(f[0]), 0),
        "total": tot.get(num(f[0]), 0),
    } for f in descargar("players")), key=lambda j: j["id"])

    alianzas = sorted(({
        "id": num(f[0]), "nombre": unquote_plus(f[1]), "puntos": num(f[2]),
        "ciudades": num(f[3]), "miembros": num(f[4]), "ranking": num(f[5]),
    } for f in descargar("alliances")), key=lambda a: a["id"])

    ciudades = sorted(([num(f[0]), num(f[1]), unquote_plus(f[2]),
        num(f[3]), num(f[4]), num(f[5]), num(f[6])]
        for f in descargar("towns")), key=lambda c: c[0])

        islas = sorted([num(v) for v in f[:5]] for f in descargar("islands"))

    nombres = {c[0]: c[2] for c in ciudades}
    conquistas = sorted((dict(
        ciudad_id=num(f[0]), ciudad=nombres.get(num(f[0]), "?"),
        fecha=num(f[1]), nuevo=num(f[2]), anterior=num(f[3]),
        alianza_nueva=num(f[4]), alianza_anterior=num(f[5]),
        puntos=num(f[6]), bbcode=f"[town]{num(f[0])}[/town]")
        for f in descargar("conquers")),
        key=lambda c: c["fecha"], reverse=True)[:2000]

    # Cambios de alianza respecto a la descarga anterior
    antes = {j["id"]: j["alianza"] for j in leer(DATOS / "jugadores.json")}
    cambios = leer(DATOS / "cambios_alianza.json")
    for j in jugadores:
        if j["id"] in antes and antes[j["id"]] != j["alianza"]:
            cambios.append({"fecha": ahora, "jugador": j["id"],
                "de": antes[j["id"]], "a": j["alianza"]})

    guardar(DATOS / "jugadores.json", jugadores)
    guardar(DATOS / "alianzas.json", alianzas)
    guardar(DATOS / "ciudades.json", ciudades)
    guardar(DATOS / "islas.json", islas)
    guardar(DATOS / "conquistas.json", conquistas)
    guardar(DATOS / "cambios_alianza.json", cambios)

    # Una foto por día para las gráficas de crecimiento
    dia = time.strftime("%Y-%m-%d", time.gmtime(ahora))
    guardar(DATOS / "historial" / f"{dia}.json",
        [[j["id"], j["puntos"], j["ciudades"], j["atq"], j["def"], j["total"]]
         for j in jugadores])
    print(f"{len(jugadores)} jugadores, {len(alianzas)} alianzas")

if __name__ == "__main__":
    main()
