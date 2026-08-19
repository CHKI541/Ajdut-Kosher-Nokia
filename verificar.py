"""
Chequeo del sitio generado. Sale con codigo != 0 si algo esta roto, para que
la actualizacion automatica no publique una version defectuosa (por ejemplo si
la API oficial cambia de formato o devuelve vacio).

Uso:  python verificar.py site
"""

import os, re, sys, json
from html.parser import HTMLParser

SITE = sys.argv[1] if len(sys.argv) > 1 else "site"

# Pisos de seguridad: muy por debajo de lo real, solo para detectar un
# desastre (API caida, formato nuevo, respuesta vacia).
MIN_PRODUCTOS = 3000
MIN_CATEGORIAS = 80
MIN_PAGINAS = 200

fallos = []
avisos = []


def fallo(msg):
    fallos.append(msg)


# --------------------------------------------------------------- inventario

if not os.path.isdir(SITE):
    print("FALLO: no existe el directorio", SITE)
    sys.exit(1)

paginas = sorted(f for f in os.listdir(SITE) if f.endswith(".html"))
contenido = {f: open(os.path.join(SITE, f), encoding="utf-8").read() for f in paginas}

if len(paginas) < MIN_PAGINAS:
    fallo(f"solo {len(paginas)} paginas (minimo esperado {MIN_PAGINAS})")

if "index.html" not in paginas:
    fallo("falta index.html")
if "buscar.html" not in paginas:
    fallo("falta buscar.html")
if not os.path.exists(os.path.join(SITE, "datos.js")):
    fallo("falta datos.js")


# ------------------------------------------------------------- html valido

VOID = {"br", "hr", "meta", "img", "link", "input"}


class Chequeo(HTMLParser):
    def __init__(self):
        super().__init__()
        self.pila = []
        self.errores = []

    def handle_starttag(self, tag, attrs):
        if tag not in VOID:
            self.pila.append(tag)

    def handle_endtag(self, tag):
        if not self.pila or self.pila[-1] != tag:
            self.errores.append(tag)
        else:
            self.pila.pop()


for f, txt in contenido.items():
    c = Chequeo()
    c.feed(txt)
    if c.pila or c.errores:
        fallo(f"HTML mal formado en {f}: sin cerrar={c.pila} desbalanceado={c.errores[:3]}")


# --------------------------------------------------------- links y anclas

ids = {f: set(re.findall(r'id="([^"]+)"', t)) for f, t in contenido.items()}
alcanzables = set()
pendientes = ["index.html"]
rotos = []
anclas_rotas = []

while pendientes:
    pg = pendientes.pop()
    if pg in alcanzables:
        continue
    alcanzables.add(pg)
    for h in re.findall(r'href="([^"]+)"', contenido.get(pg, "")):
        if h.startswith(("http", "tel:", "mailto:")):
            continue
        destino, _, frag = h.partition("#")
        destino = destino or pg
        if destino.endswith(".html"):
            if destino not in contenido:
                rotos.append((pg, h))
                continue
            if frag and frag not in ids[destino]:
                anclas_rotas.append((pg, h))
            if destino not in alcanzables:
                pendientes.append(destino)

if rotos:
    fallo(f"{len(rotos)} links rotos, ej: {rotos[:3]}")
if anclas_rotas:
    fallo(f"{len(anclas_rotas)} anclas rotas, ej: {anclas_rotas[:3]}")

huerfanas = set(paginas) - alcanzables
if huerfanas:
    fallo(f"{len(huerfanas)} paginas inalcanzables, ej: {sorted(huerfanas)[:3]}")

# Toda pagina necesita una salida: estos telefonos no siempre tienen un boton
# de "atras" comodo, y una pagina sin links deja al usuario encerrado.
sin_salida = []
for f, t in contenido.items():
    if f == "index.html":
        continue
    destinos = [h for h in re.findall(r'href="([^"]+)"', t)
                if not h.startswith(("http", "tel:", "mailto:", "#"))]
    if not destinos:
        sin_salida.append(f)
if sin_salida:
    fallo(f"{len(sin_salida)} paginas sin ningun link de salida: {sin_salida[:3]}")


# ------------------------------------------------- recursos externos / JS

for f, t in contenido.items():
    for m in re.findall(r'src="([^"]+)"', t):
        if m != "datos.js":
            fallo(f"{f} carga un recurso externo: {m}")
    if re.search(r"<link[^>]+stylesheet", t, re.I):
        fallo(f"{f} usa una hoja de estilos externa")
    if "<img" in t.lower():
        fallo(f"{f} usa imagenes")

# fuera de buscar.html no deberia haber JavaScript
for f, t in contenido.items():
    if f != "buscar.html" and "<script" in t.lower():
        fallo(f"{f} tiene JavaScript (solo buscar.html deberia)")

# el buscador debe degradar sin JS
if "buscar.html" in contenido:
    if 'id="nojs"' not in contenido["buscar.html"]:
        fallo("buscar.html no tiene el bloque de respaldo sin JavaScript")
    if "letras.html" not in contenido["buscar.html"]:
        fallo("buscar.html no ofrece el indice alfabetico como alternativa")
    # sintaxis moderna que romperia navegadores viejos.
    # Se quitan antes los literales de texto y los comentarios: la lista de
    # apostrofes contiene un backtick como DATO, no como template literal.
    js = "\n".join(re.findall(r"<script>(.*?)</script>", contenido["buscar.html"], re.S))
    js = re.sub(r'"(?:[^"\\\n]|\\.)*"', '""', js)
    js = re.sub(r"'(?:[^'\\\n]|\\.)*'", "''", js)
    js = re.sub(r"//[^\n]*", "", js)
    js = re.sub(r"/\*.*?\*/", "", js, flags=re.S)
    for patron, nombre in [(r"=>", "arrow function"), (r"\blet\b", "let"),
                           (r"\bconst\b", "const"), (r"`", "template literal"),
                           (r"\bfetch\s*\(", "fetch"), (r"\bPromise\b", "Promise"),
                           (r"URLSearchParams", "URLSearchParams"),
                           (r"\.normalize\s*\(", "String.normalize"),
                           (r"\bclass\b\s+\w", "class")]:
        if re.search(patron, js):
            fallo(f"buscar.html usa {nombre}, incompatible con navegadores viejos")


# ------------------------------------------------------ datos del buscador

datos_path = os.path.join(SITE, "datos.js")
n_datos = 0
if os.path.exists(datos_path):
    d = open(datos_path, encoding="utf-8").read()
    m = re.search(r'var DATOS=("(?:[^"\\]|\\.)*");', d, re.S)
    if not m:
        fallo("datos.js no tiene un DATOS parseable")
    else:
        try:
            filas = json.loads(m.group(1)).split("\n")
        except ValueError as e:
            filas = []
            fallo(f"DATOS de datos.js no es una cadena JSON valida: {e}")
        n_datos = len(filas)
        if n_datos < MIN_PRODUCTOS:
            fallo(f"datos.js trae {n_datos} productos (minimo {MIN_PRODUCTOS})")
        malas = [i for i, f_ in enumerate(filas) if len(f_.split("\t")) != 6]
        if malas:
            fallo(f"{len(malas)} filas de datos.js con columnas incorrectas")
    for var in ["CERT", "PARVE", "CATN", "CATF", "FECHA"]:
        if f"var {var}=" not in d:
            fallo(f"datos.js no define {var}")
    # cada archivo de categoria referenciado debe existir
    mc = re.search(r"var CATF=(\[.*?\]);", d, re.S)
    if mc:
        faltan = [x for x in json.loads(mc.group(1)) if x not in contenido]
        if faltan:
            fallo(f"CATF apunta a paginas inexistentes: {faltan[:3]}")


# --------------------------------------------- coherencia con la portada

if "index.html" in contenido:
    cnts = [int(x) for x in re.findall(r"</a> <small>\((\d+)\)</small>", contenido["index.html"])]
    total_portada = sum(cnts)
    if total_portada < MIN_PRODUCTOS:
        fallo(f"la portada suma {total_portada} productos (minimo {MIN_PRODUCTOS})")
    if n_datos and total_portada != n_datos:
        fallo(f"portada suma {total_portada} pero datos.js tiene {n_datos}")
    n_cats = len(re.findall(r'href="c\d+\.html"', contenido["index.html"]))
    if n_cats < MIN_CATEGORIAS:
        fallo(f"solo {n_cats} categorias en la portada (minimo {MIN_CATEGORIAS})")

# paginas sospechosamente pesadas para un telefono basico
pesadas = [(f, os.path.getsize(os.path.join(SITE, f)) // 1024)
           for f in paginas if os.path.getsize(os.path.join(SITE, f)) > 40 * 1024]
if pesadas:
    avisos.append(f"paginas de mas de 40 KB: {pesadas[:5]}")


# ------------------------------------------------------------- resultado

print(f"paginas: {len(paginas)} | alcanzables: {len(alcanzables)} | "
      f"productos en datos.js: {n_datos}")
for a in avisos:
    print("AVISO:", a)

if fallos:
    print(f"\n{len(fallos)} FALLO(S):")
    for f_ in fallos:
        print("  -", f_)
    sys.exit(1)

print("\nTodo OK.")
