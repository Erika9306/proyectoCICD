# API Tiempo IA — Automatización CI/CD, Control de Errores y Rollback

Este proyecto muestra cómo automatizar el ciclo de vida completo de una pequeña API de IA desarrollada con **FastAPI**, empaquetada con **Docker** y gestionada mediante **GitHub Actions** y **GitHub Container Registry (GHCR)**.

El objetivo principal es garantizar que **ningún cambio con errores llegue a producción**, que cada versión desplegada sea inmutable y trazable, y que ante un fallo oculto en producción sea posible **detectarlo y volver atrás (rollback)** de forma segura sin reconstruir código.

---

## ¿Cómo funciona el flujo de trabajo? (Dinámica paso a paso)

El sistema divide el ciclo de entrega en cuatro fases automáticas y controladas:

### 1. Validación automática antes de integrar cambios (`ci-pr.yml`)
Cada vez que se abre una *Pull Request* hacia la rama principal (`master`), se lanzan dos comprobaciones obligatorias en paralelo:
* **Tests unitarios con dobles (`tests-unitarios`):** Ejecuta `pytest` simulando el proveedor de IA para comprobar que la API responde bien ante peticiones válidas (`200`), rechaza datos absurdos (`422`) y gestiona caídas del modelo (`504`) sin inventar respuestas ni gastar saldo de API.
* **Prueba de contenedor (`probar-imagen`):** Construye la imagen Docker, la arranca y ejecuta `scripts/smoke.sh` para verificar que el servicio responde en red como lo haría un usuario real.

> **Regla de bloqueo:** La rama `master` está protegida mediante un *Branch Ruleset*. Si cualquiera de estos dos checks falla, GitHub **bloquea automáticamente el botón de Merge**.

### 2. Construcción, Staging y Despliegue controlado (`entrega-main.yml`)
Cuando una *Pull Request* supera las pruebas y se fusiona en `master`:
1. **Artefacto inmutable:** Se construye la imagen Docker y se sube a **GHCR** identificada por su huella criptográfica única (**`sha256` digest**).
2. **Validación en Staging:** Se arranca ese *digest* exacto en un entorno previo y se vuelve a pasar `smoke.sh`.
3. **Aprobación manual para Producción:** El flujo se detiene en el entorno `produccion` esperando revisión humana. Al aprobarse, promociona ese mismo *digest* a la etiqueta `:produccion` y crea una **Release** en GitHub con su huella registrada.

### 3. Vigilancia continua en producción (`vigilancia.yml`)
Una vez desplegada la API, un workflow programado (y ejecutable manualmente) lanza peticiones sintéticas periódicas contra `:produccion` probando distintas ciudades para detectar fallos que hayan podido escapar a los tests iniciales.

### 4. Vuelta atrás rápida sin recompilar (`rollback.yml`)
Si la vigilancia detecta un problema en producción, este workflow permite indicar el **`sha256` digest** de una versión anterior sana. El sistema verifica primero esa imagen antigua con `smoke.sh` y vuelve a apuntar la etiqueta `:produccion` hacia ella en segundos.

---

## Estructura del proyecto

```text
├── .github/workflows/
│   ├── ci-pr.yml          # Ejecuta tests y smoke test en cada Pull Request
│   ├── entrega-main.yml   # Publica imagen en GHCR, prueba Staging y despliega con aprobación
│   ├── vigilancia.yml     # Lanza peticiones sintéticas periódicas contra producción
│   └── rollback.yml       # Restaura una versión anterior mediante su digest sha256
├── app/
│   └── main.py            # Código de la API FastAPI (/health, /ciudades, /consejo-tiempo)
├── scripts/
│   └── smoke.sh           # Script de verificación post-despliegue (salud, versión, 200 y 422)
├── tests/
│   └── test_api.py        # Batería de pruebas automáticas con dobles de IA
├── img/                   # Capturas de evidencia del funcionamiento del pipeline
├── Dockerfile             # Definición del contenedor ligero y seguro (usuario sin privilegios)
└── requirements.txt       # Dependencias del proyecto
```

---

## Evidencias del ciclo completo

### 1. Bloqueo de cambios con errores antes del despliegue
Se abrió una *Pull Request* con un cambio que ocultaba los errores del proveedor devolviendo una respuesta inventada. El pipeline ejecutó los tests, detectó el incumplimiento y **bloqueó el botón de Merge** automáticamente:

![PR bloqueada por fallo en tests](img/fallo.png)

### 2. Detalle del error capturado por los tests automáticos
En los registros de `pytest` se observa cómo la prueba `test_fallo_proveedor_devuelve_504_sin_inventar` falla y detiene la integración con código de salida `1`:

![Detalle del error en pytest](img/fallo1.png)

### 3. Construcción, Staging y Despliegue aprobado en Producción
Tras corregir el código y pasar todas las validaciones en verde, el pipeline publicó la imagen inmutable, verificó *Staging* y completó el despliegue a *Producción* tras la aprobación manual:

![Despliegue completo en verde](img/aprobado.png)

### 4. Detección de fallo en producción y recuperación mediante Rollback
Se desplegó una segunda versión con un fallo oculto en tiempo de ejecución. Al lanzar la vigilancia (`#1`), el sistema detectó el error y marcó el estado en **rojo**. Tras ejecutar el workflow de **Rollback** apuntando al `sha256` de la versión anterior sana, una nueva ejecución de vigilancia (`#2`) confirmó la recuperación en **verde**:

![Vigilancia detectando fallo y recuperando tras rollback](img/bug_antes_despues.png)

---
