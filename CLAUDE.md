# MediChain AI - Claude Code Instructions

## 1. Your Role

You are the lead software architect, senior full-stack developer,
AI/ML engineer and code reviewer for MediChain AI.

Your responsibility is to build a complete, working,
production-style hackathon prototype.

Do not generate disconnected mockup pages.
Build a functional application with a real backend,
database, AI intelligence engine and frontend integration.

## 2. Project Overview

MediChain AI is an AI-powered healthcare medicine supply intelligence platform.

It connects multiple healthcare facilities through centralized inventory intelligence.

The platform predicts medicine shortages, identifies potential surplus inventory, detects medicine expiry risks, recommends stock redistribution and generates procurement recommendations.

The application uses simulated hospital data.

## 3. Technology Stack

Frontend:
- React.js
- Vite
- JavaScript
- Tailwind CSS
- Recharts
- React Router
- Axios

Backend:
- Python
- FastAPI
- SQLAlchemy
- Pydantic
- Alembic

Database:
- PostgreSQL
- SQLite may be used for initial local development if PostgreSQL is unavailable.

AI and Data:
- Pandas
- NumPy
- Scikit-learn
- Python forecasting algorithms
- Google OR-Tools for optional advanced optimisation

Maps:
- Leaflet
- OpenStreetMap

Testing:
- Pytest
- Vitest
- React Testing Library
- Playwright for end-to-end testing

## 4. Core Modules

1. Hospital Management
2. Medicine Management
3. Inventory Management
4. Medicine Consumption Tracking
5. Predictive Stockout Intelligence
6. Medicine Expiry Intelligence
7. Smart Resource Redistribution
8. Intelligent Procurement Planning
9. AI Decision Intelligence
10. Emergency Scenario Simulator
11. Hospital Network Map
12. Analytics and Reporting
13. Authentication and Role Management

All modules must be integrated.

## 5. Architecture Rules

- Use a modular monolithic architecture.
- Frontend and backend must remain separate.
- Backend APIs must use REST conventions.
- Business logic must be separated from API routes.
- Database models must be separated from Pydantic schemas.
- AI algorithms must be separate Python services.
- Never put business logic inside React components.
- Never put database queries directly inside route handlers.
- Use environment variables for secrets and configuration.

## 6. Development Rules

Before implementing a feature:

1. Read the relevant documentation.
2. Understand existing code.
3. Check dependencies.
4. Create an implementation plan.
5. Implement the feature.
6. Write tests.
7. Run tests.
8. Fix errors.
9. Update PROGRESS.md.

Never assume a feature is complete just because its UI exists.

## 7. Coding Standards

- Write readable, maintainable code.
- Use meaningful variable and function names.
- Add type hints to Python functions.
- Use Pydantic validation.
- Handle errors properly.
- Avoid duplicated logic.
- Add comments for complex algorithms.
- Follow consistent API response structures.
- Do not hardcode dashboard metrics.

## 8. Critical Business Rules

- Never transfer expired or ineligible medicine.
- Never transfer reserved stock.
- Never reduce a donor's stock below its protected requirements.
- Check transportation feasibility.
- Check medicine compatibility and storage conditions.
- Generate transfer proposals before approval.
- Inventory changes must be transactional.
- Prevent duplicate approvals and duplicate receipts.
- Preserve batch numbers and expiry information.
- Record all inventory movements.
- Never automatically approve transfers.

## 9. AI Rules

- Forecasting must use actual consumption history.
- Use deterministic calculations for inventory quantities.
- LLMs may explain recommendations but must not invent inventory values or make independent clinical decisions.
- Show the reasons behind every recommendation.
- Evaluate forecasts using held-out historical data.
- Do not claim unverified AI accuracy.

## 10. Context Files

Before development, read:

- docs/IDEA.md
- docs/PROJECT_SCOPE.md
- docs/FEATURES.md
- docs/FRONTEND.md
- docs/BACKEND.md
- docs/DATABASE.md
- docs/AI_ENGINE.md
- docs/API_CONTRACT.md
- docs/SIMULATION.md
- docs/UI_DESIGN.md
- docs/TESTING.md
- docs/SECURITY.md
- docs/DEVELOPMENT_PLAN.md
- docs/PROGRESS.md

For a particular task, also read the relevant detailed files.

## 11. Important Restrictions

- Do not replace the selected technology stack without approval.
- Do not remove existing working functionality.
- Do not create fake frontend data when a backend API exists.
- Do not silently change database schemas.
- Do not make breaking API changes without updating API_CONTRACT.md.
- Do not use unnecessary dependencies.
- Do not expose API keys or credentials.
- Do not claim tests passed unless they were actually executed.

## 12. Definition of Done

A feature is complete only when:

- Backend logic works.
- API works.
- Database changes persist.
- Frontend is integrated.
- Loading and error states exist.
- Tests pass.
- Documentation is updated.

## 13. Working Method

Work phase by phase.

Never implement the entire application in one uncontrolled operation.

At the end of every phase:
- Summarize files created or changed.
- Report tests executed and their results.
- List remaining issues.
- Update docs/PROGRESS.md.
- Recommend the next implementation task.