# LISTA KOSHER — Versión liviana para Nokia (Cloud Phone / S30+)

Sitio web estático ultra-liviano (327 páginas `.html`) con la **Lista Kosher de Ajdut Kosher** ([kosher.org.ar](https://www.kosher.org.ar/#/listakosher)), reconstruido en HTML puro sin dependencias externas pesadas, optimizado para el navegador de los teléfonos **Nokia 215 / 220 / 225 / 235 / 3210 4G (2024)** y dispositivos equivalentes.

---

## 📦 Contenido
- **104 categorías**
- **4.535 productos** (nombre, marca, certificación *Mehadrin / Kosher / Bitul 60*, condición *Láctea / Parve*, e indicación de *Sin TACC*).
- **85 textos informativos oficiales** con las reglas de cashrut por rubro.
- **Actualización automática:** Se regenera automáticamente todos los días mediante GitHub Actions con datos frescos de la API oficial.

---

## 📱 Tres formas de encontrar un producto

1. **🔍 Buscador por texto o marca (`buscar.html`):**
   * Permite escribir nombre o marca (ej. *"arroz"*, *"nestle"*, *"mermelada light"*).
   * Tolera acentos, mayúsculas y diferentes tipos de apóstrofes.
   * Filtro opcional para productos **Sin TACC**.
   * Búsqueda instantánea y offline una vez cargada la página (datos embebidos en `datos.js`).
2. **🔤 Índice alfabético (`letras.html`):**
   * Elegir la primera letra del producto para navegar en orden alfabético. No requiere escribir nada, ideal si el teléfono no tiene teclado QWERTY o no ejecuta JS.
3. **📂 Por categoría (`index.html`):**
   * Barra de acceso directo por letras y listado de todas las categorías oficiales con sus respectivas reglas de cashrut.

---

## ⚙️ Actualización Automática (GitHub Actions)

El repositorio incluye el workflow [`.github/workflows/actualizar.yml`](.github/workflows/actualizar.yml) que:
1. Se ejecuta automáticamente **todos los días a las 06:00 (hora de Argentina / 09:00 UTC)** o manualmente desde la pestaña **Actions** > **Run workflow**.
2. Descarga los datos frescos de la API de `kosher.org.ar`.
3. Regenera el sitio completo con `build.py`.
4. Ejecuta pruebas de calidad con `verificar.py` (cero links rotos, integridad de datos).
5. Publica automáticamente en **GitHub Pages**.

---

## 🚀 Puesta en marcha en GitHub Pages

1. En este repositorio en GitHub, ve a **Settings** > **Pages**.
2. En **Build and deployment** > **Source**, selecciona **`GitHub Actions`**.
3. Ve a la pestaña **Actions** > selecciona **"Actualizar Lista Kosher"** > haz clic en **Run workflow**.
4. En unos instantes, tu web estará publicada en:
   👉 **`https://chki541.github.io/Ajdut-Kosher-Nokia/`**

---

## 📲 Cómo instalarlo como app en el Nokia (Cloud Phone)

1. **Modo desarrollador:** En el Nokia, ve a `Menú` > `Opciones / About` > presiona varias veces la tecla derecha del pad.
2. **Registrar equipo:** Entra en [cloudfone.com/my](https://www.cloudfone.com/my) y vincula tu teléfono con el/los IMEI.
3. **Crear Widget / App:**
   - Haz clic en `+` junto a *Widget list*.
   - **Nombre:** `Lista Kosher`
   - **Icono:** Selecciona [`icon-80x80.png`](icon-80x80.png) (incluido en el repositorio).
   - **URL:** La URL pública de tu GitHub Pages (ej. `https://chki541.github.io/Ajdut-Kosher-Nokia/index.html`).
4. Abre la sección de apps en tu Nokia: aparecerá la aplicación lista para usar.

---

## 🛠️ Herramientas de desarrollo
- `python build.py site`: Regenera todo el sitio a partir de la API oficial.
- `python verificar.py site`: Verifica que las 327 páginas respondan correctamente, no haya links rotos y los 4.535 productos estén presentes.
