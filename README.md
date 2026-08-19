# LISTA KOSHER — Versión liviana para Nokia (Cloud Phone / S30+)

Sitio web estático ultra-liviano (326 páginas `.html`) con la **Lista Kosher de Ajdut Kosher** ([kosher.org.ar](https://www.kosher.org.ar/#/listakosher)), reconstruido en HTML puro sin JavaScript ni CSS externo, optimizado para el navegador básico de los teléfonos **Nokia 215 / 220 / 225 / 235 / 3210 4G (2024)** y dispositivos equivalentes.

---

## 📦 Contenido
- **104 categorías**
- **4.535 productos** (nombre, marca, certificación *Mehadrin / Kosher / Bitul 60*, condición *Láctea / Parve*, e indicación de *Sin TACC*)
- **85 textos informativos oficiales** con las reglas de cashrut por rubro.
- **Foto de datos:** Snapshot del **18/08/2026**.

---

## 📱 ¿Cómo se usa en el teléfono?

Todo se maneja fácilmente con las teclas de dirección (flechas) y la tecla central:

1. **Buscar por nombre (ideal para el supermercado):**
   - Portada &gt; *"Buscar un producto por nombre"* &gt; Elegir la primera letra del producto &gt; Navegar la lista alfabética con detalles de marca, certificación y categoría.
2. **Por categoría:**
   - Portada &gt; Barra de letras (A, B, C...) para saltar a la letra deseada &gt; Elegir la categoría.
   - En las categorías que poseen reglas especiales, aparece el enlace *"Información de esta categoría"*.

---

## ⚡ Características técnicas
- **0% JavaScript**
- **0% CSS externo** (estilos inline mínimos y compatibles)
- **0% Imágenes o recursos remotos**
- **Navegación 100% mediante enlaces `<a>`**
- **Peso promedio por página:** ~5,5 KB (máxima ~14,9 KB)
- **Paginación inteligente:** Categorías divididas en 50 productos por página; índice alfabético en 60 por página.

---

## 🚀 Cómo publicarlo y usarlo en el Nokia

### 1. Activar GitHub Pages
1. En este repositorio en GitHub, ve a **Settings** &gt; **Pages**.
2. En **Build and deployment** &gt; **Source**, selecciona `Deploy from a branch`.
3. Elige la rama `main` y carpeta `/ (root)`, luego pulsa **Save**.
4. En unos minutos, obtendrás la URL pública: `https://chki541.github.io/Ajdut-Kosher-Nokia/`

### 2. Configurar en el teléfono Nokia (Cloud Phone)
1. **Modo desarrollador:** En el teléfono, ve a `Menú` &gt; `Opciones / About` &gt; presiona varias veces la tecla derecha hasta activar el modo desarrollador.
2. **Registrar equipo:** Entra en [cloudfone.com/my](https://www.cloudfone.com/my) y vincula tu teléfono usando el/los número(s) de IMEI.
3. **Crear Widget / App:**
   - Haz clic en `+` junto a *Widget list*.
   - Nombre: `Lista Kosher`
   - Ícono: Una imagen PNG de 80x80 px (hasta 1 MB).
   - URL: La URL pública de GitHub Pages (ej. `https://chki541.github.io/Ajdut-Kosher-Nokia/index.html`).
4. Abre la sección de apps en tu Nokia: aparecerá la aplicación lista para usar sin consumir datos pesados.

---

## 🛠️ Actualización de datos
El script `build.py` permite reconstruir todo el catálogo estático a partir de los datos oficiales de la API de `kosher.org.ar`.
