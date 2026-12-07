# MediChain AI - Project Scope

## In Scope (MVP for Hackathon)

### Core Modules
1. **Hospital Management**
   - CRUD for hospitals/facilities
   - Hospital types (general, specialty, clinic)
   - Location and contact information
   - Bed capacity and department listings

2. **Medicine Management**
   - Medicine catalog with categories
   - Generic/brand names, strengths, forms
   - Storage requirements (temperature, humidity)
   - Compatibility and substitution rules

3. **Inventory Management**
   - Batch-level inventory tracking
   - Real-time stock levels per hospital
   - Reserved vs available quantities
   - Stock movements (receipts, issues, adjustments)

4. **Medicine Consumption Tracking**
   - Daily consumption recording
   - Historical consumption data
   - Department-level consumption
   - Trend analysis

5. **Predictive Stockout Intelligence**
   - Consumption forecasting (7, 14, 30 days)
   - Stockout risk scoring
   - Days of supply remaining
   - Confidence intervals

6. **Medicine Expiry Intelligence**
   - Expiry tracking per batch
   - Near-expiry alerts (30, 60, 90 days)
   - Expiry risk scoring
   - Waste cost estimation

7. **Smart Resource Redistribution**
   - Surplus identification
   - Transfer recommendation engine
   - Donor-recipient matching
   - Transportation feasibility checks
   - Protected stock enforcement

8. **Intelligent Procurement Planning**
   - Demand forecasting
   - Reorder quantity optimization
   - Supplier lead time consideration
   - Budget-aware procurement

9. **AI Decision Intelligence**
   - Recommendation explanations
   - What-if analysis
   - Confidence scoring
   - Audit trail for decisions

10. **Emergency Scenario Simulator**
    - Surge demand modeling
    - Supply disruption simulation
    - Critical medicine prioritization
    - Response plan generation

11. **Hospital Network Map**
    - Interactive map (Leaflet/OpenStreetMap)
    - Real-time inventory status markers
    - Transfer route visualization
    - Distance and travel time

12. **Analytics and Reporting**
    - Dashboard with KPIs
    - Trend charts
    - Export capabilities
    - Scheduled reports

13. **Authentication and Role Management**
    - JWT-based authentication
    - Role-based access (admin, manager, viewer)
    - Hospital-scoped data access

## Out of Scope (Future Phases)
- Mobile app
- Integration with actual hospital ERP systems
- Real-time IoT sensor integration
- Blockchain-based audit trail
- Multi-language support
- Advanced ML model training pipeline
- Patient-level prescription data
- Insurance/billing integration
- Regulatory compliance automation
- Vendor portal

## Technical Constraints
- Modular monolithic architecture
- Separate frontend/backend repositories
- REST API conventions
- PostgreSQL primary, SQLite for local dev
- Simulated data only (no real PHI)
- No external API dependencies for core features