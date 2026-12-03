# API Tiempo IA — CI/CD en AWS ECS Fargate, Observabilidad y Rollback

Este proyecto documenta la automatización completa del ciclo de vida de una API desarrollada con **FastAPI**, empaquetada en **Docker** y desplegada en **Amazon ECS Fargate** mediante **GitHub Actions** y **Amazon ECR**, utilizando autenticación federada **OIDC** sin claves estáticas y acciones fijadas por commit SHA.

---

## Arquitectura y Flujo del Pipeline

* **Integración Continua (`ci-pr.yml`):** Ejecuta análisis estático con **Ruff** y pruebas unitarias con **pytest** en Pull Requests.
* **Despliegue Staging (`deploy.yml`):** Despliegue controlado con `workflow_dispatch` en `main` hacia ECS Fargate autenticándose vía OIDC y publicando imágenes inmutables en ECR.
* **Observabilidad (`/ecs/api-tiempo-ia`):** Registro de métricas estructuradas en JSON (`request_id`, `version`, `status`, `duracion_ms`) para su consulta en CloudWatch Logs Insights.
* **Rollback inmutable (`rollback.yml`):** Reversión manual o automatizada apuntando a un *digest* anterior en ECR sin necesidad de reconstruir la imagen.

---

## Evidencias del Pipeline y Plan Operativo

Las evidencias gráficas del proceso (bloqueo en PR, despliegue en ECS, logs en CloudWatch y validación de rollback en `/health`) se encuentran documentadas en la carpeta `img/`.

Asimismo, el proyecto incluye lineamientos para:
1. **Despliegue progresivo (Canary / Blue-Green):** Uso de Application Load Balancer y CodeDeploy para transiciones graduales del tráfico.
2. **Migraciones de datos (*Expand & Contract*):** Estrategia segura para la evolución de esquemas en Amazon RDS sin tiempo de caída.
3. **Copias de seguridad y recuperación:** Automatización de snapshots, PITR e inmutabilidad de imágenes en ECR.

---

## Limpieza de Recursos en AWS (Coste 0 €)

Para eliminar todos los recursos generados en `eu-north-1` y evitar cargos en tu cuenta, ejecuta en AWS CloudShell:

```bash
aws ecs update-service --cluster cluster-api-tiempo --service svc-api-tiempo --desired-count 0 --region eu-north-1
aws ecs delete-service --cluster cluster-api-tiempo --service svc-api-tiempo --force --region eu-north-1
aws ecs delete-cluster --cluster cluster-api-tiempo --region eu-north-1
aws ecr delete-repository --repository-name api-tiempo --force --region eu-north-1
aws ecr delete-repository --repository-name api-tiempo-ia --force --region eu-north-1
aws logs delete-log-group --log-group-name /ecs/api-tiempo-ia --region eu-north-1
```
