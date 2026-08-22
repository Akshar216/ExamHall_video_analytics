# 🛡️ ExamShield AI — Offline Exam Hall Video Analytics Platform
### Production Django REST API Backend for Computer-Vision CCTV Surveillance

[![Django](https://img.shields.io/badge/Django-5.2+-092e20?style=for-the-badge&logo=django&logoColor=white)](https://www.djangoproject.com/)
[![Django REST Framework](https://img.shields.io/badge/DRF-3.15+-red?style=for-the-badge)](https://www.django-rest-framework.org/)
[![PostgreSQL](https://img.shields.io/badge/PostgreSQL-16-316192?style=for-the-badge&logo=postgresql&logoColor=white)](https://www.postgresql.org/)
[![Docker](https://img.shields.io/badge/Docker-Compose-2496ED?style=for-the-badge&logo=docker&logoColor=white)](https://www.docker.com/)
[![Swagger](https://img.shields.io/badge/OpenAPI-3.0_Swagger-85EA2D?style=for-the-badge&logo=swagger&logoColor=black)](https://swagger.io/)
[![Status](https://img.shields.io/badge/Status-Hackathon--Ready-brightgreen?style=for-the-badge)]()

---

## 📌 1. Project Overview

**ExamShield AI** is an **offline-first AI video intelligence platform** designed for examination halls, university assessment centers, and standardized test institutions. It ingests recorded CCTV footage, runs local computer-vision pipelines (simulating/interfacing with **RF-DETR** for object detection and **SAM2** for spatio-temporal tracking), detects examination irregularities, calculates multi-factor risk scores, isolates evidence video clips, compiles spatial heatmaps, and generates audit-ready PDF/JSON incident reports.

### 🔒 Strictly Offline by Design
* **Zero Cloud Dependency**: Operates 100% offline without AWS, Firebase, Supabase, Cloudinary, OpenAI, or external CDNs.
* **Local Storage & Edge Compute**: CCTV footage, evidence clips, training datasets, and generated PDF reports reside strictly on the offline host filesystem.
* **On-Premise Database & Worker**: Runs locally via PostgreSQL and Celery/Redis (with automatic fallback to background threads if broker is absent).

---

## 🏛️ 2. Architecture & Data Flow

```
+-------------------------------------------------------------------------------+
|                             Frontend Dashboard / UI                           |
+---------------------------------------+---------------------------------------+
                                        | (REST APIs with JWT Bearer Token)
                                        v
+-------------------------------------------------------------------------------+
|                           Django REST API Backend                             |
|                                                                               |
|  +--------------------+  +----------------------+  +-----------------------+  |
|  |   apps.accounts    |  |     apps.videos      |  |    apps.processing    |  |
|  | (RBAC, JWT, Users) |  | (Halls, Cams, Videos)|  | (Job Pipeline Runner) |  |
|  +--------------------+  +----------------------+  +-----------------------+  |
|  +--------------------+  +----------------------+  +-----------------------+  |
|  |  apps.detections   |  |    apps.incidents    |  |     apps.evidence     |  |
|  | (BBoxes, Tracking) |  | (Status, Risk Score) |  | (FFmpeg Clip Slicing) |  |
|  +--------------------+  +----------------------+  +-----------------------+  |
|  +--------------------+  +----------------------+  +-----------------------+  |
|  |    apps.reports    |  |    apps.datasets     |  |    apps.dashboard     |  |
|  | (ReportLab PDF/JSON|  | (COCO/YOLO Benchmarks|  | (Timeline & Heatmaps) |  |
|  +--------------------+  +----------------------+  +-----------------------+  |
+---------------------------------------+---------------------------------------+
                                        |
                 +----------------------+----------------------+
                 |                                             |
                 v                                             v
+----------------------------------+        +-----------------------------------+
|         Services Layer           |        |        Local Data & Storage       |
|                                  |        |                                   |
| • AI Engine Adapter (Base/Mock/  |        | • PostgreSQL / SQLite DB          |
|   Http for RF-DETR + SAM2)       |        | • Local Video Filesystem Storage  |
| • Risk Scoring Service (0-100)   |        | • Evidence Clips Archive          |
| • Evidence Slicing (FFmpeg)      |        | • Official PDF Reports Directory  |
| • ReportLab Report Generator     |        | • Benchmark Datasets Archive      |
| • Video Metadata Probe           |        +-----------------------------------+
+----------------------------------+
```

---

## ⚙️ 3. Technology Stack

* **Language**: Python 3.12 / 3.14
* **Web Framework**: Django 5.2+ & Django REST Framework 3.15+
* **Authentication**: JWT via `djangorestframework-simplejwt`
* **Database**: PostgreSQL 16 (Local) / SQLite (Standalone dev/tests)
* **Background Processing**: Celery 5.4+ with Redis 7 & Daemon Thread Fallback
* **Documentation**: OpenAPI 3.0 via `drf-spectacular` & Swagger UI
* **PDF Report Generation**: ReportLab 4.2+
* **Containerization**: Docker & Docker Compose
* **Testing**: Pytest & `pytest-django`

---

## 📂 4. Project Directory Structure

```
HACKATHON DEXIT/
├── manage.py                       # Django CLI manager
├── requirements.txt                # Python package manifest
├── .env.example                    # Template environment variables
├── .env                            # Local active environment configuration
├── Dockerfile                      # Multi-stage production container
├── docker-compose.yml              # Local offline stack (Web + DB + Redis + Worker)
├── pytest.ini                      # Pytest runner configuration
├── README.md                       # Platform documentation
│
├── config/                         # Root Django configuration
│   ├── settings/
│   │   ├── __init__.py
│   │   ├── base.py                 # Core settings, JWT, REST, OpenAPI, CORS
│   │   ├── development.py          # Local standalone & dev configuration
│   │   └── production.py           # Docker & Postgres production configuration
│   ├── celery.py                   # Celery application initialization
│   ├── urls.py                     # Master URL routing & Swagger endpoints
│   ├── wsgi.py                     # WSGI entrypoint
│   └── asgi.py                     # ASGI entrypoint
│
├── apps/                           # Pluggable modular applications
│   ├── core/                       # Response renderers, error handling, base models, demo seed
│   ├── accounts/                   # Custom User, JWT token views, role permissions
│   ├── videos/                     # ExamHall, Camera, Video models, validation, uploads
│   ├── processing/                 # ProcessingJob lifecycle, pipeline orchestrator
│   ├── detections/                 # Frame detections, bounding boxes, tracking IDs
│   ├── incidents/                  # Irregularity incidents, statuses, review actions
│   ├── evidence/                   # EvidenceClip management, video download
│   ├── reports/                    # IncidentReport model, generation & downloads
│   ├── datasets/                   # AI benchmark dataset management & versioning
│   └── dashboard/                  # KPI summary, analytics, timeline & spatial heatmap APIs
│
├── services/                       # Business logic & AI Engine integration layer
│   ├── ai_engine/                  # BaseAdapter, MockAIEngine (RF-DETR/SAM2), HttpAdapter
│   ├── risk_scoring/               # Multi-factor algorithmic risk scoring engine (0-100)
│   ├── evidence/                   # Video trimming & evidence clip extraction
│   ├── report_generation/          # ReportLab PDF & JSON audit document compilation
│   └── video_processing/           # Video metadata & resolution probe
│
├── media/                          # Local offline filesystem storage
│   ├── videos/                     # Uploaded raw CCTV recordings
│   ├── evidence_clips/             # Extracted incident evidence snippets
│   ├── reports/                    # Generated PDF/JSON audit reports
│   └── datasets/                   # Ground-truth AI dataset archives
│
└── tests/                          # Comprehensive Pytest automated test suite
    ├── conftest.py                 # Test fixtures, mock clients & auth tokens
    ├── test_accounts.py            # Authentication, registration, roles
    ├── test_videos.py              # Uploads, validation, CRUD
    ├── test_processing.py          # AI job pipeline runner, cancel, retry
    ├── test_risk_scoring.py        # Algorithmic risk formulas and boundaries
    ├── test_incidents.py           # Incidents, confirm/dismiss workflow
    ├── test_dashboard_analytics.py # KPI stats, timeline, heatmap data
    ├── test_reports.py             # PDF/JSON report generation & download
    └── test_datasets.py            # Benchmark dataset uploads & retrieval
```

---

## 🚀 5. Quick Start Guide

### Option A: Standalone Local Mode (Immediate Hackathon Dev)

1. **Activate Environment & Install Dependencies**:
   ```powershell
   pip install -r requirements.txt
   ```

2. **Apply Database Migrations**:
   ```powershell
   python manage.py makemigrations
   python manage.py migrate
   ```

3. **Seed Realistic Hackathon Demo Data**:
   ```powershell
   python manage.py seed_demo
   ```

4. **Start the Development Server**:
   ```powershell
   python manage.py runserver 0.0.0.0:8000
   ```

5. **Access the APIs**:
   * **Swagger UI API Documentation**: `http://localhost:8000/api/docs/`
   * **ReDoc API Documentation**: `http://localhost:8000/api/redoc/`
   * **Django Admin Panel**: `http://localhost:8000/admin/`

---

### Option B: Full Offline Docker Compose Stack (Production Ready)

Start all services (Django + PostgreSQL 16 + Redis 7 + Celery Worker) with one command:
```bash
docker compose up --build
```

---

## 🔑 6. Demo User Credentials

The `seed_demo` command automatically configures standard roles:

| Role | Email | Password | Permissions |
| :--- | :--- | :--- | :--- |
| **Administrator** | `admin@examshield.local` | `Admin@123` | Full access: user management, dataset registry, deletions, audit logs |
| **Investigator** | `investigator@examshield.local` | `Investigator@123` | Confirm/dismiss incidents, generate official PDF reports, inspect evidence |
| **CCTV Operator** | `operator@examshield.local` | `Operator@123` | Upload videos, trigger AI processing, monitor live job status |

---

## 📡 7. REST API Endpoints Overview

All API responses follow a unified envelope format:
```json
{
  "success": true,
  "data": { ... },
  "message": "Operation successful"
}
```

### 🔐 Authentication (`/api/auth/`)
* `POST /api/auth/login/` — Authenticate and obtain JWT access + refresh tokens.
* `POST /api/auth/refresh/` — Refresh access token.
* `POST /api/auth/register/` — Register new operator or investigator.
* `GET  /api/auth/me/` — Retrieve authenticated user profile.
* `POST /api/auth/change-password/` — Change account password securely.
* `GET  /api/auth/users/` — List all users (*Admin only*).

### 📹 Video Management (`/api/videos/`)
* `GET    /api/videos/` — List all videos (filterable by status, hall, camera, date).
* `POST   /api/videos/` — Upload CCTV video footage with metadata.
* `GET    /api/videos/{id}/` — Get detailed video specs and processing status.
* `GET    /api/videos/{id}/metadata/` — Get probed video FPS, duration, and resolution.
* `DELETE /api/videos/{id}/` — Delete video and purge offline disk storage.
* `POST   /api/videos/{id}/process/` — **Trigger AI Video Intelligence Analysis Pipeline**.
* `GET    /api/videos/halls/` — List & manage examination halls.
* `GET    /api/videos/cameras/` — List & manage CCTV cameras.

### ⚙️ Video Processing Jobs (`/api/jobs/`)
* `GET  /api/jobs/` — List all background processing jobs.
* `GET  /api/jobs/{id}/` — Check real-time progress percentage (0-100%) and telemetry.
* `POST /api/jobs/{id}/cancel/` — Cancel active or queued job.
* `POST /api/jobs/{id}/retry/` — Retry a failed or cancelled processing job.
* `GET  /api/jobs/{id}/logs/` — Retrieve timestamped inference debug logs.

### 🎯 AI Detections (`/api/detections/`)
* `GET /api/detections/` — List frame detections with bounding boxes (`x, y, w, h`), confidence, tracking IDs.
* `GET /api/detections/{id}/` — Get specific detection details.

### 🚨 Incident Management (`/api/incidents/`)
* `GET  /api/incidents/` — Filter incidents by severity, risk score, type, hall, status.
* `GET  /api/incidents/{id}/` — View incident with risk score breakdown and evidence clip link.
* `POST /api/incidents/{id}/confirm/` — **Confirm violation** with investigator notes.
* `POST /api/incidents/{id}/dismiss/` — **Dismiss violation** (false positive).
* `POST /api/incidents/{id}/resolve/` — Mark as resolved after disciplinary action.
* `POST /api/incidents/{id}/generate-evidence/` — Extract on-demand MP4 evidence clip.

### 🎬 Evidence Clips (`/api/evidence/`)
* `GET /api/evidence/` — List all evidentiary video excerpts.
* `GET /api/evidence/{id}/` — Retrieve evidence metadata.
* `GET /api/evidence/{id}/download/` — Stream/download raw evidence MP4 file.

### 📊 Dashboard & Searchable Analytics (`/api/`)
* `GET /api/dashboard/summary/` — Executive KPI cards (total videos, incidents by severity/type, avg risk).
* `GET /api/dashboard/analytics/` — Hall-wise risk rankings, camera frequencies, time-series trends.
* `GET /api/timeline/` — **Chronological event timeline** (`09:15:20 — Mobile Phone Detected`).
* `GET /api/heatmap/` — **Spatial 2D heatmap aggregation** with intensity coordinates (`x, y, intensity`).

### 📑 Official Reports (`/api/reports/`)
* `POST /api/reports/generate/` — Compile official **PDF** or **JSON** incident audit report.
* `GET  /api/reports/` — List generated reports.
* `GET  /api/reports/{id}/` — Get report metadata and metrics.
* `GET  /api/reports/{id}/download/` — **Download official ReportLab PDF audit document**.

### 🗄️ Dataset Management (`/api/datasets/`)
* `GET    /api/datasets/` — List benchmark/training datasets.
* `POST   /api/datasets/` — Upload new dataset archive with COCO/YOLO annotations.
* `GET    /api/datasets/{id}/download/` — Download offline dataset archive.

---

## 🧠 8. AI Video Intelligence Adapter (RF-DETR + SAM2)

The AI layer is completely decoupled from Django views using the **Adapter Pattern** (`services.ai_engine`):

1. **`MockAIEngineAdapter` (Default Development Mode)**:
   * Simulates full RF-DETR object detection and SAM2 spatio-temporal tracking offline.
   * Generates realistic student seat matrices, phone concealment under desks, cheat slip passing, and peeking anomalies.
   * Provides real-time progressive callbacks (15%, 35%, 60%, 85%, 100%).

2. **`HttpAIEngineAdapter` (Production Computer-Vision Microservice)**:
   * Connects to a live external or local inference service running RF-DETR + SAM2 via REST/JSON.
   * Configured via environment variable: `AI_ENGINE_MODE=http` and `AI_ENGINE_URL=http://localhost:8001/api/v1/analyze`.

---

## 🧮 9. Algorithmic Risk Scoring Formula

Risk scores are calculated by `services.risk_scoring.RiskScoringService` on a scale of **0 to 100**:

$$\text{Risk} = \text{Sensitivity} \times \left[ \left(\frac{\text{BaseWeight}}{50} \times 22.5\right) + \left(\text{Confidence}^{1.2} \times 30.0\right) + \left(\min\left(\frac{\text{Duration}}{15.0}, 1.0\right) \times 25.0\right) + \left(\min\left(\frac{\text{DetectionCount}}{6.0}, 1.0\right) \times 22.5\right) \right]$$

### Severity Tiers:
* **0 – 24**: `LOW` (Brief inadvertent head glance)
* **25 – 49**: `MEDIUM` (Prolonged posture anomaly)
* **50 – 74**: `HIGH` (Suspicious interaction / paper exchange)
* **75 – 100**: `CRITICAL` (Confirmed mobile phone operation under desk)

---

## 🧪 10. Automated Test Suite

Run the full pytest suite covering authentication, video processing, AI adapter, risk scoring, timeline, heatmap, and report generation:

```powershell
pytest -v
```

---

## 🏆 11. Hackathon Demonstration Flow

1. **Login** as Operator (`operator@examshield.local` / `Operator@123`).
2. **Upload** CCTV footage (`POST /api/videos/`).
3. **Trigger AI Analysis** (`POST /api/videos/{id}/process/`).
4. **Monitor Progress** (`GET /api/jobs/{id}/`).
5. **View Dashboard KPIs** (`GET /api/dashboard/summary/`).
6. **Inspect Chronological Timeline** (`GET /api/timeline/?video_id=...`).
7. **View Exam Hall Heatmap** (`GET /api/heatmap/?video_id=...`).
8. **Investigator Review** (`POST /api/incidents/{id}/confirm/`).
9. **Inspect Video Evidence Clip** (`GET /api/evidence/{id}/download/`).
10. **Compile & Download Official Report** (`POST /api/reports/generate/` & `GET /api/reports/{id}/download/`).
