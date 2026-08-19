"""
Genera la Lista Kosher de Ajdut Kosher (kosher.org.ar) como sitio estatico
en HTML puro, sin JavaScript ni CSS externo, para el navegador basico de los
Nokia 215/220/225/235/3210 4G (2024) via plataforma Cloud Phone.

Fuente de datos: API publica del sitio oficial
  https://www.kosher.org.ar/api/categorias.php
  https://www.kosher.org.ar/api/products.php
"""

import json, html, unicodedata, math, os, re, sys, datetime
import urllib.request

API = "https://www.kosher.org.ar/api/"
UA = ("Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 "
      "(KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36")

OUT = sys.argv[1] if len(sys.argv) > 1 else "site"
PAGE_SIZE = 50          # productos por pagina de categoria
IDX_PAGE_SIZE = 60      # productos por pagina del indice alfabetico
RESULT_LIMIT = 120      # maximo de resultados mostrados por busqueda

os.makedirs(OUT, exist_ok=True)


def api_get(endpoint):
    """Descarga un endpoint de la API oficial (rechaza peticiones sin UA)."""
    req = urllib.request.Request(
        API + endpoint,
        headers={"User-Agent": UA,
                 "Accept": "application/json, text/plain, */*",
                 "Referer": "https://www.kosher.org.ar/index.html"})
    with urllib.request.urlopen(req, timeout=60) as r:
        return json.loads(r.read().decode("utf-8"))


def load(endpoint, cache):
    """Baja datos frescos del sitio oficial.

    Por defecto siempre descarga, que es el sentido de regenerar el sitio.
    Con LK_CACHE=1 reutiliza la copia local (util para desarrollo offline).
    """
    if os.environ.get("LK_CACHE") == "1" and os.path.exists(cache):
        return json.load(open(cache, encoding="utf-8"))
    data = api_get(endpoint)
    try:
        with open(cache, "w", encoding="utf-8") as f:
            json.dump(data, f, ensure_ascii=False)
    except OSError:
        pass
    return data


SNAPSHOT_DATE = datetime.date.today().strftime("%d/%m/%Y")


# ---------------------------------------------------------------- utilidades

def fix_mojibake(s):
    """Algunos registros del origen vienen doble-codificados (Ã­ en vez de i)."""
    if not isinstance(s, str) or ('Ã' not in s and 'Â' not in s):
        return s
    try:
        return s.encode('latin1').decode('utf-8')
    except (UnicodeEncodeError, UnicodeDecodeError):
        return s


def esc(s):
    return html.escape(fix_mojibake((s or "")).strip(), quote=True)


def strip_accents(s):
    return ''.join(c for c in unicodedata.normalize('NFKD', s or '')
                   if not unicodedata.combining(c))


def sort_key(s):
    return strip_accents(s or "").lower()


def first_letter(s):
    for ch in strip_accents(s or "").strip():
        if ch.isalpha():
            return ch.upper()
        if ch.isdigit():
            return '#'
    return '#'


def desc_to_paragraphs(raw):
    """Convierte la descripcion HTML del origen en parrafos de texto plano.

    Ojo: el texto viene pegado desde Word y trae saltos de linea literales en
    medio de las oraciones. Solo las etiquetas de bloque marcan parrafo real,
    asi que se usa un centinela y recien despues se aplastan los \n del origen.
    """
    if not raw:
        return []
    SEP = '\x00'
    s = fix_mojibake(raw)
    s = re.sub(r'(?i)<\s*(br|/p|/div|/li|/h\d|/tr)[^>]*>', SEP, s)
    s = re.sub(r'(?i)<\s*li[^>]*>', SEP + '- ', s)
    s = re.sub(r'<[^>]+>', '', s)
    s = html.unescape(s).replace('\xa0', ' ')
    parts = [re.sub(r'\s+', ' ', p).strip() for p in s.split(SEP)]
    return [p for p in parts if p]


def page_shell(title, body_html):
    return (
        '<!DOCTYPE html>\n<html lang="es">\n<head>\n'
        '<meta charset="UTF-8">\n'
        '<meta name="viewport" content="width=device-width, initial-scale=1">\n'
        f'<title>{esc(title)}</title>\n'
        '</head>\n'
        '<body style="margin:0;padding:10px 12px;font-family:sans-serif;">\n'
        f'{body_html}\n'
        '</body>\n</html>\n'
    )


def write(fname, title, body_parts):
    out = page_shell(title, "\n".join(body_parts))
    with open(os.path.join(OUT, fname), "w", encoding="utf-8") as f:
        f.write(out)
    return len(out.encode("utf-8"))


# ------------------------------------------------------------------- datos

cats = load("categorias.php", "/tmp/cat_verify.json")
prods = load("products.php", "/tmp/prod_verify.json")

cat_ids = set(c['id'] for c in cats)
valid = [p for p in prods if p.get('rubroId') in cat_ids]

by_cat = {}
for p in valid:
    by_cat.setdefault(p['rubroId'], []).append(p)
for cid in by_cat:
    by_cat[cid].sort(key=lambda p: sort_key(p.get('descripcion', '')))

cats_sorted = sorted(cats, key=lambda c: sort_key(c['nombre']))
catname = {c['id']: c['nombre'] for c in cats}
catdesc = {c['id']: desc_to_paragraphs(c.get('descripcion', '')) for c in cats}

TOTAL_PRODS = len(valid)
TOTAL_CATS = len(cats_sorted)

files_written = 0
total_bytes = 0


def cat_file(cid, page=1):
    return f"c{cid}.html" if page == 1 else f"c{cid}-{page}.html"


def info_file(cid):
    return f"c{cid}-info.html"


def tags_of(p):
    t = [esc(p.get('codigoNombre', '')), esc(p.get('lecheparve', ''))]
    if p.get('sintacc') == 'Si':
        t.append('Sin TACC')
    return ' &middot; '.join(x for x in t if x)


def product_block(p, show_cat=False):
    out = f"<p><b>{esc(p.get('descripcion',''))}</b>"
    marca = esc(p.get('marca', ''))
    if marca:
        out += f"<br><small>{marca}</small>"
    tl = tags_of(p)
    if tl:
        out += f"<br><small>{tl}</small>"
    if show_cat:
        cid = p['rubroId']
        out += (f'<br><small>en <a href="{cat_file(cid)}">'
                f'{esc(catname.get(cid,""))}</a></small>')
    out += "</p>\n<hr>\n"
    return out


# ------------------------------------------------- paginas de info por rubro

for c in cats_sorted:
    cid, nombre = c['id'], c['nombre']
    paras = catdesc.get(cid) or []
    n = len(by_cat.get(cid, []))
    if not paras or n == 0:
        continue            # si no hay productos la descripcion va inline
    body = [f'<p><a href="{cat_file(cid)}">&laquo; {esc(nombre)}</a></p>',
            f"<h1>{esc(nombre)}</h1>",
            "<p><small>Informacion de la categoria</small></p>", "<hr>"]
    body += [f"<p>{esc(p)}</p>" for p in paras]
    body += ["<hr>",
             f'<p><a href="{cat_file(cid)}">&laquo; Productos de {esc(nombre)}</a><br>'
             f'<a href="index.html#L{first_letter(nombre)}">&laquo; Categorias</a></p>']
    total_bytes += write(info_file(cid), f"{nombre} - info", body)
    files_written += 1


# ---------------------------------------------------- paginas de categoria

for c in cats_sorted:
    cid, nombre = c['id'], c['nombre']
    letter = first_letter(nombre)
    items = by_cat.get(cid, [])
    n = len(items)
    paras = catdesc.get(cid) or []
    npages = max(1, math.ceil(n / PAGE_SIZE))

    for page in range(1, npages + 1):
        chunk = items[(page - 1) * PAGE_SIZE: page * PAGE_SIZE]
        body = [f'<p><a href="index.html#L{letter}">&laquo; Categorias</a></p>',
                f"<h1>{esc(nombre)}</h1>"]
        if n == 0:
            if paras:
                body += [f"<p>{esc(p)}</p>" for p in paras]
            else:
                body.append("<p><small>Sin productos ni informacion "
                            "cargados en esta categoria.</small></p>")
        else:
            body.append(f"<p><small>{n} productos"
                        + (f" &middot; pagina {page} de {npages}" if npages > 1 else "")
                        + "</small></p>")
            if paras and page == 1:
                body.append(f'<p><a href="{info_file(cid)}">'
                            '&#9656; Informacion de esta categoria</a></p>')
            body.append("<hr>")
            body += [product_block(p) for p in chunk]

        nav = []
        if page > 1:
            nav.append(f'<a href="{cat_file(cid, page-1)}">&laquo; Anterior</a>')
        if page < npages:
            nav.append(f'<a href="{cat_file(cid, page+1)}">Siguiente &raquo;</a>')
        if nav:
            body.append("<p>" + " &nbsp;|&nbsp; ".join(nav) + "</p>")
        body.append(f'<p><a href="index.html#L{letter}">&laquo; Categorias</a></p>')

        total_bytes += write(cat_file(cid, page), f"{nombre} - Lista Kosher", body)
        files_written += 1


# ------------------------------- indice alfabetico de productos (busqueda)

prod_by_letter = {}
for p in valid:
    prod_by_letter.setdefault(first_letter(p.get('descripcion', '')), []).append(p)
for l in prod_by_letter:
    prod_by_letter[l].sort(key=lambda p: (sort_key(p.get('descripcion', '')),
                                          sort_key(p.get('marca', ''))))

prod_letters = sorted(prod_by_letter, key=lambda x: (x == '#', x))


def prod_file(letter, page=1):
    safe = 'num' if letter == '#' else letter
    return f"p-{safe}.html" if page == 1 else f"p-{safe}-{page}.html"


letter_bar = " ".join(f'<a href="{prod_file(l)}">{l}</a>' for l in prod_letters)

for l in prod_letters:
    items = prod_by_letter[l]
    npages = max(1, math.ceil(len(items) / IDX_PAGE_SIZE))
    for page in range(1, npages + 1):
        chunk = items[(page - 1) * IDX_PAGE_SIZE: page * IDX_PAGE_SIZE]
        body = ['<p><a href="letras.html">&laquo; Indice alfabetico</a></p>',
                f"<h1>Productos con {l}</h1>",
                f"<p><small>{len(items)} productos"
                + (f" &middot; pagina {page} de {npages}" if npages > 1 else "")
                + "</small></p>",
                f"<p>{letter_bar}</p>", "<hr>"]
        body += [product_block(p, show_cat=True) for p in chunk]
        nav = []
        if page > 1:
            nav.append(f'<a href="{prod_file(l, page-1)}">&laquo; Anterior</a>')
        if page < npages:
            nav.append(f'<a href="{prod_file(l, page+1)}">Siguiente &raquo;</a>')
        if nav:
            body.append("<p>" + " &nbsp;|&nbsp; ".join(nav) + "</p>")
        body.append('<p><a href="letras.html">&laquo; Indice alfabetico</a><br>'
                    '<a href="index.html">&laquo; Inicio</a></p>')
        total_bytes += write(prod_file(l, page), f"Productos con {l}", body)
        files_written += 1

# portada del indice alfabetico (ruta sin JavaScript)
body = ['<p><a href="index.html">&laquo; Inicio</a></p>',
        "<h1>Indice alfabetico</h1>",
        "<p><small>Elegi la primera letra del nombre del producto.<br>"
        'Si tu telefono permite escribir, es mas rapido el '
        '<a href="buscar.html">buscador</a>.</small></p>',
        "<hr>"]
for l in prod_letters:
    body.append(f'<p><a href="{prod_file(l)}">{l}</a> '
                f'<small>({len(prod_by_letter[l])} productos)</small></p>')
body += ["<hr>", '<p><a href="index.html">&laquo; Inicio</a></p>']
total_bytes += write("letras.html", "Indice alfabetico - Lista Kosher", body)
files_written += 1


# ------------------------------------------- datos compactos del buscador

CERTS = sorted({p.get('codigoNombre', '') for p in valid})
PARVES = sorted({p.get('lecheparve', '') for p in valid})
CAT_ORDER = sorted(cat_ids, key=int)
CAT_POS = {c: i for i, c in enumerate(CAT_ORDER)}

rows = []
for p in sorted(valid, key=lambda p: (sort_key(p.get('descripcion', '')),
                                      sort_key(p.get('marca', '')))):
    rows.append("\t".join([
        fix_mojibake(p.get('descripcion', '')).strip(),
        fix_mojibake(p.get('marca', '')).strip(),
        str(CERTS.index(p.get('codigoNombre', ''))),
        str(PARVES.index(p.get('lecheparve', ''))),
        '1' if p.get('sintacc') == 'Si' else '0',
        str(CAT_POS[p['rubroId']])]))

datos = (
    "var CERT=" + json.dumps(CERTS, ensure_ascii=False) + ";\n"
    "var PARVE=" + json.dumps(PARVES, ensure_ascii=False) + ";\n"
    "var CATN=" + json.dumps([catname[c] for c in CAT_ORDER], ensure_ascii=False) + ";\n"
    "var CATF=" + json.dumps([cat_file(c) for c in CAT_ORDER], ensure_ascii=False) + ";\n"
    "var FECHA=" + json.dumps(SNAPSHOT_DATE) + ";\n"
    "var DATOS=" + json.dumps("\n".join(rows), ensure_ascii=False) + ";\n"
)
with open(os.path.join(OUT, "datos.js"), "w", encoding="utf-8") as f:
    f.write(datos)
datos_kb = len(datos.encode("utf-8")) / 1024
total_bytes += len(datos.encode("utf-8"))
files_written += 1


# ------------------------------------------------------ pagina del buscador
# JS deliberadamente "viejo": var, sin arrow functions, sin template literals,
# sin fetch/Promise/URLSearchParams, sin String.normalize. Asi corre tanto en
# el Chromium del servidor de Cloud Phone como en navegadores muy limitados.

BUSCADOR_JS = r"""
// Pares (con acento, sin acento). El indice par identifica al acentuado.
var ACC = "áaéeíióoúuüuñn"
        + "àaèeìiòoùu"
        + "âaêeîiôoûuçc";
// El mismo producto figura como Hellmann's / Hellmann´s / Hellmanns:
// los apostrofes se descartan para que las tres formas coincidan.
var APOS = "'´’‘`ʼʾ";

function norm(s) {
  s = s.toLowerCase();
  var out = "", i, j, c;
  for (i = 0; i < s.length; i++) {
    c = s.charAt(i);
    j = ACC.indexOf(c);
    if (j >= 0 && j % 2 === 0) { out += ACC.charAt(j + 1); continue; }
    if (APOS.indexOf(c) >= 0) { continue; }
    if ((c >= "a" && c <= "z") || (c >= "0" && c <= "9") || c === " ") {
      out += c; continue;
    }
    out += " ";   // cualquier otra puntuacion separa palabras
  }
  return out;
}

var FILAS = DATOS.split("\n");
var CLAVE = [];
var i;
for (i = 0; i < FILAS.length; i++) {
  FILAS[i] = FILAS[i].split("\t");
  CLAVE[i] = norm(FILAS[i][0] + " " + FILAS[i][1]);
}

function param(name) {
  var m = new RegExp("[?&]" + name + "=([^&]*)").exec(window.location.search);
  return m ? decodeURIComponent(m[1].replace(/\+/g, " ")) : "";
}

function esc(s) {
  return s.replace(/&/g, "&amp;").replace(/</g, "&lt;").replace(/>/g, "&gt;");
}

function buscar() {
  var q = document.getElementById("q").value;
  var soloTacc = document.getElementById("tacc").checked;
  var palabras = norm(q).split(" "), limpias = [], k;
  for (k = 0; k < palabras.length; k++) {
    if (palabras[k] !== "") limpias.push(palabras[k]);
  }

  var out = document.getElementById("res");
  if (limpias.length === 0 && !soloTacc) {
    out.innerHTML = "<p><small>Escribi el nombre o la marca del producto"
                  + " y apreta Buscar.</small></p>";
    return false;
  }

  var hits = [], n, w, ok;
  for (n = 0; n < FILAS.length; n++) {
    if (soloTacc && FILAS[n][4] !== "1") continue;
    ok = true;
    for (w = 0; w < limpias.length; w++) {
      if (CLAVE[n].indexOf(limpias[w]) === -1) { ok = false; break; }
    }
    if (ok) { hits.push(n); if (hits.length > LIMITE) break; }
  }

  var cortado = hits.length > LIMITE;
  if (cortado) hits.length = LIMITE;

  if (hits.length === 0) {
    out.innerHTML = "<p><b>Sin resultados.</b></p><p><small>Proba con menos"
                  + " palabras, o con la marca sola. Tambien podes mirar el"
                  + " <a href=\"letras.html\">indice alfabetico</a>.</small></p>";
    return false;
  }

  var h = "<p><small>" + (cortado ? "Primeros " + LIMITE : hits.length)
        + (hits.length === 1 ? " resultado" : " resultados") + "</small></p><hr>";
  var f, r;
  for (r = 0; r < hits.length; r++) {
    f = FILAS[hits[r]];
    h += "<p><b>" + esc(f[0]) + "</b>";
    if (f[1] !== "") h += "<br><small>" + esc(f[1]) + "</small>";
    h += "<br><small>" + esc(CERT[+f[2]]) + " &middot; " + esc(PARVE[+f[3]]);
    if (f[4] === "1") h += " &middot; Sin TACC";
    h += "</small>";
    h += "<br><small>en <a href=\"" + CATF[+f[5]] + "\">"
       + esc(CATN[+f[5]]) + "</a></small></p><hr>";
  }
  if (cortado) {
    h += "<p><small>Hay mas resultados. Agrega una palabra para"
       + " achicar la busqueda.</small></p>";
  }
  out.innerHTML = h;
  return false;
}

function iniciar() {
  document.getElementById("nojs").style.display = "none";
  document.getElementById("caja").style.display = "block";
  var q = param("q");
  if (q !== "") { document.getElementById("q").value = q; buscar(); }
}
"""


body = [
    '<p><a href="index.html">&laquo; Inicio</a></p>',
    "<h1>Buscar producto</h1>",
    '<div id="nojs">',
    "<p>Este buscador necesita JavaScript.</p>",
    '<p><a href="letras.html"><b>&#9656; Buscar por letra inicial</b></a><br>'
    '<small>Funciona en cualquier telefono, sin escribir.</small></p>',
    "</div>",
    '<div id="caja" style="display:none">',
    '<form onsubmit="return buscar()" action="buscar.html" method="get">',
    '<p><input type="text" id="q" name="q" size="18" '
    'placeholder="nombre o marca"> '
    '<input type="submit" value="Buscar"></p>',
    '<p><label><input type="checkbox" id="tacc" onclick="buscar()"> '
    "Solo Sin TACC</label></p>",
    "</form>",
    "<hr>",
    '<div id="res"><p><small>Escribi el nombre o la marca del producto '
    "y apreta Buscar.</small></p></div>",
    "<hr>",
    f'<p><small>{TOTAL_PRODS} productos &middot; datos del {SNAPSHOT_DATE}<br>'
    '<a href="letras.html">Indice alfabetico</a> &middot; '
    '<a href="index.html">Categorias</a></small></p>',
    "</div>",
    f"<script>var LIMITE={RESULT_LIMIT};</script>",
    '<script src="datos.js"></script>',
    "<script>" + BUSCADOR_JS + "iniciar();</script>",
]
total_bytes += write("buscar.html", "Buscar producto - Lista Kosher", body)
files_written += 1


# --------------------------------------------------------------- portada

letters = sorted(set(first_letter(c['nombre']) for c in cats_sorted))
cats_by_letter = {}
for c in cats_sorted:
    cats_by_letter.setdefault(first_letter(c['nombre']), []).append(c)

body = ["<h1>Lista Kosher</h1>",
        "<p><small>Ajdut Kosher &mdash; version liviana para telefonos basicos.<br>"
        f"Datos oficiales de kosher.org.ar &middot; snapshot del {SNAPSHOT_DATE}.<br>"
        f"{TOTAL_CATS} categorias &middot; {TOTAL_PRODS} productos.</small></p>",
        "<hr>",
        '<p><b><a href="buscar.html">&#9656; Buscar por nombre o marca</a></b><br>'
        '<small>o el <a href="letras.html">indice alfabetico</a>, '
        "sin escribir</small></p>",
        "<hr>",
        "<h2>Categorias</h2>",
        "<p>" + " ".join(f'<a href="#L{l}">{l}</a>' for l in letters) + "</p>",
        "<hr>"]

for l in letters:
    body.append(f'<h3 id="L{l}">{l}</h3>')
    lines = []
    for c in cats_by_letter[l]:
        n = len(by_cat.get(c['id'], []))
        extra = f'<small>({n})</small>' if n else '<small>(info)</small>'
        lines.append(f'<a href="{cat_file(c["id"])}">{esc(c["nombre"])}</a> {extra}<br>')
    body.append("<p>" + "\n".join(lines) + "</p>")

body += ["<hr>",
         "<p><small><b>Ajdut Kosher</b><br>"
         'Tel: <a href="tel:+541147876712">+54-11-4787-6712</a><br>'
         'Cel: <a href="tel:+5491156360072">+54-911-5636-0072</a><br>'
         "Moldes 2449, CABA, Argentina<br>"
         "Sitio oficial: kosher.org.ar</small></p>"]

total_bytes += write("index.html", "Lista Kosher - Ajdut Kosher", body)
files_written += 1


# ---------------------------------------------------------------- reporte

print("Archivos generados:", files_written)
print("Peso total: %.1f KB (incluye datos.js de %.1f KB)"
      % (total_bytes / 1024, datos_kb))
print("Categorias: %d | Productos: %d" % (TOTAL_CATS, TOTAL_PRODS))
print("Categorias con texto informativo:",
      sum(1 for c in cats if catdesc.get(c['id'])))
print("Letras de categoria:", letters)
print("Letras de producto:", prod_letters)

sizes = sorted(((os.path.getsize(os.path.join(OUT, f)), f)
                for f in os.listdir(OUT) if f.endswith('.html')), reverse=True)
print("Pagina mas pesada: %s (%.1f KB) | promedio %.1f KB"
      % (sizes[0][1], sizes[0][0] / 1024,
         sum(s for s, _ in sizes) / len(sizes) / 1024))
