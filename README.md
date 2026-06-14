# PolySports — Dashboard Polymarket

Dashboard web en Python/Flask para monitorizar **mercados deportivos** y **actividad de ballenas** en Polymarket. Modo oscuro por defecto, responsive y sin base de datos.

**Repositorio:** [github.com/ceciliofdz/PolySports](https://github.com/ceciliofdz/PolySports)

## Características

- Grid de eventos deportivos con volumen, liquidez y volumen 24h
- Filtros: búsqueda, categoría/deporte, solo activos, orden por volumen o liquidez
- Panel lateral de trades grandes (ballenas) con auto-refresh
- Página de detalle por evento con mercados y análisis de ballenas
- Capa de servicios desacoplada y mockeable
- Caché en memoria con TTL configurable

## Estructura

```
app.py                  # Rutas Flask
services/
  gamma_api.py          # Eventos y deportes (Gamma API)
  data_api.py           # Trades y holders (Data API)
  whales.py             # Lógica de detección de ballenas
  http_client.py        # Cliente HTTP compartido
  cache.py              # Caché en memoria
  formatters.py         # Utilidades de formato
templates/              # Jinja2
static/css/             # Estilos
static/js/              # Interactividad
```

## Requisitos

- Python 3.10+
- Conexión a internet (APIs públicas de Polymarket)

## Instalación

```bash
git clone https://github.com/ceciliofdz/PolySports.git
cd PolySports
python -m venv .venv
source .venv/bin/activate   # Windows: .venv\Scripts\activate
pip install -r requirements.txt
cp .env.example .env
```

## Ejecución

```bash
python app.py
```

Abre `http://localhost:5000` en el navegador.

## APIs utilizadas

| Servicio | Base URL | Uso |
|----------|----------|-----|
| Gamma API | `https://gamma-api.polymarket.com` | Eventos, deportes, mercados |
| Data API | `https://data-api.polymarket.com` | Trades y top holders |
| CLOB API | `https://clob.polymarket.com` | Order book (órdenes grandes) |

Si un endpoint cambia, modifica las funciones en `services/gamma_api.py`, `services/data_api.py` o `services/whales.py`. Los métodos están documentados para facilitar mocks en tests.

## Endpoints internos

| Ruta | Descripción |
|------|-------------|
| `GET /` | Dashboard principal |
| `GET /event/<slug>` | Detalle de evento |
| `GET /api/events` | JSON de eventos filtrados |
| `GET /api/whales` | JSON de trades grandes |
| `POST /api/event/<slug>/whales` | Re-análisis de ballenas |

## Variables de entorno

Ver `.env.example`. Los umbrales `MIN_WHALE_*` controlan qué se considera actividad de ballena.

## Próximos pasos sugeridos

- Tests unitarios con mocks de `services/http_client.py`
- WebSockets para actualizaciones en tiempo real
- Persistencia con SQLite/Redis para histórico

## Publicar cambios en GitHub

```bash
git add .
git commit -m "Tu mensaje de commit"
git push origin main
```

> No subas el archivo `.env` (contiene configuración local). Solo comparte `.env.example`.

## Licencia

Uso educativo / personal. Polymarket es marca de sus respectivos titulares.
