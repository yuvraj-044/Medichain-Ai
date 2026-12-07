# MediChain AI - Frontend Architecture

## Tech Stack
- **Framework**: React 18+ with Vite
- **Language**: JavaScript (ES6+)
- **Styling**: Tailwind CSS
- **Charts**: Recharts
- **Routing**: React Router v6
- **HTTP Client**: Axios
- **State Management**: React Context + useReducer (no Redux)
- **Maps**: Leaflet + React-Leaflet
- **Forms**: React Hook Form + Zod validation
- **Notifications**: React Hot Toast
- **Date Handling**: date-fns
- **Testing**: Vitest + React Testing Library + Playwright

## Project Structure
```
frontend/
├── public/
├── src/
│   ├── components/          # Reusable UI components
│   │   ├── common/          # Buttons, inputs, modals, tables, cards
│   │   ├── layout/          # Header, sidebar, footer, page wrapper
│   │   ├── charts/          # Chart components (line, bar, pie, heatmap)
│   │   ├── maps/            # Map components
│   │   └── forms/           # Form components
│   ├── pages/               # Page components (route-level)
│   │   ├── Dashboard/
│   │   ├── Hospitals/
│   │   ├── Medicines/
│   │   ├── Inventory/
│   │   ├── Consumption/
│   │   ├── Forecasting/
│   │   ├── Expiry/
│   │   ├── Redistribution/
│   │   ├── Procurement/
│   │   ├── Simulator/
│   │   ├── NetworkMap/
│   │   ├── Analytics/
│   │   ├── Settings/
│   │   └── Auth/
│   ├── hooks/               # Custom React hooks
│   │   ├── useAuth.js
│   │   ├── useApi.js
│   │   ├── useHospitals.js
│   │   ├── useMedicines.js
│   │   ├── useInventory.js
│   │   ├── useForecasting.js
│   │   └── useWebSocket.js
│   ├── services/            # API service layer
│   │   ├── api.js           # Axios instance + interceptors
│   │   ├── authService.js
│   │   ├── hospitalService.js
│   │   ├── medicineService.js
│   │   ├── inventoryService.js
│   │   ├── forecastingService.js
│   │   ├── redistributionService.js
│   │   └── procurementService.js
│   ├── contexts/            # React Context providers
│   │   ├── AuthContext.jsx
│   │   ├── HospitalContext.jsx
│   │   └── NotificationContext.jsx
│   ├── utils/               # Utility functions
│   │   ├── formatters.js
│   │   ├── validators.js
│   │   ├── constants.js
│   │   └── helpers.js
│   ├── types/               # JSDoc type definitions
│   ├── styles/              # Global styles, Tailwind config
│   ├── App.jsx
│   ├── main.jsx
│   └── routes.jsx
├── index.html
├── package.json
├── vite.config.js
├── tailwind.config.js
├── postcss.config.js
├── jsconfig.json
└── .env.example
```

## Component Design Principles

### 1. Separation of Concerns
- **Presentational Components**: Pure UI, no business logic, receive data via props
- **Container Components**: Handle data fetching, state management, pass to presentational
- **Custom Hooks**: Encapsulate reusable logic (data fetching, form handling, etc.)

### 2. API Integration
- All API calls through service layer (`src/services/`)
- Axios instance with interceptors for auth, error handling, loading states
- React Query / SWR not used - use custom `useApi` hook with `useReducer`

### 3. State Management
- **Global**: AuthContext (user, permissions), NotificationContext (toasts)
- **Feature-level**: Context per major module (HospitalContext, InventoryContext)
- **Local**: useState/useReducer in components
- **Server state**: Custom hooks with caching, refetching, optimistic updates

### 4. Styling
- Tailwind CSS utility-first
- Custom design system in `tailwind.config.js` (colors, spacing, typography)
- Dark mode support via class strategy
- Component variants via `clsx` or `tailwind-merge`

### 5. Error Handling
- API errors caught in service layer, transformed to standard format
- Error boundaries for component crashes
- User-friendly error messages via toast notifications
- Loading skeletons for async data

## Key Components

### Layout Components
- `AppLayout`: Main wrapper with sidebar, header, content area
- `Sidebar`: Navigation menu with role-based visibility
- `Header`: User menu, notifications, breadcrumbs
- `PageHeader`: Title, actions, filters per page

### Data Display
- `DataTable`: Sortable, filterable, paginated, column visibility
- `StatCard`: KPI display with trend indicator
- `StatusBadge`: Color-coded status (success, warning, danger, info)
- `ProgressRing`: Circular progress for completion rates

### Charts (Recharts)
- `LineChart`: Consumption trends, forecast vs actual
- `BarChart`: Stock levels, expiry distribution
- `AreaChart`: Inventory over time
- `PieChart`: Medicine category distribution
- `HeatmapChart`: Calendar-style risk heatmap
- `SankeyChart`: Transfer flow visualization

### Forms
- `FormField`: Wrapper with label, error, help text
- `SelectSearch`: Searchable select for large datasets
- `DateRangePicker`: Preset ranges + custom
- `BatchSelector`: Multi-select for batch operations

### Maps
- `HospitalMap`: Leaflet map with hospital markers
- `TransferLayer`: Animated transfer routes
- `ClusterMarkers`: Marker clustering for performance

## Routing Structure
```
/                          -> Dashboard (default)
/login                     -> Login page
/register                  -> Register (admin only)
/hospitals                 -> Hospital list
/hospitals/:id             -> Hospital detail
/hospitals/:id/inventory   -> Hospital inventory
/medicines                 -> Medicine catalog
/medicines/:id             -> Medicine detail
/inventory                 -> Network inventory overview
/inventory/:hospitalId     -> Hospital-specific inventory
/consumption               -> Consumption tracking
/consumption/:hospitalId   -> Hospital consumption
/forecasting               -> Stockout predictions
/forecasting/:hospitalId   -> Hospital forecasting
/expiry                    -> Expiry intelligence
/expiry/:hospitalId        -> Hospital expiry
/redistribution            -> Transfer management
/redistribution/proposals  -> Transfer proposals
/redistribution/history    -> Transfer history
/procurement               -> Procurement planning
/simulator                 -> Emergency simulator
/network-map               -> Hospital network map
/analytics                 -> Analytics & reports
/settings                  -> User/organization settings
/profile                   -> User profile
```

## Authentication Flow
1. Login → POST /api/v1/auth/login → JWT access + refresh tokens
2. Access token stored in memory (not localStorage)
3. Refresh token in httpOnly cookie
4. Axios interceptor auto-refreshes on 401
5. AuthContext provides user, permissions, login/logout methods
6. Protected routes check permissions via `useAuth` hook

## Environment Variables
```env
VITE_API_BASE_URL=http://localhost:8000/api/v1
VITE_WS_URL=ws://localhost:8000/ws
VITE_MAP_DEFAULT_CENTER=[40.7128,-74.0060]
VITE_MAP_DEFAULT_ZOOM=10
```

## Performance Considerations
- Code splitting via React.lazy + Suspense per route
- Virtualized lists for large datasets (react-window)
- Memoization (React.memo, useMemo, useCallback) for expensive renders
- Image optimization (WebP, lazy loading)
- Bundle analysis via `vite-bundle-analyzer`

## Accessibility
- Semantic HTML
- ARIA labels for interactive elements
- Keyboard navigation support
- Focus management in modals
- Color contrast compliance (WCAG AA)
- Screen reader announcements for dynamic content

## Testing Strategy
- **Unit**: Vitest for hooks, utils, pure components
- **Integration**: React Testing Library for component interactions
- **E2E**: Playwright for critical user flows (login, transfer creation, forecasting)
- **Visual**: Storybook for component documentation (optional)