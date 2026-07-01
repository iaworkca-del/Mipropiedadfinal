import uuid
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont, ImageFilter
from branding import get_branding, hex_to_rgb

BASE_DIR = Path(__file__).parent
UPLOAD_DIR = BASE_DIR / "static" / "uploads"
LOGO_PATH = BASE_DIR / "static" / "logo.png"


def _cargar_fuente(tamaño: int, bold: bool = False) -> ImageFont.FreeTypeFont:
    """Intenta cargar una fuente del sistema, fallback a default."""
    try:
        # En Linux/Mac: /usr/share/fonts
        # En Windows: C:/Windows/Fonts
        fuentes = [
            "/usr/share/fonts/truetype/liberation/LiberationSans-Bold.ttf" if bold else 
            "/usr/share/fonts/truetype/liberation/LiberationSans-Regular.ttf",
            "/System/Library/Fonts/Helvetica.ttc",
            "C:\\Windows\\Fonts\\arial.ttf",
        ]
        for fuente in fuentes:
            if Path(fuente).exists():
                return ImageFont.truetype(fuente, tamaño)
    except Exception:
        pass
    return ImageFont.load_default()


def _aplicar_gradiente_oscuro(img: Image.Image, opacidad: float = 0.4) -> Image.Image:
    """Aplica un gradiente negro semi-transparente de arriba a abajo."""
    ancho, alto = img.size
    gradiente = Image.new("RGBA", (ancho, alto), (0, 0, 0, 0))
    draw = ImageDraw.Draw(gradiente)
    
    # Gradiente: negro opaco abajo, transparente arriba
    for y in range(alto):
        alfa = int(255 * opacidad * (y / alto))
        draw.rectangle([(0, y), (ancho, y + 1)], fill=(0, 0, 0, alfa))
    
    img_rgba = img.convert("RGBA")
    return Image.alpha_composite(img_rgba, gradiente).convert("RGB")


def _redimensionar_proporcional(img: Image.Image, ancho_max: int, alto_max: int) -> Image.Image:
    """Redimensiona una imagen manteniendo aspecto, centro cropped si es necesario."""
    img_w, img_h = img.size
    ratio_img = img_w / img_h
    ratio_target = ancho_max / alto_max
    
    if ratio_img > ratio_target:
        # Más ancha: crop horizontal
        nueva_w = int(img_h * ratio_target)
        izq = (img_w - nueva_w) // 2
        img = img.crop((izq, 0, izq + nueva_w, img_h))
    else:
        # Más alta: crop vertical
        nueva_h = int(img_w / ratio_target)
        arriba = (img_h - nueva_h) // 2
        img = img.crop((0, arriba, img_w, arriba + nueva_h))
    
    return img.resize((ancho_max, alto_max), Image.Resampling.LANCZOS)


def _agregar_watermark(img: Image.Image, texto: str = "Mi Propiedad", posicion: str = "abajo") -> Image.Image:
    """Agrega un pequeño watermark de texto en la esquina."""
    draw = ImageDraw.Draw(img)
    fuente = _cargar_fuente(14, bold=True)
    
    bbox = draw.textbbox((0, 0), texto, font=fuente)
    ancho_texto = bbox[2] - bbox[0]
    alto_texto = bbox[3] - bbox[1]
    
    margen = 10
    if posicion == "abajo":
        x = img.width - ancho_texto - margen
        y = img.height - alto_texto - margen
    else:  # arriba
        x = margen
        y = margen
    
    # Sombra
    draw.text((x + 1, y + 1), texto, fill=(0, 0, 0, 100), font=fuente)
    draw.text((x, y), texto, fill=(255, 255, 255, 200), font=fuente)
    return img


def _crear_badge(operacion: str, tamaño: int = 120) -> Image.Image:
    """Crea un badge circular con la operación (Venta/Renta)."""
    # Fondo rojo para venta, verde para renta
    color = (220, 53, 69) if "venta" in operacion.lower() else (40, 167, 69)
    
    badge = Image.new("RGB", (tamaño, tamaño), color)
    draw = ImageDraw.Draw(badge)
    
    fuente = _cargar_fuente(24, bold=True)
    texto = "EN VENTA" if "venta" in operacion.lower() else "EN RENTA"
    
    bbox = draw.textbbox((0, 0), texto, font=fuente)
    ancho_t = bbox[2] - bbox[0]
    alto_t = bbox[3] - bbox[1]
    
    x = (tamaño - ancho_t) // 2
    y = (tamaño - alto_t) // 2
    
    draw.text((x, y), texto, fill=(255, 255, 255), font=fuente)
    return badge


def componer_portada(portada_path: str, datos: dict) -> str:
    """
    Crea una imagen 1080x1080 para Instagram con datos de la propiedad.
    Retorna la ruta relativa a /static/uploads/
    """
    try:
        img = Image.open(portada_path)
    except Exception:
        return None
    
    # Redimensionar y crop al cuadrado
    img = _redimensionar_proporcional(img, 1080, 1080)
    
    # Aplicar gradiente oscuro para texto
    img = _aplicar_gradiente_oscuro(img, opacidad=0.5)
    
    draw = ImageDraw.Draw(img)
    branding = get_branding()
    color_primario = branding.get("color_primario", "#1a3a5c")
    rgb = hex_to_rgb(color_primario)
    
    # Badge de operación (arriba derecha)
    operacion = datos.get("operacion", "Venta")
    badge = _crear_badge(operacion, tamaño=100)
    img.paste(badge, (1080 - 120, 30), badge if badge.mode == "RGBA" else None)
    
    # Precio (grande, abajo)
    precio = datos.get("precio", 0)
    try:
        precio_fmt = f"${float(precio):,.0f}"
    except (TypeError, ValueError):
        precio_fmt = f"${precio}"
    
    fuente_precio = _cargar_fuente(72, bold=True)
    bbox = draw.textbbox((0, 0), precio_fmt, font=fuente_precio)
    ancho_p = bbox[2] - bbox[0]
    x_precio = (1080 - ancho_p) // 2
    y_precio = 1080 - 180
    
    draw.text((x_precio + 2, y_precio + 2), precio_fmt, fill=(0, 0, 0, 150), font=fuente_precio)
    draw.text((x_precio, y_precio), precio_fmt, fill=(255, 255, 255), font=fuente_precio)
    
    # Ubicación (mediano)
    ubicacion = f"{datos.get('municipio', '')} / {datos.get('estado', '')}"
    if not datos.get('municipio') and not datos.get('estado'):
        ubicacion = datos.get('ciudad_estado', 'Venezuela')
    
    fuente_ubicacion = _cargar_fuente(28, bold=True)
    bbox = draw.textbbox((0, 0), ubicacion, font=fuente_ubicacion)
    ancho_u = bbox[2] - bbox[0]
    x_ubicacion = (1080 - ancho_u) // 2
    y_ubicacion = y_precio - 80
    
    draw.text((x_ubicacion + 1, y_ubicacion + 1), ubicacion, fill=(0, 0, 0, 100), font=fuente_ubicacion)
    draw.text((x_ubicacion, y_ubicacion), ubicacion, fill=(255, 255, 255), font=fuente_ubicacion)
    
    # Datos clave (recámaras, baños, m²) - pequeños, arriba
    fuente_datos = _cargar_fuente(18, bold=True)
    fuente_label = _cargar_fuente(12)
    
    datos_clave = []
    if datos.get("habitaciones"):
        datos_clave.append(f"🛏️ {datos['habitaciones']}")
    if datos.get("banos"):
        datos_clave.append(f"🚿 {datos['banos']}")
    if datos.get("metros_construidos"):
        datos_clave.append(f"📐 {int(float(datos['metros_construidos']))}m²")
    
    info_texto = "  |  ".join(datos_clave)
    bbox = draw.textbbox((0, 0), info_texto, font=fuente_datos)
    ancho_i = bbox[2] - bbox[0]
    x_info = (1080 - ancho_i) // 2
    y_info = 80
    
    draw.text((x_info + 1, y_info + 1), info_texto, fill=(0, 0, 0, 100), font=fuente_datos)
    draw.text((x_info, y_info), info_texto, fill=(255, 255, 255), font=fuente_datos)
    
    # Watermark
    img = _agregar_watermark(img, branding.get("nombre_agencia", "Mi Propiedad"), posicion="abajo")
    
    # Guardar
    nombre = f"portada_{uuid.uuid4().hex}.jpg"
    ruta_salida = UPLOAD_DIR / nombre
    img.save(str(ruta_salida), "JPEG", quality=90)
    
    return f"/static/uploads/{nombre}"


def componer_stories(portada_path: str, datos: dict) -> str:
    """
    Crea una imagen 1080x1920 vertical para Instagram Stories.
    """
    try:
        img = Image.open(portada_path)
    except Exception:
        return None
    
    # Redimensionar a stories
    img = _redimensionar_proporcional(img, 1080, 1920)
    
    # Gradiente más oscuro para stories
    img = _aplicar_gradiente_oscuro(img, opacidad=0.6)
    
    draw = ImageDraw.Draw(img)
    branding = get_branding()
    
    # Badge arriba
    operacion = datos.get("operacion", "Venta")
    badge = _crear_badge(operacion, tamaño=110)
    img.paste(badge, (1080 - 130, 40), badge if badge.mode == "RGBA" else None)
    
    # Precio grande (centro)
    precio = datos.get("precio", 0)
    try:
        precio_fmt = f"${float(precio):,.0f}"
    except (TypeError, ValueError):
        precio_fmt = f"${precio}"
    
    fuente_precio = _cargar_fuente(80, bold=True)
    bbox = draw.textbbox((0, 0), precio_fmt, font=fuente_precio)
    ancho_p = bbox[2] - bbox[0]
    x_precio = (1080 - ancho_p) // 2
    y_precio = 900
    
    draw.text((x_precio + 2, y_precio + 2), precio_fmt, fill=(0, 0, 0, 150), font=fuente_precio)
    draw.text((x_precio, y_precio), precio_fmt, fill=(255, 255, 255), font=fuente_precio)
    
    # Ubicación (abajo)
    ubicacion = f"{datos.get('municipio', '')} / {datos.get('estado', '')}"
    if not datos.get('municipio') and not datos.get('estado'):
        ubicacion = datos.get('ciudad_estado', 'Venezuela')
    
    fuente_ubicacion = _cargar_fuente(32, bold=True)
    bbox = draw.textbbox((0, 0), ubicacion, font=fuente_ubicacion)
    ancho_u = bbox[2] - bbox[0]
    x_ubicacion = (1080 - ancho_u) // 2
    y_ubicacion = 1750
    
    draw.text((x_ubicacion + 1, y_ubicacion + 1), ubicacion, fill=(0, 0, 0, 100), font=fuente_ubicacion)
    draw.text((x_ubicacion, y_ubicacion), ubicacion, fill=(255, 255, 255), font=fuente_ubicacion)
    
    # Datos clave (mitad)
    fuente_datos = _cargar_fuente(20, bold=True)
    datos_clave = []
    if datos.get("habitaciones"):
        datos_clave.append(f"🛏️ {datos['habitaciones']} hab.")
    if datos.get("banos"):
        datos_clave.append(f"🚿 {datos['banos']} baños")
    if datos.get("metros_construidos"):
        datos_clave.append(f"📐 {int(float(datos['metros_construidos']))}m²")
    
    for i, info in enumerate(datos_clave):
        y = 1300 + i * 80
        bbox = draw.textbbox((0, 0), info, font=fuente_datos)
        ancho_i = bbox[2] - bbox[0]
        x = (1080 - ancho_i) // 2
        draw.text((x + 1, y + 1), info, fill=(0, 0, 0, 100), font=fuente_datos)
        draw.text((x, y), info, fill=(255, 255, 255), font=fuente_datos)
    
    # Guardar
    nombre = f"stories_{uuid.uuid4().hex}.jpg"
    ruta_salida = UPLOAD_DIR / nombre
    img.save(str(ruta_salida), "JPEG", quality=90)
    
    return f"/static/uploads/{nombre}"


def componer_overlay_extras(extras_paths: list, datos: dict) -> list:
    """
    Aplica un overlay (gradiente + datos) a cada foto extra.
    Retorna lista de rutas relativas.
    """
    if not extras_paths:
        return []
    
    urls = []
    branding = get_branding()
    
    for ruta in extras_paths:
        try:
            img = Image.open(ruta)
        except Exception:
            continue
        
        # Redimensionar a cuadrado
        img = _redimensionar_proporcional(img, 1080, 1080)
        
        # Aplicar gradiente
        img = _aplicar_gradiente_oscuro(img, opacidad=0.3)
        
        # Pequeño badge en esquina
        draw = ImageDraw.Draw(img)
        fuente = _cargar_fuente(14, bold=True)
        draw.text((20, 20), "🏘️", font=_cargar_fuente(20))
        
        # Tipo de propiedad
        tipo = datos.get("tipo_propiedad", "Propiedad")
        bbox = draw.textbbox((50, 20), tipo, font=fuente)
        draw.text((50, 20), tipo, fill=(255, 255, 255), font=fuente)
        
        # Guardar
        nombre = f"extra_{uuid.uuid4().hex}.jpg"
        ruta_salida = UPLOAD_DIR / nombre
        img.save(str(ruta_salida), "JPEG", quality=90)
        urls.append(f"/static/uploads/{nombre}")
    
    return urls


def componer_collage(portada_path: str, extras_paths: list, datos: dict) -> str:
    """
    Crea un collage con la portada grande y extras pequeñas alrededor.
    Usa la portada 50% del ancho, extras en grid de 2x2 al lado.
    """
    try:
        portada = Image.open(portada_path)
    except Exception:
        return None
    
    # Redimensionar portada
    portada = _redimensionar_proporcional(portada, 600, 600)
    
    # Canvas total: 1200x600 (portada + 2 cols de extras)
    canvas = Image.new("RGB", (1200, 600), (245, 245, 245))
    
    # Pegar portada a la izquierda
    canvas.paste(portada, (0, 0))
    
    # Extras en grid 2x2 a la derecha (tamaño 300x300 cada una)
    extras_validas = []
    for ruta in (extras_paths or []):
        try:
            img = Image.open(ruta)
            img = _redimensionar_proporcional(img, 300, 300)
            extras_validas.append(img)
        except Exception:
            continue
    
    # Rellenar hasta 4 extras (2x2)
    while len(extras_validas) < 4:
        extras_validas.append(Image.new("RGB", (300, 300), (200, 200, 200)))
    
    posiciones = [(600, 0), (900, 0), (600, 300), (900, 300)]
    for i, (x, y) in enumerate(posiciones[:len(extras_validas)]):
        canvas.paste(extras_validas[i], (x, y))
    
    # Guardar
    nombre = f"collage_{uuid.uuid4().hex}.jpg"
    ruta_salida = UPLOAD_DIR / nombre
    canvas.save(str(ruta_salida), "JPEG", quality=85)
    
    return f"/static/uploads/{nombre}"
