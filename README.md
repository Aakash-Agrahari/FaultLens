# FaultLens

**FaultLens** is an AI-powered incident detection, investigation, and remediation platform that helps engineering teams identify application failures, understand their root causes, and resolve issues faster.

FaultLens aims to provide a unified observability and incident management experience across applications, services, and infrastructure, regardless of the programming language or technology stack.

## Key Features

- **Application Monitoring:** Connect applications and services using OpenTelemetry to collect telemetry data, including logs, metrics, and distributed traces.
- **Incident Detection:** Identify application errors, anomalies, and abnormal system behavior.
- **Log Analysis:** Ingest, explore, and analyze application logs to understand failures and performance issues.
- **AI-Powered Investigation:** Use AI agents to correlate available evidence, investigate incidents, and identify probable root causes.
- **Intelligent Remediation:** Generate remediation recommendations and coordinate actions through human approval.
- **Investigation History:** Maintain investigation records, approval decisions, and remediation audit trails.
- **Multi-Provider AI Support:** Integrate multiple LLM providers with model discovery and fallback capabilities.

## Technology Stack

| Component | Technologies |
|---|---|
| Backend | Python, FastAPI, SQLAlchemy, PostgreSQL |
| Frontend | React, TypeScript, Vite, Tailwind CSS, shadcn/ui |
| AI & Orchestration | LangGraph, Multiple LLM Providers |
| Observability | OpenTelemetry |

## How It Works

1. **Connect:** Instrument applications and services with OpenTelemetry and configure telemetry collection.
2. **Collect:** Receive application telemetry, including logs, metrics, and traces.
3. **Detect:** Identify errors, anomalies, and potential incidents from collected signals.
4. **Investigate:** Use AI-powered workflows to analyze evidence and determine probable root causes.
5. **Resolve:** Review recommended remediation actions, approve execution, and verify recovery.

## Project Status

FaultLens is currently under active development, with a focus on building a scalable, language-independent platform for automated observability, intelligent incident investigation, and controlled remediation.