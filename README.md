# AI Code Reviewer

API para analizar fragmentos de Python con un agente configurable. Ofrece
revisión de calidad, análisis de seguridad, sugerencias de refactorización y
generación de documentación técnica. El análisis combina instrucciones
especializadas (Agent Skills), resultados de análisis estático y, cuando se
configura, un proveedor de IA compatible con OpenAI.

> La aplicación analiza texto fuente; no importa ni ejecuta el código enviado.
> Las conclusiones de IA son sugerencias que requieren revisión humana y no
> sustituyen una auditoría ni una herramienta de seguridad especializada.

## 1. Descripción del proyecto

### Problemática

Revisar código manualmente puede llevar tiempo y los criterios cambian según
la tarea: mantenibilidad, seguridad, refactorización o documentación. Un
análisis automatizado genérico también puede omitir el contexto de la revisión
o confundir señales heurísticas con defectos confirmados.

### Solución y objetivo

AI Code Reviewer expone una API que dirige cada solicitud a un agente con
instrucciones de operación y una skill especializada. Antes de llamar al
modelo, el agente obtiene evidencia estática del fragmento. Valida la
respuesta generada con un schema Pydantic específico para la operación y la
devuelve con metadatos sobre las skills aplicadas y el uso de un proveedor
simulado.

El objetivo es producir análisis estructurados, reproducibles en formato,
extensibles mediante skills locales y compatibles con más de un proveedor
OpenAI-compatible, manteniendo las responsabilidades separadas.

### Tecnologías

- **Python** y **FastAPI**: API HTTP, inyección de dependencias y Swagger UI.
- **Pydantic / pydantic-settings**: validación de solicitudes, respuestas y
  configuración.
- **Python `ast`**: análisis estático sin ejecutar el código analizado.
- **HTTPX**: comunicación con proveedores OpenAI-compatible.
- **PyYAML**: lectura del frontmatter YAML de las skills.
- **Agent Skills**: instrucciones Markdown con metadatos y recursos locales.
- **pytest**: pruebas unitarias y de integración.

## 2. Funcionalidad de la API

### Arquitectura y directorios

La aplicación separa las rutas HTTP, los schemas, la lógica de servicio, el
agente, el proveedor externo y las herramientas estáticas. FastAPI construye
las dependencias desde `app/services/dependencies.py`; las rutas conservan
contratos de entrada y salida definidos por Pydantic.

```text
.
|-- .github/
|   `-- skills/
|       |-- code-quality-reviewer/
|       |-- secure-code-reviewer/
|       |-- code-refactoring/
|       `-- technical-documentation/
|-- app/
|   |-- agents/
|   |   |-- code_review_agent.py
|   |   |-- providers.py
|   |   `-- skill_manager.py
|   |-- core/config.py
|   |-- routers/
|   |-- schemas/
|   |-- services/
|   |-- tools/code_analysis.py
|   `-- main.py
|-- tests/
|   |-- integration/
|   `-- unit/
|-- .env.example
└-- requirements.txt
```

| Componente | Responsabilidad |
|---|---|
| `app/main.py` | Crea FastAPI, registra los routers y traduce errores de análisis, skills y proveedor a respuestas HTTP controladas. |
| `app/routers/` | Define los endpoints y asocia cada uno con el servicio y el schema de respuesta. |
| `app/schemas/` | Define el cuerpo común de solicitud y los cuatro modelos Pydantic de salida. |
| `app/services/code_analysis.py` | Delega cada operación al método correspondiente del agente. |
| `app/services/dependencies.py` | Construye proveedor, gestor de skills, herramienta estática, agente y servicio mediante dependencias de FastAPI. |
| `app/agents/code_review_agent.py` | Combina reglas comunes, instrucciones de operación, skill, recursos y análisis estático; valida la respuesta del modelo. |
| `app/agents/providers.py` | Define el protocolo de proveedor, el cliente HTTP OpenAI-compatible, el proveedor simulado y los errores normalizados. |
| `app/agents/skill_manager.py` | Descubre, valida y carga skills y recursos locales permitidos. |
| `app/tools/code_analysis.py` | Analiza sintaxis y nodos AST, extrae estructura y genera señales heurísticas según la operación y la skill. |
| `app/core/config.py` | Carga y valida la configuración de entorno, incluida la URL base y el proveedor seleccionado. |
| `.github/skills/` | Mantiene instrucciones, criterios y ejemplos de salida por tarea. |
| `tests/unit/`, `tests/integration/` | Comprueban componentes individuales y el comportamiento HTTP con proveedores de prueba. |

### Contrato común de solicitud

Los cuatro endpoints reciben un objeto con:

| Campo | Tipo | Reglas |
|---|---|---|
| `language` | `string` | Actualmente solo acepta `"python"`. |
| `code` | `string` | Obligatorio, no vacío ni solo espacios; máximo `MAX_CODE_LENGTH` (10 000 por defecto). |
| `context` | `string` o `null` | Opcional; contexto funcional proporcionado por quien llama. |

Ejemplo:

```json
{
  "language": "python",
  "code": "def greet(name):\n    return f'Hello, {name}'",
  "context": "Formats a greeting for a user."
}
```

### Endpoints

| Método y ruta | Skill | Resultado principal |
|---|---|---|
| `POST /code/review` | `code-quality-reviewer` | `summary` y `findings` de calidad y mantenibilidad. |
| `POST /code/security` | `secure-code-reviewer` | `summary` y `findings` de posibles riesgos de seguridad. |
| `POST /code/refactor` | `code-refactoring` | `summary` y `suggestions` de refactorización. |
| `POST /code/document` | `technical-documentation` | Campo `documentation` con documentación técnica. |
| `GET /health` | — | Estado básico: `{"status": "ok"}`. |

Los cuatro endpoints de análisis devuelven además `skills_applied` y
`simulated`. Cada finding o sugerencia puede incluir `category`, `severity`,
`description`, `line` y `recommendation`. `severity` usa `INFO`, `LOW`,
`MEDIUM`, `HIGH` o `CRITICAL`; `line` puede ser nulo.

Los siguientes cuerpos son **ejemplos ilustrativos** de la forma de respuesta;
el contenido generado depende del fragmento, del contexto y del modelo.

**`POST /code/review`**

```json
{
  "summary": "La función es sencilla; conviene precisar su nombre.",
  "findings": [
    {
      "category": "naming",
      "severity": "LOW",
      "description": "El nombre no describe claramente el resultado.",
      "line": 1,
      "recommendation": "Usar un nombre que refleje la operación."
    }
  ],
  "skills_applied": [
    {"name": "code-quality-reviewer", "description": "Revisa calidad y mantenibilidad."}
  ],
  "simulated": false
}
```

**`POST /code/security`**

```json
{
  "summary": "No se identificaron riesgos confirmados en el fragmento.",
  "findings": [],
  "skills_applied": [
    {"name": "secure-code-reviewer", "description": "Revisa riesgos de seguridad con evidencia."}
  ],
  "simulated": false
}
```

**`POST /code/refactor`**

```json
{
  "summary": "No se requieren cambios estructurales evidentes.",
  "suggestions": [],
  "skills_applied": [
    {"name": "code-refactoring", "description": "Propone refactorizaciones que preservan comportamiento."}
  ],
  "simulated": false
}
```

**`POST /code/document`**

```json
{
  "documentation": "## greet(name)\n\nFormats a greeting for the supplied name.",
  "skills_applied": [
    {"name": "technical-documentation", "description": "Documenta interfaces con evidencia disponible."}
  ],
  "simulated": false
}
```

Cuando `AI_PROVIDER=simulated`, `simulated` es `true` y el contenido indica
que no se realizó el análisis real. El proveedor simulado se conserva para
pruebas y demostraciones; el proveedor real no produce una respuesta simulada
como fallback.

### Configuración del entorno y proveedor

La configuración se lee desde variables de entorno y `.env`; `.env` no debe
añadirse al repositorio. Copia la plantilla y asigna una clave propia de Groq
Cloud:

```powershell
Copy-Item .env.example .env
```

Configura en `.env`:

```dotenv
AI_PROVIDER=openai
AI_API_KEY=tu-clave-de-groq
AI_MODEL=openai/gpt-oss-120b
AI_BASE_URL=https://api.groq.com/openai/v1
AI_TIMEOUT=60
```

`AI_API_KEY` es un `SecretStr` y se envía como Bearer token desde el cliente
HTTP; no se incluye en el código ni en las respuestas. `AI_BASE_URL` es la
base del servicio, no debe incluir `/chat/completions`. El cliente agrega esa
ruta y solicita una respuesta JSON. Se puede seleccionar otro servicio
compatible cambiando la URL y el modelo. `AI_PROVIDER=openai_compatible` se
mantiene como valor anterior compatible. Para pruebas sin servicio externo,
usa `AI_PROVIDER=simulated`.

Otras variables configurables:

| Variable | Propósito | Valor predeterminado |
|---|---|---:|
| `APP_NAME` | Nombre de la aplicación | `AI Code Reviewer` |
| `APP_VERSION` | Versión publicada en la API | `0.1.0` |
| `DEBUG` | Modo debug de FastAPI | `false` |
| `MAX_CODE_LENGTH` | Longitud máxima del código | `10000` |
| `MAX_AST_NODES` | Máximo de nodos AST procesados | `10000` |
| `MAX_AST_DEPTH` | Profundidad AST máxima | `100` |
| `SKILLS_ENABLED` | Habilita carga de skills | `true` |
| `AI_PROVIDER` | `openai`, `openai_compatible` o `simulated` | `openai` |
| `AI_MODEL` | Identificador del modelo | `openai/gpt-oss-120b` |
| `AI_BASE_URL` | URL base HTTPS del proveedor | `https://api.groq.com/openai/v1` |
| `AI_TIMEOUT` | Timeout HTTP en segundos | `60` |

El validador de configuración requiere HTTPS, excepto HTTP en loopback, y
rechaza credenciales, query o fragment en `AI_BASE_URL`. El proveedor convierte
errores upstream a respuestas controladas: credenciales rechazadas (HTTP
502), límite del proveedor (503), conexión no disponible (503), timeout
(504) y respuesta incompatible con el formato o schema (502). La ausencia de
clave para un proveedor real también se informa como error de configuración.

### Instalación, ejecución y Swagger UI

Desde la raíz del proyecto, en PowerShell:

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
Copy-Item .env.example .env
```

Edita `.env`, agrega la clave de Groq y arranca el servidor:

```powershell
python -m uvicorn app.main:app --reload
```

La ruta de importación `app.main:app` debe ejecutarse desde el directorio raíz
del proyecto. La API queda disponible en `http://127.0.0.1:8000`; Swagger UI
está en `http://127.0.0.1:8000/docs`.

Para verificar un endpoint real:

1. Confirma la configuración `AI_PROVIDER`, `AI_MODEL`, `AI_BASE_URL`,
   `AI_TIMEOUT` y `AI_API_KEY` en `.env`.
2. En Swagger UI, expande uno de los endpoints `POST /code/...` y selecciona
   **Try it out**.
3. Envía el ejemplo de solicitud del schema.
4. Comprueba el código HTTP y la respuesta correspondiente al endpoint. Con
   un proveedor real configurado, `simulated` debe ser `false`.

No se requiere ni se recomienda enviar una clave en el cuerpo de la solicitud.
La salida del modelo puede variar; un error upstream se devuelve con un
mensaje controlado y no debe cambiarse por una respuesta de demostración.

Para ejecutar las pruebas automatizadas:

```powershell
python -m pytest
```

## 3. Propósito y funcionamiento de las skills

Las skills de este proyecto viven en `.github/skills/`. Cada directorio
contiene un `SKILL.md` con metadatos YAML al inicio e instrucciones Markdown.
Los documentos enlazan recursos propios bajo `references/` y `assets/`.

Las cuatro skills comparten una orientación: entregar resultados sustentados,
proporcionados y compatibles con los modelos de respuesta existentes. Las
reglas de revisión piden separar `Static evidence:` (hecho observado por la
herramienta) y `Model assessment:` (juicio del modelo), no ejecutar el código
analizado y no convertir señales heurísticas en vulnerabilidades confirmadas.

| Nombre | Propósito y descripción semántica | Metadatos de análisis estático | Instrucciones y criterios | Recursos enlazados | Endpoint |
|---|---|---|---|---|---|
| `code-quality-reviewer` | Evalúa legibilidad, nombres, complejidad, duplicación, manejo de excepciones y mantenibilidad. | `syntax,structure,parameters,exceptions,imports,complexity` | Solo hallazgos accionables con evidencia; severidad proporcionada y limitaciones explícitas. | `references/criteria.md` y `assets/example-output.json`. | `POST /code/review` |
| `secure-code-reviewer` | Busca riesgos de seguridad con evidencia, validación de entradas, límites de confianza y mitigaciones. | `syntax,structure,parameters,exceptions,imports,suspicious_patterns` | Revisa flujo de datos y operaciones sensibles; las señales estáticas son heurísticas, no vulnerabilidades confirmadas. | `references/security-review-guide.md` y `assets/example-output.json`; la guía enlaza OWASP Top 10 y referencias CWE pertinentes. | `POST /code/security` |
| `code-refactoring` | Recomienda cambios estructurales pequeños que preserven el comportamiento observable. | `syntax,structure,parameters,exceptions,imports,complexity` | Aplica SOLID, DRY, KISS y separación de responsabilidades solo si hay una razón demostrable; indica qué comportamiento verificar. | `references/refactoring-criteria.md` y `assets/example-output.json`. | `POST /code/refactor` |
| `technical-documentation` | Documenta propósito, parámetros, retornos, errores y uso a partir del código disponible. | `syntax,structure,parameters,exceptions,imports` | Evita inventar interfaces o comportamientos; expresa incertidumbre cuando falta evidencia. | `references/documentation-guide.md` y `assets/example-output.json`. | `POST /code/document` |

### Metadatos y estructura de `SKILL.md`

Los cuatro archivos declaran los campos `name`, `description` y
`metadata.ai_code_reviewer_static_checks` en el frontmatter YAML:

```yaml
---
name: code-quality-reviewer
description: Reviews source code for naming, readability, complexity, and maintainability.
metadata:
  ai_code_reviewer_static_checks: "syntax,structure,parameters,exceptions,imports,complexity"
---

# Code quality reviewer

Instrucciones específicas de esta revisión...
```

`name` coincide con el nombre del directorio y usa minúsculas, dígitos y
guiones simples; `description` resume el propósito y cuándo corresponde
aplicar la skill. El bloque Markdown contiene las reglas de análisis y enlaces
a recursos. Los campos `license`, `compatibility` y `allowed-tools` son
admitidos por el modelo de metadatos, pero no están declarados en estas cuatro
skills.

Esta estructura sigue el formato Agent Skills mediante un `SKILL.md` con
frontmatter identificador y cuerpo de instrucciones, y utiliza referencias y
assets para cargar detalles de forma progresiva. El campo
`ai_code_reviewer_static_checks` es una extensión específica de este
proyecto, no una instrucción estándar para ejecutar herramientas. Los recursos
enlazados deben ser locales y estar dentro de `references/` o `assets/`; las
skills no ejecutan scripts. Por usar archivos Markdown/YAML y un formato de
prompt independiente del proveedor, pueden reutilizarse en otros agentes
compatibles con Agent Skills; el metadato de análisis estático requiere una
integración equivalente para tener efecto.

## 4. Personalización del comportamiento del agente

### Descubrimiento y carga

`SkillManager` mantiene una tabla que asocia cada `AnalysisOperation` con una
skill. Cuando las skills están habilitadas, descubre los subdirectorios de
`.github/skills/`, valida el frontmatter y el nombre, exige `SKILL.md` y
rechaza nombres duplicados o directorios/archivos que resuelvan fuera de sus
límites. El catálogo de metadatos se cachea por instancia.

Para una operación, carga de nuevo el `SKILL.md`, valida que sus metadatos no
hayan cambiado y extrae el texto posterior al frontmatter como instrucciones.
Después lee los enlaces locales permitidos de `references/` y `assets/`.
Aplica límites de tamaño a los metadatos, al documento de la skill y a cada
recurso. Si una skill requerida o un recurso es inválido, devuelve un error
controlado de servicio no disponible; no cambia silenciosamente a una skill
simulada.

### Construcción del contexto y respuesta

El flujo del agente es:

```mermaid
flowchart TD
    A["Solicitud HTTP"] --> B["Validación de CodeReviewRequest"]
    B --> C{"¿Código o contexto parece contener credenciales?"}
    C -- Sí --> D["HTTP 422; no llamar al proveedor"]
    C -- No --> E["Seleccionar operación y skill"]
    E --> F{"¿SKILLS_ENABLED?"}
    F -- Sí --> G["Cargar SKILL.md, metadatos e instrucciones"]
    G --> H["Leer recursos locales enlazados"]
    F -- No --> I["Omitir skill, recursos y checks de la skill"]
    H --> J["CodeAnalysisTool: parsear AST y ejecutar checks permitidos"]
    I --> J
    J --> K["Armar prompt de sistema y JSON de usuario"]
    K --> L["Proveedor simulado o OpenAI-compatible"]
    L --> M["Parsear JSON generado"]
    M --> N["Completar skills_applied y simulated"]
    N --> O{"¿Valida el schema Pydantic de la operación?"}
    O -- No --> P["HTTP 502: respuesta inválida"]
    O -- Sí --> Q["Respuesta JSON del endpoint"]
```

El agente realiza estas tareas en orden:

1. Rechaza localmente patrones comunes de credenciales detectados en el código
   o contexto.
2. Obtiene las instrucciones y los recursos de la skill seleccionada, si
   `SKILLS_ENABLED=true`.
3. Ejecuta `CodeAnalysisTool` sobre el texto con `ast.parse`; no importa ni
   ejecuta el fragmento. La operación y el metadato de la skill seleccionan
   checks permitidos.
4. Construye el mensaje de sistema con reglas generales, instrucciones de la
   operación y, si aplica, la descripción, instrucciones y recursos de la
   skill. Construye el mensaje de usuario como JSON con `language`, `context`,
   `code` y `static_analysis`.
5. Envía ambos mensajes al proveedor. El cliente OpenAI-compatible usa
   Chat Completions con formato JSON; `simulated` usa respuestas de
   demostración.
6. Parsea el contenido JSON, asigna `skills_applied` desde metadatos locales y
   `simulated` desde el proveedor, y valida el resultado con el modelo
   Pydantic específico de la operación. JSON malformado o campos
   incompatibles se convierten en error controlado.

El análisis estático informa, según los checks seleccionados, sintaxis,
funciones, clases, parámetros, imports, handlers de excepción y conteos
simples de ramificaciones. En seguridad puede añadir señales como llamadas a
`eval`, deserialización insegura, invocación de procesos o expresiones de
consulta dinámicas. Esas señales se marcan como heurísticas no confirmadas:
por sí solas no prueban explotabilidad ni flujo de datos controlado por un
atacante.

### Agente con y sin skills

Deshabilitar skills elimina las instrucciones, recursos y metadatos de skill
del prompt y deja `skills_applied` vacío. El análisis estático no desaparece:
sin los checks de skill, `CodeAnalysisTool` aplica los checks predeterminados
por operación. Los endpoints y sus schemas no cambian.

| Comportamiento | `SKILLS_ENABLED=true` | `SKILLS_ENABLED=false` | Evidencia en pruebas |
|---|---|---|---|
| Instrucción especializada | Incluye la skill asociada a la operación. | Omite el bloque de skill. | `test_skills_enabled_controls_model_context`. |
| Recursos | Añade al contexto los recursos locales enlazados. | No añade recursos de skill. | `test_all_endpoints_use_their_skill_and_static_context`; `test_skills_enabled_controls_model_context`. |
| Análisis estático | Usa los checks declarados por la skill, restringidos por operación. | Usa checks predeterminados de la operación. | `test_all_endpoints_use_their_skill_and_static_context`; pruebas de `CodeAnalysisTool`. |
| `skills_applied` | Contiene nombre y descripción de la skill validada. | Es una lista vacía. | `test_skills_enabled_controls_model_context`. |
| Skill requerida ausente o inválida | Error controlado; no invoca el proveedor. | No requiere cargar skills. | `test_missing_required_skill_returns_controlled_error`; `test_disabled_manager_does_not_read_skill_directory`. |

Los tests de endpoints capturan las llamadas al proveedor de prueba para
comprobar qué contexto habría recibido el modelo. No requieren ni demuestran
una llamada real a Groq.

## 5. Uso consciente de herramientas de IA

Según el proceso de desarrollo proporcionado para este proyecto, GitHub
Copilot se utilizó como apoyo iterativo dentro de una metodología Vibe Coding:
se propusieron cambios mediante prompts, se revisaron las sugerencias, se
integraron de forma incremental y se contrastaron con el código, los schemas y
las pruebas. Copilot fue una ayuda de desarrollo, no un sustituto de la
validación ni del criterio del desarrollador.

| Etapa | Uso descrito de Copilot | Revisión o validación humana |
|---|---|---|
| Arquitectura | Apoyo para organizar la API en rutas, servicios, schemas, agente, proveedor y herramientas. | Revisar responsabilidades, dependencias y que los endpoints mantengan sus contratos. |
| Implementación incremental | Generación asistida de componentes y cambios acotados mediante prompts. | Leer cada diff y comprobar que el comportamiento corresponde al objetivo antes de conservarlo. |
| Endpoints y modelos | Apoyo con rutas FastAPI y modelos Pydantic de solicitud y respuesta. | Contrastar status/estructura con los schemas y los ejemplos expuestos en Swagger. |
| Skills | Apoyo para organizar `SKILL.md`, instrucciones especializadas, referencias y ejemplos. | Revisar metadatos, límites de recursos, criterios de evidencia y asociación skill-endpoint. |
| Proveedor | Apoyo para integrar el cliente OpenAI-compatible y parametrizar proveedor, modelo, URL, timeout y clave. | Verificar manejo de errores, evitar claves en el código y probar el flujo con dobles de prueba. |
| Pruebas | Apoyo en pruebas unitarias e integración durante el desarrollo. | Revisar que cubran selección de skills, contexto estático, schemas y errores; ejecutar `pytest`. |
| Corrección y validación | Uso iterativo de sugerencias para localizar y corregir problemas identificados. | Reproducir el problema, evaluar la causa, revisar la corrección y volver a validar. |

El repositorio contiene evidencia técnica del diseño y de los controles
anteriores: pruebas de las rutas con un proveedor capturador,
`test_skills_enabled_controls_model_context`,
`test_all_endpoints_use_their_skill_and_static_context`, tests del gestor y de
los schemas, y pruebas de configuración/errores del proveedor. Los archivos
actuales no incluyen un historial de prompts, conversaciones ni trazas de
Copilot; por ello este README no atribuye prompts literales, resultados
específicos ni cambios individuales a una sesión concreta.

### Caso de revisión técnica: importación de `app.main`

Durante el desarrollo se reportó un error de importación de `app.main` al
ejecutar la aplicación. En la estructura actual existe `app/main.py`, el
paquete `app` incluye `__init__.py` y el comando documentado ejecuta Uvicorn
como módulo desde la raíz:

```powershell
python -m uvicorn app.main:app --reload
```

No se dispone aquí del traceback, del comando original ni de una prueba que
identifique la causa raíz. Por tanto, la instrucción anterior documenta la
forma de arranque compatible con la estructura actual, pero no permite afirmar
qué originó el error histórico ni que esa fuera su corrección definitiva. Si
persiste, registra el traceback y verifica el directorio de trabajo, el
intérprete/entorno virtual y la ruta de importación antes de atribuir la causa.

