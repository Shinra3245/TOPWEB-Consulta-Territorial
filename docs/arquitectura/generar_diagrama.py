"""Genera el PNG de arquitectura sin datos privados. Requiere Pillow."""
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont
import math

OUT = Path(__file__).parent
W, H = 3600, 3500
im = Image.new('RGB', (W, H), '#f0f5fa')
d = ImageDraw.Draw(im)
FONT = '/usr/share/fonts/dejavu-sans-fonts/'
def font(n, bold=False):
    name = 'DejaVuSans-Bold.ttf' if bold else 'DejaVuSans.ttf'
    return ImageFont.truetype(name, n)
def txt(x,y,s,size=28,color='#19334c',bold=False):
    d.text((x,y),s,font=font(size,bold),fill=color)
def box(x,y,w,h,title,lines,accent='#087e9b',fill='white',size=27):
    d.rounded_rectangle((x,y,x+w,y+h),radius=22,fill=fill,outline='#c4d4e2',width=3)
    d.rounded_rectangle((x,y,x+w,y+68),radius=22,fill=accent)
    d.rectangle((x,y+34,x+w,y+68),fill=accent)
    txt(x+22,y+16,title,29,'white',True)
    yy=y+92
    for line in lines:
        txt(x+24,yy,line,size)
        yy+=42
def arrow(points,label='',color='#087e9b',labelat=None):
    d.line(points,fill=color,width=7,joint='curve')
    a,b=points[-2:]; ang=math.atan2(b[1]-a[1],b[0]-a[0]); r=23
    d.polygon([b,(b[0]-r*math.cos(ang-.45),b[1]-r*math.sin(ang-.45)),(b[0]-r*math.cos(ang+.45),b[1]-r*math.sin(ang+.45))],fill=color)
    if label:
        x,y=labelat or points[0]
        bb=d.textbbox((x,y),label,font=font(25,True))
        d.rounded_rectangle((bb[0]-10,bb[1]-7,bb[2]+10,bb[3]+8),radius=8,fill='#f0f5fa')
        txt(x,y,label,25,color,True)

txt(90,55,'CONSULTA TERRITORIAL',66,bold=True)
txt(90,140,'Arquitectura del producto académico · Laravel / Blade · 4 diciembre 2026',32)
txt(90,195,'20 localidades de Celaya · ITER 2020 · POBTOT / VIVPAR_HAB / VPH_C_ELEC',29)
box(90,290,1050,480,'1  NAVEGADOR · CONSULTA / ADMINISTRADOR',[
    'HTML Blade + CSS + JavaScript modular',
    'Inicio / acceso / consulta / administración',
    'Leaflet: mapa y selección de localidades',
    'Detalle, comparación A/B y descarga PDF',
    'Firebase SDK: registro, login y logout',
    'Token en sesión de pestaña o memoria',
    'Bearer explícito; API sin cookies de identidad',
    'El navegador nunca decide el rol',
])
box(1350,290,1050,480,'2  FIREBASE AUTHENTICATION',[
    'Proyecto independiente del sistema ATLAS',
    'Identidad por UID; correo y contraseña',
    'Alta pública + email de verificación',
    'Inicio de sesión y recuperación de contraseña',
    'Emite ID token firmado RS256',
    'Laravel exige email_verified === true',
    'No almacena datos territoriales ni roles SQL',
    'El correo real requiere validación humana',
],accent='#b27512',fill='#fffdf7')
box(2610,290,900,480,'3  SERVICIOS VISUALES EXTERNOS',[
    'SDK web: www.gstatic.com',
    'Firebase Auth: APIs de Google',
    'Mapa base: tile.openstreetmap.org',
    'Leaflet alojado en el propio producto',
    'CSP limita orígenes permitidos',
    'Teselas: apoyo visual, no dictamen',
    'Coordenadas proceden del dataset',
],accent='#526d86',size=26)
arrow([(1140,400),(1350,400)],'A · identidad',labelat=(1160,350),color='#b27512')
arrow([(1350,650),(1140,650)],'ID token',labelat=(1175,670),color='#b27512')
box(90,940,1050,420,'4  CLOUDFLARE WORKER · ENTRADA HTTPS',[
    'Alias corto → redirección al origen canónico',
    'Worker canónico → proxy al Render aislado',
    'HSTS y origen HTTPS fijo',
    'Rechaza redirecciones del servidor origen',
    'Sustituye X-CT-Origin-Key por secreto privado',
    'Retira cabeceras Forwarded del cliente',
    'No ejecuta PHP ni almacena PostgreSQL',
])
arrow([(615,770),(615,940)],'B · HTML / API / PDF · HTTPS',labelat=(145,830))
box(1350,940,1050,420,'5  RENDER · EJECUCIÓN DE LA APLICACIÓN',[
    'Servicio Laravel aislado · despliegue de GitHub',
    'Docker: PHP + Apache + pdo_pgsql',
    'Sirve Blade, recursos públicos y API JSON',
    'Variables privadas y CA como Secret File',
    'APP_URL apunta al Worker canónico HTTPS',
    'Origen directo bloqueado salvo /salud',
    'Sesiones/caché de archivos: entorno de prueba',
])
arrow([(1140,1110),(1350,1110)],'C · proxy',labelat=(1165,1065))
box(2610,940,900,420,'6  SUPABASE · POSTGRESQL',[
    'Base persistente del producto',
    'Cliente → pooler: verify-full + CA',
    'Pooler → PostgreSQL: TLS comprobado',
    'SSL enforcement habilitado',
    'Data API desactivada; acceso por Laravel',
    'Auth de Supabase no usado para identidad',
    'Credenciales solo en servidor autorizado',
],accent='#277e60',size=26)
arrow([(2400,1110),(2610,1110)],'D · SQL/TLS',labelat=(2415,1065),color='#277e60')

box(90,1510,2310,650,'7  INTERIOR DE LARAVEL · RUTAS, VALIDACIÓN Y DOMINIO',[
    'Rutas web → controladores de vistas → plantillas Blade / assets',
    'Rutas /api/v1 → token Firebase → correo verificado → usuario SQL → rol permitido',
    'Token: firma RS256, kid/certificado público, aud, iss, exp, iat, auth_time y sub',
    'Certificados públicos Google con caché; sin claves privadas Firebase en el producto',
    'Lectura: localidades, detalle, indicadores, fuentes y comparación',
    'Administración: CRUD de catálogos y observaciones; solo administrador',
    'Registro: identidad verificada → alta SQL idempotente con rol fijo consulta',
    'CSV: validar lote completo → transacción → guardar o rechazar sin publicación parcial',
    'PDF: Dompdf → ficha individual / comparativa → respuesta al navegador',
    'Eloquent / consultas SQL → modelos y restricciones de PostgreSQL',
    'CSP, límite de cuerpos, errores JSON, no-store y logs sanitizados identificados',
    '/salud: proceso · /salud/bd: SELECT 1 (no acredita por sí solo el recorrido completo)',
],size=28)
arrow([(1875,1360),(1875,1510)],'E · ejecución',labelat=(1900,1410))
box(2610,1510,900,650,'8  MODELO RELACIONAL',[
    'usuarios: UID, nombre, correo, rol',
    'localidades: CVEGEO, municipio, coordenadas',
    'indicadores: clave, unidad, universo',
    'fuentes: institución, título, fecha, enlace',
    'observaciones: localidad + indicador',
    '+ periodo + valor/estado + fuente + nota',
    'UNIQUE: localidad / indicador / periodo',
    'FK y CHECK: integridad en la base',
    'Cero válido; faltante = NULL + estado/nota',
    'CVEGEO de nueve dígitos como texto',
    'Sin contraseñas propias en usuarios',
    'Rol administrador solo desde servidor',
],accent='#277e60',size=26)
arrow([(3060,1360),(3060,1510)],'tablas',labelat=(3110,1410),color='#277e60')

box(90,2310,1050,490,'9  FUENTES Y PREPARACIÓN DE DATOS',[
    'INEGI ITER 2020 Guanajuato: datos oficiales',
    'Python: descarga fija, límites ZIP y SHA-256',
    'Lote local: manifiesto + observaciones',
    '+ coordenadas en archivo separado',
    'Revisión humana antes de publicar',
    'Artisan datos:cargar-t02: carga idempotente',
    'API CSV: observaciones nuevas validadas',
    'Descargador sin escritura automática en nube',
    'Mantener fuente, periodo y transformación',
],accent='#526d86',size=27)
box(1350,2310,1050,490,'10  DESARROLLO, DESPLIEGUE Y PRUEBAS',[
    'Git / GitHub: ramas → revisión PR → main',
    'Render construye y despliega la revisión',
    'Composer: dependencias PHP · Pint: formato',
    'PHPUnit: unidad, integración y PostgreSQL',
    'Postman / Newman: API HTTP Laravel',
    'Docker: entornos y bases desechables',
    'Navegador: recorridos y revisión visual',
    'Mocks separados de Firebase / cuentas reales',
    'No guardar secretos en Git ni evidencia',
],accent='#526d86',size=27)
box(2610,2310,900,490,'11  OPERACIÓN Y LÍMITES',[
    'Salud, registros y revisión manual',
    'Respaldo privado de esquema public',
    'Restore probado solo en BD desechable',
    'Persistencia tras reinicio de aplicación',
    'No es respaldo integral de Supabase',
    'Monitoreo periódico no automatizado',
    'Rendimiento final no acreditado',
    'Dos usuarios: aceptación pendiente',
    'Ajustes visuales: PR en revisión',
],accent='#9a6530',fill='#fffaf3',size=26)
arrow([(610,2310),(610,2160)],'F · lote revisado',labelat=(660,2210),color='#526d86')
arrow([(1880,2310),(1880,2160)],'G · versión / pruebas',labelat=(1900,2210),color='#526d86')
box(90,2920,3420,230,'FUERA DEL PRODUCTO ACADÉMICO ACTUAL',[
    'frontend/ React + backend/ FastAPI: implementación anterior conservada como referencia.',
    'ATLAS: origen visual y funcional; sin usar sus cuentas o servicios. ML: experimento aislado,',
    'experimental_no_apto_para_decisiones. No hay predicción pública, dictamen ni localidad ganadora.',
],accent='#687786',fill='#f7f9fb',size=28)
txt(90,3200,'LECTURA DEL FLUJO',33,bold=True)
txt(90,3260,'A  Identidad Firebase    B–C  Petición HTTPS y proxy    D  Datos PostgreSQL    E  Lógica Laravel',28)
txt(90,3310,'F  Ingesta revisada        G  Desarrollo / validación        Respuestas: JSON, HTML o PDF por el mismo trayecto.',28)
txt(90,3390,'Diagrama del estado actual; pruebas futuras y correcciones pendientes no se presentan como capacidades validadas.',25,color='#526d86')
OUT.mkdir(parents=True,exist_ok=True)
im.save(OUT/'ARQUITECTURA-CONSULTA-TERRITORIAL.png',dpi=(180,180))
print(OUT/'ARQUITECTURA-CONSULTA-TERRITORIAL.png')
