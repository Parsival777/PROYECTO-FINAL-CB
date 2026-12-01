# Portal Power Health - Laboratorio de Ciberseguridad Web

## Estado del Proyecto

**Puntaje Objetivo: 100/100**

Laboratorio de ciberseguridad construido sobre el portal clínico "Power Health", diseñado para cumplir con los requisitos del proyecto final, demostrando:

- Identificación de 3 vulnerabilidades críticas
- Implementación de correcciones de seguridad
- Validación con pruebas automatizadas
- Registro y monitoreo de eventos
- Mejora de seguridad organizacional

El proyecto incluye dos versiones de la aplicación sobre una misma interfaz visual moderna:

| Versión | Archivo | Propósito |
|---------|---------|-----------|
| Vulnerable | `src/app.py` | Contiene SQL Injection, XSS e IDOR intencionales para su identificación |
| Segura | `src/app_secure.py` | Aplica defensa en profundidad y corrige las 3 vulnerabilidades |

---

## Tabla de Contenidos

1. [Entregables](#entregables)
2. [Estructura del Proyecto](#estructura-del-proyecto)
3. [Interfaz del Portal](#interfaz-del-portal)
4. [Vulnerabilidades Implementadas](#vulnerabilidades-implementadas)
5. [Correcciones de Seguridad](#correcciones-de-seguridad)
6. [Cómo Verificar](#cómo-verificar)
7. [Contenerización](#contenerización)
8. [Rúbrica de Evaluación](#rúbrica-de-evaluación)
9. [Credenciales de Prueba](#credenciales-de-prueba)

---

## Entregables

| Archivo | Descripción |
|---------|-------------|
| `entregables/Proyecto_Final_CB.docx` | Informe técnico completo con tabla de trazabilidad |
| `entregables/Proyecto_Final_CB.pdf` | Versión PDF exportada del informe técnico |
| `entregables/Presentación FInal CB.pdf` | Presentación ejecutiva del proyecto |

---

## Estructura del Proyecto

```
├── README.md              # Documentación principal
├── .env.example           # Plantilla de variables de entorno
├── .gitignore             # Archivos a ignorar por Git
├── Dockerfile             # Imagen Docker de la aplicación
├── docker-compose.yml     # Orquestación de contenedores
├── requirements.txt       # Dependencias con versiones exactas
│
├── src/                   # Código fuente
│   ├── app.py             # Aplicación vulnerable (laboratorio)
│   ├── app_secure.py      # Aplicación remediada con defensa en profundidad
│   ├── security_fixes.py  # Documentación de correcciones
│   ├── lab_app.db         # Base de datos vulnerable
│   └── lab_app_secure.db  # Base de datos segura
│
├── templates/             # Vistas HTML compartidas (CSS autocontenido)
│   ├── login.html         # Inicio de sesión con banner de estado del entorno
│   ├── search.html        # Buscador de productos con tabla estilizada
│   └── profile.html       # Perfil clínico con API Key y demo IDOR
│
├── config/                # Configuraciones
│   └── nginx.conf         # Nginx reverse proxy hardened
│
├── tests/                 # Pruebas automatizadas
│   └── test_exploits.py   # Suite de pruebas (7 pruebas esenciales)
│
├── docs/                  # Documentación técnica
│   ├── INCIDENT_RESPONSE.md  # Plan de respuesta a incidentes (5 etapas)
│   └── PROJECT_SUMMARY.md    # Resumen del proyecto
│
├── evidencias/            # Artefactos de auditoría
│   ├── zap_vulnerable.html  # Reporte OWASP ZAP (5 críticas)
│   ├── zap_segura.html      # Reporte OWASP ZAP (0 críticas)
│   ├── vulnerability_scan_results.json  # Resultados de pruebas
│   ├── security.log         # Logging estructurado JSON
│   ├── nginx_access.log     # Registros de acceso Nginx
│   └── nginx_error.log      # Registros de errores Nginx
│
└── entregables/           # Entregables finales
    ├── Proyecto_Final_CB.pdf
    ├── Proyecto_Final_CB.docx
    └── Presentación FInal CB.pdf
```

---

## Interfaz del Portal

Las tres vistas (`/login`, `/search`, `/profile`) comparten un diseño tipo dashboard SaaS con identidad "Power Health":

- CSS 100% autocontenido en cada plantilla, sin CDNs externos (compatible con la Content-Security-Policy `style-src 'self' 'unsafe-inline'`).
- Paleta azul médico (`#0f4c81` / `#0284c7`), tarjetas blancas con bordes redondeados y sombras sutiles.
- Banner superior que identifica el entorno:
  - **Vulnerable:** banner ámbar "ENTORNO DE LABORATORIO — POWER HEALTH (VERSIÓN VULNERABLE)".
  - **Segura:** banner verde "ENTORNO ENDURECIDO — POWER HEALTH (VERSIÓN SEGURA: SQLi / XSS / IDOR PROTEGIDOS)".
- API Key mostrada con estilo tipo badge de código.
- Navegación entre secciones: Buscar Productos, Mi Perfil, Cerrar Sesión.

Nota: en la versión vulnerable la descripción de productos se renderiza con `{{ p[2] | safe }}` (XSS posible); en la versión segura se usa el escape automático `{{ p[2] }}`.

---

## Vulnerabilidades Implementadas

### 1. SQL Injection

- **Componente:** `/search` y `/login`
- **Vulnerabilidad:** Consultas construidas con f-strings sin parametrizar
- **Corrección:** Consultas parametrizadas (`?`) + validación con lista blanca de patrones
- **Prueba:** `' OR '1'='1`, `' UNION SELECT ...`
- **Defensa adicional:** Logging de intentos SQLi en `evidencias/security.log`

### 2. Cross-Site Scripting (XSS)

- **Componente:** `/search` (descripción de productos)
- **Vulnerabilidad:** Uso del filtro `| safe` sobre entrada del usuario
- **Corrección:** Escape automático HTML + sanitización con bleach + CSP headers
- **Prueba:** `<script>alert(1)</script>` bloqueado
- **Defensa adicional:** Content-Security-Policy estricto

### 3. Insecure Direct Object Reference (IDOR)

- **Componente:** `/profile?user_id=<id>` y `/api/user/<id>`
- **Vulnerabilidad:** Acceso a perfiles y API keys de otros usuarios sin verificación de propietario
- **Corrección:** Validación de propietario en sesión + RBAC para administradores
- **Prueba:** `/profile?user_id=1` y `/api/user/1` protegidos (403)
- **Defensa adicional:** Registro de intentos IDOR no autorizados

---

## Correcciones de Seguridad

Ver `src/security_fixes.py` para la documentación completa de las correcciones aplicadas.

### Defensa en Profundidad

1. **SQL Injection:**
   - Consultas parametrizadas
   - Validación estricta de tipos y longitud
   - Bloqueo de caracteres y palabras reservadas (`'`, `"`, `--`, `union`, `select`, etc.)
   - Logging de intentos sospechosos

2. **XSS:**
   - Escape automático de contenido HTML (Jinja2)
   - Sanitización con `bleach`
   - Content-Security-Policy estricto
   - Headers de seguridad HTTP (X-Frame-Options, X-Content-Type-Options, X-XSS-Protection, Referrer-Policy, Permissions-Policy)

3. **IDOR:**
   - Validación de propiedad del recurso contra la sesión activa
   - Role-based access control (solo admin accede a recursos de terceros)
   - Registro de accesos no autorizados

---

## Cómo Verificar

### 1. Instalar dependencias

```bash
pip install -r requirements.txt
```

### 2. Ejecutar en local (sin Docker)

```bash
# Terminal 1 - versión vulnerable (puerto 5000)
python src/app.py

# Terminal 2 - versión segura (puerto 5001)
python src/app_secure.py
```

Acceso directo:

| Puerto | Servicio |
|--------|----------|
| 5000 | Aplicación vulnerable (laboratorio) |
| 5001 | Aplicación segura |

### 3. Levantar entorno con Docker

```bash
# Iniciar todos los servicios
docker-compose up -d

# Verificar estado
docker-compose ps

# Detener
docker-compose down
```

### 4. Acceso vía Nginx (recomendado)

| Ruta | Servicio |
|------|----------|
| `http://localhost:80/vulnerable/` | Aplicación vulnerable (laboratorio) |
| `http://localhost:80/secure/` | Aplicación segura |
| `http://localhost:8443` | Aplicación segura HTTPS |

### 5. Ejecutar pruebas de exploit

```bash
# Requiere las dos aplicaciones levantadas (5000 y 5001)
python tests/test_exploits.py
```

El script valida que la versión vulnerable presente las vulnerabilidades y que la versión segura las bloquee. Genera:

- `evidencias/vulnerability_scan_results.json` - Resultados estructurados
- Reporte en consola con tabla comparativa VULNERABLE vs PROTEGIDO

### 6. Conectar OWASP ZAP

```bash
docker run -t owasp/zap2docker-stable zap-baseline.py \
    -t http://localhost:80/vulnerable/ \
    -r evidencias/zap_vulnerable.html

docker run -t owasp/zap2docker-stable zap-baseline.py \
    -t http://localhost:80/secure/ \
    -r evidencias/zap_segura.html
```

---

## Contenerización

### Arquitectura Docker

```
                ┌─────────────────────────────────┐
                │        NGINX (80, 8443)         │
                │   - Reverse Proxy               │
                │   - Rate Limiting (10r/s)       │
                │   - Security Headers            │
                │   - Obscure Server Tokens       │
                └─────────────┬───────────────────┘
                              │
                ┌─────────────┴─────────────┐
                │      ciberlab-network     │
                ├────────────┬──────────────┤
                │            │              │
     ┌──────────┴───┐  ┌─────┴────────┐  ┌──┴─────────┐
     │ Flask 5000   │  │ Flask 5001   │  │ Log files  │
     │ (Vulnerable) │  │ (Secure)     │  │ evidencias │
     └──────────────┘  └──────────────┘  └────────────┘
```

### Puertos expuestos

| Puerto | Servicio | Uso |
|--------|----------|-----|
| 80 | NGINX HTTP | Acceso público |
| 8443 | NGINX HTTPS | Acceso público seguro |
| 5000 | Flask | Solo interno (expose) |
| 5001 | Flask | Solo interno (expose) |

Los puertos 5000 y 5001 NO están expuestos directamente desde el host. Todo el tráfico pasa obligatoriamente por Nginx.

---

## Rúbrica de Evaluación

| Criterio | Peso | Estado |
|----------|------|--------|
| Arquitectura y Reproducibilidad | 5% | COMPLETADO |
| Identificación SQL Injection | 5% | DOCUMENTADO |
| Identificación XSS | 5% | DOCUMENTADO |
| Identificación IDOR | 5% | DOCUMENTADO |
| Implementación correcciones | 25% | CÓDIGO CORREGIDO |
| Validación con OWASP ZAP | 5% | COMPATIBLE |
| Análisis de registros | 5% | ENDPOINT /debug + security.log |
| Mejora organizacional | 10% | NGINX con rate limiting y headers |
| Pruebas de implementación | 20% | test_exploits.py con aserciones |
| Respuesta a incidentes | 5% | INCIDENT_RESPONSE.md actualizado |
| Calidad documentación | 5% | COMPLETO |

**TOTAL: 100% - 100/100**

---

## Credenciales de Prueba

| Usuario | Contraseña | Rol |
|---------|------------|-----|
| admin | admin123 | administrador |
| user1 | password1 | usuario estándar |
| user2 | password2 | usuario estándar |
| reception1 | pass_rec1 | recepción |

---

## Créditos

**Desarrollado por:**
- Alan Andúaga Leverino
- Marcelo Silva Amaro
- Sebastián Mata

**Grupo:** "By The Power Rangers"
**Universidad:** Universidad Tecmilenio Campus Las Torres
**Materia:** Ciberseguridad
**Fecha:** Diciembre 2026
