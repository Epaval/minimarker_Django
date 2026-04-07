"""
Django settings for minimarket project.
"""

from pathlib import Path
from decouple import config, Csv
from datetime import timedelta

# Build paths inside the project like this: BASE_DIR / 'subdir'.
BASE_DIR = Path(__file__).resolve().parent.parent

# =============================================================================
# 🔐 SECURITY & CORE SETTINGS
# =============================================================================

SECRET_KEY = config('SECRET_KEY')

DEBUG = config('DEBUG', default=False, cast=bool)

# Hosts permitidos (usa Csv para leer múltiples dominios desde .env)
ALLOWED_HOSTS = config('ALLOWED_HOSTS', default='localhost,127.0.0.1', cast=Csv())

# =============================================================================
# 📦 APPLICATION DEFINITION
# =============================================================================

INSTALLED_APPS = [
    # Django Core
    'django.contrib.admin',
    'django.contrib.auth',
    'django.contrib.contenttypes',
    'django.contrib.sessions',
    'django.contrib.messages',
    'django.contrib.staticfiles',

    # Terceros (opcional pero recomendado)
    # 'rest_framework',           # Si usas Django REST Framework
    # 'corsheaders',              # Si tu frontend está en otro dominio
    
    # Apps Locales del Proyecto (ordenadas por dependencia)
    'usuarios.apps.UsuariosConfig',      # Custom User Model (primero por dependencia)
    'inventario.apps.InventarioConfig',  # Productos y stock
    'ventas.apps.VentasConfig',          # Facturación y cajas
    'auditoria.apps.AuditoriaConfig',    # Logs y trazabilidad
]

# =============================================================================
# 👤 CUSTOM USER MODEL (CRÍTICO)
# =============================================================================
# Debe definirse ANTES de hacer la primera migración
AUTH_USER_MODEL = 'usuarios.Empleado'

 
AUTHENTICATION_BACKENDS = [
    'usuarios.backends.FichaAuthBackend',  # ✅ Nuestro backend personalizado
    'django.contrib.auth.backends.ModelBackend',  # Fallback por defecto
]


# =============================================================================
# 🛡️ MIDDLEWARE
# =============================================================================

MIDDLEWARE = [
    'django.middleware.security.SecurityMiddleware',
    'django.contrib.sessions.middleware.SessionMiddleware',
    'django.middleware.common.CommonMiddleware',
    'django.middleware.csrf.CsrfViewMiddleware',
    'django.contrib.auth.middleware.AuthenticationMiddleware',
    'django.contrib.messages.middleware.MessageMiddleware',
    'django.middleware.clickjacking.XFrameOptionsMiddleware',
    # 'corsheaders.middleware.CorsMiddleware',  # Si usas CORS
]

ROOT_URLCONF = 'minimarket.urls'

# =============================================================================
# 🎨 TEMPLATES
# =============================================================================

TEMPLATES = [
    {
        'BACKEND': 'django.template.backends.django.DjangoTemplates',
        'DIRS': [BASE_DIR / 'templates'],  # Carpeta global de templates
        'APP_DIRS': True,
        'OPTIONS': {
            'context_processors': [
                'django.template.context_processors.debug',
                'django.template.context_processors.request',
                'django.contrib.auth.context_processors.auth',
                'django.contrib.messages.context_processors.messages',                 
                'ventas.context_processors.datos_caja',
            ],
        },
    },
]

WSGI_APPLICATION = 'minimarket.wsgi.application'

# =============================================================================
# 🗄️ DATABASE (MySQL)
# =============================================================================

DATABASES = {
    'default': {
        'ENGINE': 'django.db.backends.mysql',
        'NAME': config('DB_NAME'),
        'USER': config('DB_USER'),
        'PASSWORD': config('DB_PASS'),
        'HOST': config('DB_HOST', default='localhost'),
        'PORT': config('DB_PORT', default='3306'),
        'OPTIONS': {
            'init_command': "SET sql_mode='STRICT_TRANS_TABLES'",
            'charset': 'utf8mb4',  # Soporte completo de Unicode (emojis, ñ, etc.)
        },
        'CONN_MAX_AGE': 600,  # Conexiones persistentes por 10 min (mejora rendimiento)
    }
}

# =============================================================================
# 🔐 PASSWORD VALIDATION
# =============================================================================

AUTH_PASSWORD_VALIDATORS = [
    {
        'NAME': 'django.contrib.auth.password_validation.UserAttributeSimilarityValidator',
    },
    {
        'NAME': 'django.contrib.auth.password_validation.MinimumLengthValidator',
        'OPTIONS': {'min_length': 8}
    },
    {
        'NAME': 'django.contrib.auth.password_validation.CommonPasswordValidator',
    },
    {
        'NAME': 'django.contrib.auth.password_validation.NumericPasswordValidator',
    },
]

# =============================================================================
# 🌍 INTERNATIONALIZATION (Venezuela)
# =============================================================================

LANGUAGE_CODE = 'es-ve'  # Español Venezuela

TIME_ZONE = 'America/Caracas'  # ⚠️ Crítico para facturación y logs horarios

USE_I18N = True
USE_TZ = True  # Usa timezone-aware datetimes (evita errores de zona horaria)

# =============================================================================
# 📁 STATIC & MEDIA FILES
# =============================================================================

STATIC_URL = '/static/'
STATIC_ROOT = BASE_DIR / 'staticfiles'  # Para collectstatic en producción
STATICFILES_DIRS = [
    BASE_DIR / 'static',  # Archivos estáticos durante desarrollo
]

MEDIA_URL = '/media/'
STATIC_ROOT = BASE_DIR / 'staticfiles'

# =============================================================================
# 🚀 PRODUCTION SECURITY SETTINGS (Descomentar en producción)
# =============================================================================

if not DEBUG:
    # Forzar HTTPS
    SECURE_SSL_REDIRECT = True
    SECURE_PROXY_SSL_HEADER = ('HTTP_X_FORWARDED_PROTO', 'https')
    
    # Cookies seguras
    SESSION_COOKIE_SECURE = True
    CSRF_COOKIE_SECURE = True
    SESSION_COOKIE_HTTPONLY = True
    CSRF_COOKIE_HTTPONLY = True
    
    # Protección contra ataques
    SECURE_BROWSER_XSS_FILTER = True
    SECURE_CONTENT_TYPE_NOSNIFF = True
    X_FRAME_OPTIONS = 'DENY'
    
    # HSTS (HTTP Strict Transport Security)
    SECURE_HSTS_SECONDS = 3600
    SECURE_HSTS_INCLUDE_SUBDOMAINS = True
    SECURE_HSTS_PRELOAD = True

# =============================================================================
# 📝 LOGGING CONFIGURATION (Auditoría)
# =============================================================================

LOGGING = {
    'version': 1,
    'disable_existing_loggers': False,
    'formatters': {
        'verbose': {
            'format': '{levelname} {asctime} {module} {message}',
            'style': '{',
        },
    },
    'handlers': {
        'file': {
            'level': 'INFO',
            'class': 'logging.FileHandler',
            'filename': BASE_DIR / 'logs' / 'minimarket.log',
            'formatter': 'verbose',
        },
        'console': {
            'class': 'logging.StreamHandler',
            'formatter': 'verbose',
        },
    },
    'root': {
        'handlers': ['file', 'console'],
        'level': 'INFO',
    },
    'loggers': {
        'usuarios.auth': {  
        'handlers': ['file', 'console'],
        'level': 'INFO',
        'propagate': False,
    },
        'django': {
            'handlers': ['file'],
            'level': 'INFO',
            'propagate': False,
        },
        'ventas': {  # Logger específico para la app de ventas
            'handlers': ['file'],
            'level': 'DEBUG',
            'propagate': False,
        },
    },
}

# Crear carpeta de logs si no existe
import os
os.makedirs(BASE_DIR / 'logs', exist_ok=True)

# =============================================================================
# ⚙️ DJANGO REST FRAMEWORK (Opcional)
# =============================================================================

# REST_FRAMEWORK = {
#     'DEFAULT_AUTHENTICATION_CLASSES': [
#         'rest_framework_simplejwt.authentication.JWTAuthentication',
#     ],
#     'DEFAULT_PERMISSION_CLASSES': [
#         'rest_framework.permissions.IsAuthenticated',
#     ],
#     'DEFAULT_THROTTLE_CLASSES': [
#         'rest_framework.throttling.AnonRateThrottle',
#         'rest_framework.throttling.UserRateThrottle'
#     ],
#     'DEFAULT_THROTTLE_RATES': {
#         'anon': '100/hour',
#         'user': '1000/hour'
#     }
# }

# SIMPLE_JWT = {
#     'ACCESS_TOKEN_LIFETIME': timedelta(minutes=60),
#     'REFRESH_TOKEN_LIFETIME': timedelta(days=1),
# }

# =============================================================================
# 🛒 CONFIGURACIÓN ESPECÍFICA DEL PROYECTO
# =============================================================================

# Impuestos por defecto
IMPUESTO_POR_DEFECTO = 16.00  # 16% IVA Venezuela

# Configuración de facturación
NUMERO_FACTURA_INICIAL = 1
LONGITUD_NUMERO_FACTURA = 8  # Ej: 00000001

# Configuración de sesión de cajero
SESSION_COOKIE_AGE = 28800  # 8 horas en segundos (turno típico de cajero)
SESSION_SAVE_EVERY_REQUEST = True  # Renovar sesión con actividad

# Límites de operación
MAX_CANTIDAD_PRODUCTO_POR_FACTURA = 999
TIEMPO_ESPERA_IMPRESORA_FISCAL = 30  # segundos

# =============================================================================
# 📧 EMAIL CONFIGURATION (Para recuperación de contraseña, notificaciones)
# =============================================================================

EMAIL_BACKEND = config('EMAIL_BACKEND', default='django.core.mail.backends.console.EmailBackend')
EMAIL_HOST = config('EMAIL_HOST', default='smtp.gmail.com')
EMAIL_PORT = config('EMAIL_PORT', default=587, cast=int)
EMAIL_USE_TLS = True
EMAIL_HOST_USER = config('EMAIL_HOST_USER', default='')
EMAIL_HOST_PASSWORD = config('EMAIL_HOST_PASSWORD', default='')
DEFAULT_FROM_EMAIL = config('DEFAULT_FROM_EMAIL', default='noreply@minimarket.com')



# =============================================================================
# 🕐 SESSION CONFIGURATION
# =============================================================================

# Duración de sesión: 8 horas (28800 segundos) - turno típico de cajero
SESSION_COOKIE_AGE = 28800  # 8 horas

# Renovar sesión con cada request (mejora seguridad)
SESSION_SAVE_EVERY_REQUEST = True

# Cookies seguras (activar en producción con HTTPS)
SESSION_COOKIE_HTTPONLY = True
SESSION_COOKIE_SECURE = config('SESSION_COOKIE_SECURE', default=not DEBUG, cast=bool)
SESSION_COOKIE_SAMESITE = 'Lax'

# =============================================================================
# 🛡️ SECURITY SETTINGS
# =============================================================================

# Rate limiting básico para login (se puede expandir con django-ratelimit)
LOGIN_RATE_LIMIT = '5/h'  # Máximo 5 intentos por hora por IP

# Redirecciones de auth
LOGIN_URL = 'usuarios:login'
LOGIN_REDIRECT_URL = 'usuarios:dashboard'
LOGOUT_REDIRECT_URL = 'usuarios:login'

 