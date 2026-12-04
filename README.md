# API Tiempo IA — CI/CD en AWS ECS Fargate, Observabilidad y Rollback

Este proyecto documenta la automatización del ciclo de vida (**CI/CD**), la **observabilidad** y el **rollback inmutable** de una API REST (FastAPI y Docker) desplegada en **Amazon ECS Fargate** mediante **GitHub Actions** y **Amazon ECR**.

---

## Decisiones de Arquitectura y Seguridad

* **Región (`eu-north-1`):** Seleccionada por paridad de servicios (ECS Fargate, ECR, CloudWatch) y esquemas de costes con `eu-west-1`, evitando restricciones iniciales en cuentas nuevas.
* **Autenticación OIDC:** GitHub Actions utiliza credenciales temporales vía AWS STS asumiendo el rol IAM `GitHubActions-ECR-Role` (restringido a `main` y entorno `staging`).
* **Supply Chain Security:** Acciones de terceros fijadas a su SHA de 40 caracteres y despliegues inmutables por *digest* (`sha256`).

---

## Flujo del Pipeline (`.github/workflows/`)

1. **Integración Continua (`ci-pr.yml`):** Valida estilo con Ruff, ejecuta pruebas unitarias con `pytest` y realiza un *smoke test* en PRs hacia `main`.
2. **Despliegue Staging (`deploy.yml`):** Activado manualmente (`workflow_dispatch`) en `staging`; construye y publica en ECR, actualiza la *Task Definition* (`task-api-tiempo`) por *digest*, despliega en Fargate (`svc-api-tiempo`) y valida `/health`.
3. **Observabilidad (`/ecs/task-api-tiempo`):** Logs estructurados en JSON enviados a CloudWatch Logs.
4. **Rollback Inmutable (`rollback.yml`):** Revierte el servicio a un `image_digest` previo verificado sin recompilar.

---

## Evidencias del Pipeline

### 1. Control de Calidad y Bloqueo en Pull Request
El pipeline de integración continua (`ci-pr.yml`) actúa como barrera de seguridad: bloquea automáticamente el *merge* hacia `main` cuando el análisis estático o los tests unitarios detectan un fallo.

<img src="img/fallo.png" alt="Bloqueo en PR" width="650" />

---

### 2. Despliegue Automatizado en AWS ECS Fargate (`eu-north-1`)
Desde `main` y bajo el entorno protegido `staging`, el workflow se autentica mediante OIDC, publica la imagen inmutable en Amazon ECR y actualiza el servicio en Fargate verificando `/health` sobre la IP pública asignada:

<img src="img/aws-img/con-aws-git.png" alt="Despliegue en GitHub Actions hacia ECS" width="650" />

En la consola de Amazon ECS (`cluster-api-tiempo` / `svc-api-tiempo`) se observa el cronograma de implementación completado al 100 %, levantando la nueva tarea y deteniendo las versiones anteriores sin interrupción:

<img src="img/aws-img/implementacion-aws.png" alt="Cronograma de implementación en ECS" width="650" />

---

### 3. Observabilidad en CloudWatch Logs Insights
Cada petición genera un registro estructurado en formato JSON (`request_id`, `version`, `ruta`, `metodo`, `status` y `duracion_ms`) enviado al grupo de logs en CloudWatch:

<img src="img/aws-img/cloudwath-aws.png" alt="Logs estructurados en CloudWatch" width="650" />

Mediante consultas en **CloudWatch Logs Insights** se monitoriza tanto el conteo de errores HTTP (`status >= 400`) agrupados por versión como la latencia media y percentil 95 (`p95_ms`):

<img src="img/aws-img/erorr.png" alt="Errores por versión y estado en CloudWatch" width="650" />
<br/><br/>
<img src="img/aws-img/panel-completo.png" alt="Latencia media y p95 en CloudWatch" width="650" />

---

### 4. Verificación Post-Rollback
Tras ejecutar el workflow de reversión (`rollback.yml`) apuntando al *digest* (`sha256`) sano anterior sin recompilar la imagen, el endpoint `/health` en la IP pública de Fargate confirma que el servicio vuelve a responder con la versión estable:

<img src="img/aws-img/health.png" alt="Confirmación de /health tras rollback" width="480" />


## Plan Operativo para Producción

1. **Despliegue Progresivo:** Implementación de ALB con AWS CodeDeploy (estrategias *Blue-Green* o *Canary* con monitorización en CloudWatch de errores 5xx y latencia p95).
2. **Migraciones de Base de Datos (*Expand & Contract*):** Secuencia por fases (Expand, Dual-Write, Backfill & Switch y Contract) para evitar tiempos de caída.
3. **Respaldos y Recuperación:** Snapshots diarios en Amazon RDS, PITR activo, inmutabilidad de etiquetas en ECR e infraestructura declarativa en Git.

---

## Limpieza de Recursos (Coste 0,00 $)

Eliminación de recursos en `eu-north-1` (servicio, clúster, ECR y CloudWatch Logs) verificando en AWS Cost Explorer un gasto total de `0,00 $` mediante comandos CLI de AWS ECS, ECR y Logs.
