# Automatización de assessments de TheHigher

Este repositorio contiene pruebas E2E con Selenium y pytest para verificar el
inicio de sesión y el flujo del cuestionario en TheHigher. Las pruebas usan
Page Objects, esperan los cambios de la interfaz de forma explícita y validan
el acceso al dashboard y el avance entre preguntas.

Los seis flujos disponibles son `admin`, `client`, `client_random`, `employee`,
`candidate` y `candidate_loop`. El último también verifica la navegación de
ida y vuelta de una pregunta. Las respuestas se leen de
`respuestas_assessment.txt` cuando están disponibles; `client_random` usa
respuestas aleatorias.

## Requisitos

- Python 3.10 o posterior.
- Google Chrome instalado. Selenium Manager resolverá el controlador de
  Chrome al iniciar la prueba.
- Una cuenta autorizada para cada flujo que se quiera ejecutar.

## Instalación

Desde la raíz del repositorio:

```bash
python3 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
```

En PowerShell, activa el entorno con:

```powershell
.\.venv\Scripts\Activate.ps1
```

## Configuración

Las credenciales se obtienen exclusivamente del entorno; no las guardes en el
código ni en el repositorio. Configura únicamente las cuentas de los flujos que
vas a ejecutar. Por ejemplo, en macOS/Linux:

```bash
export ASSESSMENT_BASE_URL="https://dev.app.thehigher.net"
export ASSESSMENT_ADMIN_EMAIL="tu-cuenta-admin"
export ASSESSMENT_ADMIN_PASSWORD="tu-clave"
export ASSESSMENT_QUESTION_LIMIT="1"
```

Los scripts anteriores contenían credenciales en el código. Si alguna era real
y el repositorio se compartió, rótala: eliminarla de los archivos actuales no
la elimina del historial de Git.

Variables disponibles por flujo:

| Flujo | Variables |
| --- | --- |
| `admin` | `ASSESSMENT_ADMIN_EMAIL`, `ASSESSMENT_ADMIN_PASSWORD` |
| `client` | `ASSESSMENT_CLIENT_EMAIL`, `ASSESSMENT_CLIENT_PASSWORD` |
| `client_random` | `ASSESSMENT_CLIENT_RANDOM_EMAIL`, `ASSESSMENT_CLIENT_RANDOM_PASSWORD` |
| `employee` | `ASSESSMENT_EMPLOYEE_EMAIL`, `ASSESSMENT_EMPLOYEE_PASSWORD` |
| `candidate` | `ASSESSMENT_CANDIDATE_EMAIL`, `ASSESSMENT_CANDIDATE_PASSWORD` |
| `candidate_loop` | `ASSESSMENT_CANDIDATE_LOOP_EMAIL`, `ASSESSMENT_CANDIDATE_LOOP_PASSWORD` |

`ASSESSMENT_BASE_URL` apunta por defecto al entorno de desarrollo mostrado
arriba. Cámbialo solo por un entorno en el que tengas autorización para ejecutar
estas pruebas. `ASSESSMENT_QUESTION_LIMIT` controla cuántas preguntas responde
cada flujo y vale `1` por defecto; usa un valor mayor para un recorrido más
largo. El límite máximo es 300.

Las respuestas opcionales se cargan desde `respuestas_assessment.txt` en la
raíz. Puedes cambiar la ubicación con `ASSESSMENT_ANSWERS_FILE`. Si una
pregunta no tiene respuesta configurada, se selecciona una opción aleatoria.

## Ejecución

Ejecuta todas las pruebas configuradas:

```bash
pytest
```

Ejecuta un solo flujo (por ejemplo, admin):

```bash
pytest -m integration -k admin
```

Los flujos sin sus dos variables de credenciales se omiten. Para ejecutar
únicamente pruebas locales de lectura de respuestas, sin abrir Chrome:

```bash
pytest -m "not integration"
```

Chrome se abre en una ventana normal y se cierra al terminar cada prueba. Las
pruebas interactúan con un assessment real de la cuenta configurada; empieza
con el límite de una pregunta y confirma que el entorno y la cuenta sean los
correctos antes de aumentar el límite.
