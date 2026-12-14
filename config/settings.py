"""
Django settings for MedFlow (clinicaProjeto).
On-premise clinical, operational and financial management system.
"""

import os
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent.parent


def _load_dotenv(env_path: Path):
    """Carrega variáveis de um arquivo .env local sem sobrescrever variáveis já definidas."""
    if not env_path.is_file():
        return
    for raw_line in env_path.read_text(encoding='utf-8').splitlines():
        line = raw_line.strip()
        if not line or line.startswith('#') or '=' not in line:
            continue
        key, value = line.split('=', 1)
        key = key.strip()
        value = value.strip().strip('"').strip("'")
        if key:
            os.environ.setdefault(key, value)


def _env_bool(name: str, default: bool = False) -> bool:
    raw = os.environ.get(name)
    if raw is None:
        return default
    return raw.strip().lower() in ('1', 'true', 'yes', 'on')


def _env_list(*names: str) -> list[str]:
    items = []
    for name in names:
        raw = os.environ.get(name, '')
        for part in raw.split(','):
            val = part.strip()
            if val and val not in items:
                items.append(val)
    return items


def _normalize_origin(origin: str) -> str:
    val = origin.strip().rstrip('/')
    if not val:
        return ''
    if '://' not in val:
        return f'https://{val}'
    return val


_load_dotenv(BASE_DIR / '.env')

# Chave secreta (em produção, definir variável de ambiente DJANGO_SECRET_KEY)
SECRET_KEY = os.environ.get(
    'DJANGO_SECRET_KEY',
    'django-insecure-medflow-local-onpremise-dev-key-change-in-production',
)

DEBUG = _env_bool('DJANGO_DEBUG', True)

# Hosts permitidos (locais + variáveis de ambiente + detecção automática de PaaS)
ALLOWED_HOSTS = ['127.0.0.1', 'localhost', 'testserver']
for _host in _env_list('DJANGO_ALLOWED_HOSTS', 'ALLOWED_HOSTS'):
    if _host not in ALLOWED_HOSTS:
        ALLOWED_HOSTS.append(_host)

for _paas_host in (
    os.environ.get('RENDER_EXTERNAL_HOSTNAME', '').strip(),
    os.environ.get('RAILWAY_PUBLIC_DOMAIN', '').strip(),
    os.environ.get('VERCEL_URL', '').strip(),
):
    if _paas_host and _paas_host not in ALLOWED_HOSTS:
        ALLOWED_HOSTS.append(_paas_host)

_pa_domain = os.environ.get('PYTHONANYWHERE_DOMAIN', '').strip()
_pa_user = os.environ.get('USER', '').strip()
if _pa_domain and _pa_user:
    _pa_host = f'{_pa_user}.{_pa_domain}'
    if _pa_host not in ALLOWED_HOSTS:
        ALLOWED_HOSTS.append(_pa_host)

_fly_app = os.environ.get('FLY_APP_NAME', '').strip()
if _fly_app and f'{_fly_app}.fly.dev' not in ALLOWED_HOSTS:
    ALLOWED_HOSTS.append(f'{_fly_app}.fly.dev')

_heroku_app = os.environ.get('HEROKU_APP_NAME', '').strip()
if _heroku_app and f'{_heroku_app}.herokuapp.com' not in ALLOWED_HOSTS:
    ALLOWED_HOSTS.append(f'{_heroku_app}.herokuapp.com')

# Origens confiáveis para CSRF (obrigatório em Django 4+ quando servido via HTTPS/proxy)
CSRF_TRUSTED_ORIGINS = []
for _origin in _env_list('DJANGO_CSRF_TRUSTED_ORIGINS', 'CSRF_TRUSTED_ORIGINS'):
    _norm = _normalize_origin(_origin)
    if _norm and _norm not in CSRF_TRUSTED_ORIGINS:
        CSRF_TRUSTED_ORIGINS.append(_norm)

_render_url = _normalize_origin(os.environ.get('RENDER_EXTERNAL_URL', ''))
if _render_url and _render_url not in CSRF_TRUSTED_ORIGINS:
    CSRF_TRUSTED_ORIGINS.append(_render_url)

# Deriva automaticamente origens HTTPS (e HTTP em modo debug) a partir dos ALLOWED_HOSTS configurados
for _host in ALLOWED_HOSTS:
    if _host in ('*', 'testserver'):
        continue
    _pattern = f'*{_host}' if _host.startswith('.') else _host
    _https_origin = f'https://{_pattern}'
    if _https_origin not in CSRF_TRUSTED_ORIGINS:
        CSRF_TRUSTED_ORIGINS.append(_https_origin)
    if DEBUG or _host in ('127.0.0.1', 'localhost'):
        _http_origin = f'http://{_pattern}'
        if _http_origin not in CSRF_TRUSTED_ORIGINS:
            CSRF_TRUSTED_ORIGINS.append(_http_origin)

INSTALLED_APPS = [
    'django.contrib.admin',
    'django.contrib.auth',
    'django.contrib.contenttypes',
    'django.contrib.sessions',
    'django.contrib.messages',
    'django.contrib.staticfiles',
    'baseApp',
]

MIDDLEWARE = [
    'django.middleware.security.SecurityMiddleware',
    'django.contrib.sessions.middleware.SessionMiddleware',
    'django.middleware.common.CommonMiddleware',
    'django.middleware.csrf.CsrfViewMiddleware',
    'django.contrib.auth.middleware.AuthenticationMiddleware',
    'django.contrib.messages.middleware.MessageMiddleware',
    'django.middleware.clickjacking.XFrameOptionsMiddleware',
]

ROOT_URLCONF = 'config.urls'

TEMPLATES = [
    {
        'BACKEND': 'django.template.backends.django.DjangoTemplates',
        'DIRS': [BASE_DIR / 'templates'],
        'APP_DIRS': True,
        'OPTIONS': {
            'context_processors': [
                'django.template.context_processors.debug',
                'django.template.context_processors.request',
                'django.contrib.auth.context_processors.auth',
                'django.contrib.messages.context_processors.messages',
                'baseApp.context_processors.medflow_context',
            ],
        },
    },
]

WSGI_APPLICATION = 'config.wsgi.application'

DATABASES = {
    'default': {
        'ENGINE': 'django.db.backends.sqlite3',
        'NAME': BASE_DIR / 'db.sqlite3',
    }
}

AUTH_PASSWORD_VALIDATORS = [
    {
        'NAME': 'django.contrib.auth.password_validation.UserAttributeSimilarityValidator',
    },
    {
        'NAME': 'django.contrib.auth.password_validation.MinimumLengthValidator',
        'OPTIONS': {'min_length': 8},
    },
    {
        'NAME': 'django.contrib.auth.password_validation.CommonPasswordValidator',
    },
    {
        'NAME': 'django.contrib.auth.password_validation.NumericPasswordValidator',
    },
]

# Internacionalização - Português do Brasil
LANGUAGE_CODE = 'pt-br'
TIME_ZONE = 'America/Sao_Paulo'
USE_I18N = True
USE_TZ = True

# Arquivos estáticos e mídia local (protegida via views autenticadas)
STATIC_URL = 'static/'
STATICFILES_DIRS = [
    BASE_DIR / 'static',
    ('manual', BASE_DIR / 'docs' / 'prototipos' / 'imagens'),
]
MEDIA_URL = 'media/'
MEDIA_ROOT = BASE_DIR / 'media'

DEFAULT_AUTO_FIELD = 'django.db.models.BigAutoField'

# Autenticação e rotas protegidas
LOGIN_URL = 'login'
LOGIN_REDIRECT_URL = 'painel'
LOGOUT_REDIRECT_URL = 'login'

# Segurança LGPD, proxy reverso (HTTPS em deploy) e proteção de dados sensíveis (CPF, prontuários)
SECURE_PROXY_SSL_HEADER = ('HTTP_X_FORWARDED_PROTO', 'https')
USE_X_FORWARDED_HOST = _env_bool('DJANGO_USE_X_FORWARDED_HOST', False)
X_FRAME_OPTIONS = 'DENY'
SECURE_CONTENT_TYPE_NOSNIFF = True
SESSION_COOKIE_HTTPONLY = True
CSRF_COOKIE_HTTPONLY = False
SESSION_COOKIE_SAMESITE = 'Lax'
CSRF_COOKIE_SAMESITE = 'Lax'
_secure_cookies = _env_bool('DJANGO_SECURE_COOKIES', False)
SESSION_COOKIE_SECURE = _secure_cookies
CSRF_COOKIE_SECURE = _secure_cookies
SESSION_COOKIE_AGE = 28800  # 8 horas (turno clínico)
SESSION_SAVE_EVERY_REQUEST = True

# Mensagens do Django
from django.contrib.messages import constants as messages
MESSAGE_TAGS = {
    messages.DEBUG: 'info',
    messages.INFO: 'info',
    messages.SUCCESS: 'success',
    messages.WARNING: 'warning',
    messages.ERROR: 'error',
}
