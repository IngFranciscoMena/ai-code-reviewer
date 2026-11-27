# AI Code Reviewer

API construida con FastAPI y organizada por responsabilidades. Los endpoints
usan un proveedor OpenAI-compatible configurable y un agente que valida las
respuestas con los schemas de la API.

## Estructura

```text
.
|-- .github/
|   `-- skills/              # Skills personalizadas del proyecto
|-- app/
|   |-- agents/              # Integraciones con agentes de IA
|   |-- core/                # Configuracion compartida
|   |-- main.py              # Ensamblado de la aplicacion FastAPI
|   |-- routers/             # Endpoints y APIRouter
|   |-- schemas/             # Modelos Pydantic de entrada/salida
|   `-- services/            # Logica de negocio
|-- tests/                   # Pruebas automatizadas
|-- .env.example             # Plantilla de variables de entorno
└-- requirements.txt         # Dependencias
```

`GET /health` devuelve `{"status": "ok"}` para comprobar la disponibilidad de
la API.

## Endpoints de analisis

Los cuatro endpoints aceptan el mismo cuerpo JSON, con `language` configurado
como `python`, el codigo y un contexto opcional. Swagger muestra los ejemplos
definidos en los schemas.

```text
POST /code/review     # Calidad y mantenibilidad
POST /code/security   # Posibles vulnerabilidades
POST /code/refactor   # Sugerencias de refactorizacion
POST /code/document   # Documentacion tecnica
```

Configura un proveedor real mediante las variables de entorno indicadas abajo.
El codigo fuente y el contexto se envian a ese proveedor para el analisis, pero
las entradas que coinciden con patrones comunes de credenciales se rechazan
localmente y no se envian. El codigo nunca se ejecuta. Usa un proveedor de
confianza y no incluyas secretos en los fragmentos.

## Instalacion y ejecucion

Desde la raiz del proyecto, crea y activa un entorno virtual e instala las
dependencias:

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
Copy-Item .env.example .env
```

Inicia el servidor de desarrollo:

```powershell
python -m uvicorn app.main:app --reload
```

La API estara disponible en `http://127.0.0.1:8000` y la documentacion
interactiva en `http://127.0.0.1:8000/docs`.

Ejecuta las pruebas con:

```powershell
python -m pytest
```

Genera un resumen de cobertura en consola y un reporte HTML:

```powershell
python -m pytest --cov=app --cov-report=term-missing --cov-report=html
```

El reporte HTML se genera en `htmlcov/index.html`.

## Configuracion

La configuracion se centraliza en `app/core/config.py` y se carga desde
variables de entorno o desde `.env`. `MAX_CODE_LENGTH` define el numero maximo
de caracteres aceptados para el codigo enviado. Consulta `.env.example` para
ver las opciones disponibles. No guardes credenciales ni secretos en el
repositorio.

Los contratos Pydantic para solicitudes y respuestas de analisis estan en
`app/schemas/code_analysis.py`; incluyen ejemplos JSON en su esquema OpenAPI
para mostrarlos en Swagger.

## Skills de analisis

`app/agents/skill_manager.py` descubre los metadatos de las skills en
`.github/skills/` y carga solo las instrucciones y recursos locales enlazados
de la skill asociada a la operacion solicitada. Los recursos se limitan a
`references/` y `assets/` dentro de esa skill; no se ejecutan scripts. La
respuesta `skills_applied` se construye a partir de los metadatos validados,
no del contenido generado por el modelo.

La variable `SKILLS_ENABLED` activa o desactiva esta integracion. Con
`SKILLS_ENABLED=false`, el agente continua sin instrucciones de skill y
devuelve `skills_applied` vacio; reinicia el proceso para que la configuracion
tenga efecto. Una skill requerida inexistente o invalida
produce un error controlado de servicio no disponible.

## Analisis estatico de Python

`app/tools/code_analysis.py` utiliza `ast` sin importar ni ejecutar el codigo
recibido. Verifica sintaxis y, segun la operacion y los checks declarados por
la skill, extrae estructura, parametros, imports, handlers de excepcion,
ramificaciones y patrones que requieren revision. Los patrones inseguros se
marcan como heuristicas no confirmadas. `MAX_CODE_LENGTH`, `MAX_AST_NODES` y
`MAX_AST_DEPTH` limitan el volumen y la complejidad procesados. En el contexto
del modelo, los hechos verificables por analisis estatico se diferencian de las
evaluaciones y recomendaciones del modelo.

## Proveedor de IA

El proveedor `openai` reutiliza el cliente compatible con OpenAI para enviar
solicitudes Chat Completions (`POST /chat/completions`) con respuesta JSON.
La configuracion predeterminada usa Groq Cloud y el modelo
`openai/gpt-oss-120b`. El prompt de sistema incluye las instrucciones y recursos
de la skill elegida; el mensaje de usuario incluye el codigo, el contexto y los
resultados del analisis estatico. El contenido JSON generado se valida contra
el schema Pydantic del endpoint antes de responder.

Duplica `.env.example` como `.env` y sustituye el valor de `AI_API_KEY` por una
clave de Groq Cloud. No guardes una clave real en el repositorio: `.env` esta
excluido por `.gitignore`. Cambia `AI_BASE_URL` y `AI_MODEL` para usar otro
proveedor compatible con OpenAI.

Variables disponibles:

| Variable | Descripcion | Valor de ejemplo |
|---|---|---|
| `MAX_CODE_LENGTH` | Maximo de caracteres de codigo | `10000` |
| `MAX_AST_NODES` | Maximo de nodos AST procesados | `10000` |
| `MAX_AST_DEPTH` | Profundidad AST maxima | `100` |
| `SKILLS_ENABLED` | Habilita la carga de skills | `true` |
| `AI_PROVIDER` | `openai`, `openai_compatible` (valor anterior) o `simulated` | `openai` |
| `AI_API_KEY` | Clave del proveedor | Configurar localmente |
| `AI_MODEL` | Identificador del modelo | `openai/gpt-oss-120b` |
| `AI_BASE_URL` | URL base de la API compatible (sin `/chat/completions`) | `https://api.groq.com/openai/v1` |
| `AI_TIMEOUT` | Tiempo limite en segundos | `60` |

`simulated` es solo para pruebas y demostraciones. Sus respuestas se marcan
con `"simulated": true`; no representan analisis del modelo. La configuracion
de ejemplo usa el proveedor real y requiere una clave antes de llamar a los
endpoints. Para una demostracion sin servicio externo, cambia
`AI_PROVIDER=simulated` en `.env`; el indicador `simulated` se conserva en las
respuestas.

El proveedor informa errores controlados sin exponer la clave: credenciales
rechazadas (HTTP 502), limite del proveedor (HTTP 503), problemas de conexion
(HTTP 503), timeout (HTTP 504) y respuestas invalidas o incompatibles con el
schema (HTTP 502).

### Verificar con Swagger

1. Define `AI_API_KEY` en `.env` y confirma que `AI_PROVIDER=openai`,
   `AI_MODEL=openai/gpt-oss-120b`, `AI_BASE_URL=https://api.groq.com/openai/v1`
   y `AI_TIMEOUT=60`.
2. Inicia FastAPI con `python -m uvicorn app.main:app --reload`.
3. Abre `http://127.0.0.1:8000/docs`, expande `POST /code/review` y pulsa
   **Try it out**.
4. Envia el ejemplo de solicitud y comprueba una respuesta HTTP 200 con los
   campos del schema de calidad, `skills_applied` y `"simulated": false`.
   Los otros tres endpoints se prueban del mismo modo usando el ejemplo del
   schema correspondiente.

## Solicitud de prueba

Con el servidor iniciado y `.env` configurado, envia una solicitud de ejemplo
al endpoint de calidad desde PowerShell:

```powershell
$body = @{
    language = "python"
    code = "def greet(name):`n    return f'Hello, {name}'"
    context = "Formats a greeting for a user."
} | ConvertTo-Json

Invoke-RestMethod `
    -Uri "http://127.0.0.1:8000/code/review" `
    -Method Post `
    -ContentType "application/json" `
    -Body $body
```

Los otros endpoints usan el mismo cuerpo: `/code/security`, `/code/refactor`
y `/code/document`.
