# MediChain AI - Development Plan

## Phase Overview

| Phase | Duration | Focus | Deliverable |
|-------|----------|-------|-------------|
| 0 | 1-2 days | Project Setup | Repos, CI/CD, Dev environment |
| 1 | 3-4 days | Core Foundation | Auth, Hospitals, Medicines, Database |
| 2 | 3-4 days | Inventory & Consumption | Batch tracking, Consumption recording |
| 3 | 4-5 days | AI Intelligence | Forecasting, Stockout, Expiry, Explanations |
| 4 | 3-4 days | Redistribution | Transfer workflow, Smart matching, Validation |
| 5 | 2-3 days | Procurement | Planning, EOQ, Supplier management |
| 6 | 2-3 days | Simulator | Scenario engine, Results visualization |
| 7 | 2-3 days | Network Map | Leaflet map, Real-time markers, Transfers |
| 8 | 2-3 days | Analytics & Reporting | Dashboard, Charts, Exports |
| 9 | 1-2 days | Polish & Testing | E2E tests, Bug fixes, Documentation |
| **Total** | **~25-33 days** | | **Complete MVP** |

---

## Phase 0: Project Setup (Days 1-2)

### Goals
- Initialize repositories with proper structure
- Set up CI/CD pipelines
- Configure development environments
- Establish code quality standards

### Tasks
- [ ] Create backend FastAPI project with structure
- [ ] Create frontend React+Vite project with structure
- [ ] Configure PostgreSQL (Docker) and SQLite fallback
- [ ] Set up Alembic for migrations
- [ ] Configure ESLint, Prettier, TypeScript (JSDoc)
- [ ] Configure Ruff, Black, MyPy for Python
- [ ] Set up GitHub Actions workflows (test, build, deploy)
- [ ] Configure pre-commit hooks
- [ ] Create `.env.example` files
- [ ] Document local setup in README

### Acceptance Criteria
- [ ] `docker-compose up` starts full stack
- [ ] `npm run dev` starts frontend with hot reload
- [ ] `uvicorn app.main:app --reload` starts backend
- [ ] CI passes on empty commit
- [ ] Code formatting/linting enforced

---

## Phase 1: Core Foundation (Days 3-6)

### Goals
- Authentication system with JWT
- Hospital management CRUD
- Medicine catalog management
- Database models and migrations

### Backend Tasks
- [ ] User model, authentication service
- [ ] JWT token generation/validation
- [ ] Password hashing (bcrypt)
- [ ] Role-based permission system
- [ ] Hospital model + CRUD API
- [ ] Medicine model + CRUD API
- [ ] Database migrations for all models
- [ ] Seed script for development data
- [ ] Unit tests for auth, hospitals, medicines
- [ ] Integration tests for API endpoints

### Frontend Tasks
- [ ] Auth context (login, logout, token management)
- [ ] Login page with form validation
- [ ] Protected routes wrapper
- [ ] Hospital list page (table with search/filter)
- [ ] Hospital create/edit modal/form
- [ ] Hospital detail page
- [ ] Medicine list page
- [ ] Medicine create/edit modal/form
- [ ] Navigation sidebar with role-based items
- [ ] Unit tests for auth hook, hospital components

### Acceptance Criteria
- [ ] Login/logout works with JWT
- [ ] Roles enforce correct permissions
- [ ] CRUD operations for hospitals/medicines
- [ ] Data persists in database
- [ ] API returns correct error codes
- [ ] Frontend shows loading/error states
- [ ] Tests pass (>80% coverage)

---

## Phase 2: Inventory & Consumption (Days 7-10)

### Goals
- Batch-level inventory tracking
- Stock movements (receipts, issues, adjustments)
- Consumption recording with history
- Reservations system

### Backend Tasks
- [ ] InventoryBatch model + CRUD
- [ ] StockMovement model (audit trail)
- [ ] Inventory service (get stock, adjust, reserve)
- [ ] Consumption model + CRUD
- [ ] Consumption service (record, summary, history)
- [ ] Reservation model + service
- [ ] Database transactions for stock changes
- [ ] FEFO batch selection logic
- [ ] API endpoints for inventory/consumption
- [ ] Integration tests

### Frontend Tasks
- [ ] Hospital inventory page (batch table with expandable rows)
- [ ] Inventory adjustment modal
- [ ] Consumption recording form
- [ ] Consumption history table
- [ ] Stock levels dashboard cards
- [ ] Batch expiry indicators
- [ ] Reservation UI
- [ ] Real-time stock updates (WebSocket)

### Acceptance Criteria
- [ ] Batch-level tracking with expiry
- [ ] All movements logged
- [ ] Consumption reduces available stock
- [ ] Reservations prevent double-allocation
- [ ] FEFO ordering works
- [ ] Transactions prevent partial updates
- [ ] Frontend reflects backend state

---

## Phase 3: AI Intelligence (Days 11-15)

### Goals
- Demand forecasting (multiple algorithms)
- Stockout prediction with risk scoring
- Expiry intelligence and FEFO
- Explainable AI recommendations

### Backend Tasks
- [ ] Forecasting algorithms (SMA, WMA, Holt-Winters, Ensemble)
- [ ] Forecasting service with model evaluation
- [ ] Stockout calculator (days of supply, probability)
- [ ] Risk scorer (0-100 with levels)
- [ ] Expiry analyzer (risk scoring, FEFO)
- [ ] Explanation generator (natural language)
- [ ] API endpoints for forecasting/expiry
- [ ] Model evaluation on historical data
- [ ] Unit tests for all algorithms
- [ ] Integration tests for API

### Frontend Tasks
- [ ] Forecasting page (chart: actual vs predicted)
- [ ] Stockout risk dashboard (color-coded cards)
- [ ] Risk meter component (gauge visualization)
- [ ] Expiry intelligence page
- [ ] FEFO consumption order display
- [ ] Explanation panel for each recommendation
- [ ] Model comparison view
- [ ] Confidence intervals on charts

### Acceptance Criteria
- [ ] Forecasts generated for multiple horizons
- [ ] Ensemble outperforms individual models
- [ ] Risk scores match clinical intuition
- [ ] Explanations are human-readable
- [ ] Model evaluation runs automatically
- [ ] Charts show confidence intervals
- [ ] All calculations deterministic

---

## Phase 4: Redistribution (Days 16-19)

### Goals
- Transfer proposal workflow
- Smart donor-recipient matching
- Business rule validation
- Approval/dispatch/receive flow

### Backend Tasks
- [ ] Transfer model + items + status workflow
- [ ] Redistribution service (matching, optimization)
- [ ] Donor eligibility (protected stock enforcement)
- [ ] Recipient need calculation
- [ ] Transfer validator (all business rules)
- [ ] Approval workflow (draft → pending → approved → dispatched → received)
- [ ] Dispatch/receive with batch tracking
- [ ] Partial receive handling
- [ ] Duplicate approval prevention
- [ ] API endpoints for full workflow
- [ ] Integration tests for all transitions

### Frontend Tasks
- [ ] Redistribution center (split view: recommendations | builder)
- [ ] Smart recommendation cards
- [ ] Transfer builder wizard (medicine → batches → review)
- [ ] Real-time validation feedback
- [ ] Transfer list with status filters
- [ ] Transfer detail with timeline
- [ ] Approve/reject/dispatch/receive actions
- [ ] Batch selection with FEFO ordering
- [ ] Transport time/cost calculator

### Acceptance Criteria
- [ ] Recommendations match example calculation
- [ ] All business rules enforced
- [ ] Workflow states transition correctly
- [ ] Partial receives tracked
- [ ] No duplicate approvals possible
- [ ] Batch numbers preserved
- [ ] Audit trail complete

---

## Phase 5: Procurement (Days 20-22)

### Goals
- AI-driven procurement planning
- Reorder point and EOQ calculations
- Supplier management
- Order consolidation

### Backend Tasks
- [ ] Procurement model + status workflow
- [ ] Procurement service (planning, optimization)
- [ ] Reorder point calculator
- [ ] EOQ calculator
- [ ] Supplier model + CRUD
- [ ] Order consolidation logic
- [   ] Budget constraint handling
- [ ] API endpoints
- [ ] Integration tests

### Frontend Tasks
- [ ] Procurement planning page
- [ ] AI-generated plan review
- [ ] Purchase order creation
- [ ] Supplier management
- [ ] Order tracking

### Acceptance Criteria
- [ ] Plans cover network demand
- [ ] EOQ and reorder points calculated
- [ ] Orders consolidated by supplier
- [ ] Budget constraints respected

---

## Phase 6: Emergency Simulator (Days 23-25)

### Goals
- Scenario configuration
- Isolated simulation engine
- Results visualization
- Actionable insights

### Backend Tasks
- [ ] Simulation model + config JSON
- [ ] Simulator service (initialization, daily step)
- [ ] Demand surge, supply disruption, facility outage types
- [ ] Combined scenarios
- [ ] Emergency response triggers
- [ ] Results aggregation
- [ ] API endpoints (create, run, results)
- [ ] Auto-cleanup job
- [ ] Integration tests

### Frontend Tasks
- [ ] Scenario builder form
- [ ] Running simulation progress
- [ ] Results dashboard (summary cards)
- [ ] Hospital comparison table
- [ ] Medicine impact heatmap
- [ ] Transfer network Sankey diagram
- [ ] Daily timeline charts
- [ ] Export results

### Acceptance Criteria
- [ ] Scenarios run in isolation
- [ ] Results match manual calculation
- [ ] Visualizations are interactive
- [ ] Cleanup works automatically

---

## Phase 7: Network Map (Days 26-28)

### Goals
- Interactive hospital network map
- Real-time status visualization
- Transfer route animation
- Distance matrix

### Backend Tasks
- [ ] Network map service (hospital geo data)
- [ ] Distance matrix calculation (OSRM or haversine)
- [ ] Transfer visualization data
- [ ] API endpoints

### Frontend Tasks
- [ ] Leaflet map component
- [ ] Hospital markers (clustered, color-coded)
- [ ] Transfer arcs (animated)
- [ ] Sidebar with filters/legend
- [ ] Popup with quick actions
- [ ] Responsive map container
- [ ] Dark mode map tiles

### Acceptance Criteria
- [ ] Map loads with all hospitals
- [ ] Markers reflect real-time status
- [ ] Transfers animate correctly
- [ ] Clusters work at all zoom levels
- [ ] Mobile responsive

---

## Phase 8: Analytics & Reporting (Days 29-31)

### Goals
- Executive dashboard
- Trend analysis
- Report generation
- Data export

### Backend Tasks
- [ ] Analytics service (aggregations)
- [ ] Dashboard KPIs endpoint
- [ ] Trend data endpoints
- [ ] Report endpoints (stockout, expiry, transfers)
- [ ] Export service (CSV/Excel)
- [ ] Scheduled reports (optional)

### Frontend Tasks
- [ ] Main dashboard (KPIs, charts, alerts)
- [ ] Analytics page (trends, comparisons)
- [ ] Report builder
- [ ] Export buttons
- [ ] Date range pickers
- [ ] Chart library integration (Recharts)

### Acceptance Criteria
- [ ] Dashboard loads in <2s
- [ ] All metrics dynamic (no hardcoding)
- [ ] Exports match on-screen data
- [ ] Charts responsive

---

## Phase 9: Polish & Testing (Days 32-33)

### Goals
- End-to-end testing
- Bug fixes
- Performance optimization
- Documentation completion

### Tasks
- [ ] Playwright E2E tests for critical flows
- [ ] Load testing (locust/k6)
- [ ] Accessibility audit
- [ ] Security scan
- [ ] Cross-browser testing
- [ ] Mobile responsiveness
- [ ] Update all documentation
- [ ] Create user guide
- [ ] Prepare demo script
- [ ] Final demo recording

### Acceptance Criteria
- [ ] All E2E tests pass
- [ ] No critical/high bugs
- [ ] API responds <200ms p95
- [ ] Lighthouse score >90
- [ ] Documentation complete

---

## Resource Allocation

### Team Roles (Suggested)
| Role | Phases |
|------|--------|
| Backend Lead | All |
| Frontend Lead | All |
| AI/ML Engineer | 3, 4, 5 |
| Full-stack Developer | 1, 2, 4, 6, 7, 8 |
| DevOps/Infra | 0, 9 |
| QA/Testing | 2, 3, 4, 5, 6, 7, 8, 9 |

### Parallel Work Streams
- Backend and frontend can work in parallel after API contracts defined
- AI algorithms can be developed independently with mock data
- Map and simulator can be built in parallel with core features

---

## Risk Mitigation

| Risk | Likelihood | Impact | Mitigation |
|------|------------|--------|------------|
| Forecasting accuracy low | Medium | High | Multiple models, ensemble, continuous evaluation |
| Transfer validation complex | High | High | Comprehensive unit tests, clear rules doc |
| Simulation performance | Medium | Medium | Optimize daily step, limit hospitals/medicines |
| Map rendering slow | Low | Medium | Marker clustering, canvas renderer |
| Scope creep | High | High | Strict phase gates, change request process |
| Integration issues | Medium | High | Contract testing, shared types |

---

## Success Metrics

### Technical
- [ ] All tests pass (unit >90%, integration >85%, E2E 100%)
- [ ] API latency p95 < 200ms
- [ ] Forecast MAPE < 25%
- [ ] Zero critical security findings
- [ ] Lighthouse score > 90

### Functional
- [ ] Complete transfer workflow works
- [ ] Simulator produces valid results
- [ ] Dashboard shows real data
- [ ] All CRUD operations functional
- [ ] Role permissions enforced

### Demo Ready
- [ ] 10 hospitals with realistic data
- [ ] 50+ medicines across categories
- [ ] 90 days consumption history
- [ ] 3+ transfer scenarios demoed
- [ ] 1 simulation scenario completed
- [ ] Map shows live network