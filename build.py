"""
Genera la Lista Kosher de Ajdut Kosher (kosher.org.ar) como sitio estatico
en HTML puro, sin JavaScript ni CSS externo, para el navegador basico de los
Nokia 215/220/225/235/3210 4G (2024) via plataforma Cloud Phone.

Fuente de datos: API publica del sitio oficial
  https://www.kosher.org.ar/api/categorias.php
  https://www.kosher.org.ar/api/products.php
"""

import json, html, unicodedata, math, os, re

CAT_JSON = "/tmp/cat_verify.json"
PROD_JSON = "/tmp/prod_verify.json"
OUT = "/sessions/wonderful-tender-einstein/mnt/outputs/lista-kosher-nokia"
PAGE_SIZE = 50          # productos por pagina de categoria
IDX_PAGE_SIZE = 60      # productos por pagina del indice alfabetico
SNAPSHOT_DATE = "18/08/2026"

os.makedirs(OUT, exist_ok=True)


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

cats = json.load(open(CAT_JSON, encoding="utf-8"))
prods = json.load(open(PROD_JSON, encoding="utf-8"))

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
        body = ['<p><a href="buscar.html">&laquo; Buscar producto</a></p>',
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
        body.append('<p><a href="buscar.html">&laquo; Buscar producto</a><br>'
                    '<a href="index.html">&laquo; Inicio</a></p>')
        total_bytes += write(prod_file(l, page), f"Productos con {l}", body)
        files_written += 1

# portada del buscador alfabetico
body = ['<p><a href="index.html">&laquo; Inicio</a></p>',
        "<h1>Buscar producto</h1>",
        "<p><small>Elegi la primera letra del nombre del producto.</small></p>",
        "<hr>"]
for l in prod_letters:
    body.append(f'<p><a href="{prod_file(l)}">{l}</a> '
                f'<small>({len(prod_by_letter[l])} productos)</small></p>')
body += ["<hr>", '<p><a href="index.html">&laquo; Inicio</a></p>']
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
        '<p><b><a href="buscar.html">&#9656; Buscar un producto por nombre</a></b></p>',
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
print("Peso total: %.1f KB" % (total_bytes / 1024))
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
