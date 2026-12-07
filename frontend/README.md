# MediChain AI - Frontend

React 18 + Vite frontend for the MediChain AI healthcare medicine supply intelligence platform.

## Tech Stack

- **Framework**: React 18 with Vite
- **Language**: JavaScript (ES6+)
- **Styling**: Tailwind CSS
- **Routing**: React Router v6
- **HTTP Client**: Axios
- **Charts**: Recharts
- **Maps**: Leaflet + React-Leaflet
- **Forms**: React Hook Form + Zod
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
│   │   ├── charts/          # Chart components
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
│   ├── services/            # API service layer
│   ├── contexts/            # React Context providers
│   ├── utils/               # Utility functions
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

## Getting Started

### Prerequisites

- Node.js 20+ (LTS)
- npm 10+

### Installation

```bash
# Navigate to frontend directory
cd frontend

# Install dependencies
npm install

# Copy environment file
cp .env.example .env

# Start development server
npm run dev
```

The frontend will be available at `http://localhost:5173`

### Environment Variables

| Variable | Description | Default |
|----------|-------------|---------|
| `VITE_API_BASE_URL` | Backend API base URL | `http://localhost:8000/api/v1` |
| `VITE_WS_URL` | WebSocket URL | `ws://localhost:8000/ws` |
| `VITE_MAP_DEFAULT_CENTER` | Default map center coordinates | `[40.7128,-74.0060]` |
| `VITE_MAP_DEFAULT_ZOOM` | Default map zoom level | `10` |

## Available Scripts

| Command | Description |
|---------|-------------|
| `npm run dev` | Start development server |
| `npm run build` | Build for production |
| `npm run preview` | Preview production build |
| `npm run lint` | Run ESLint |
| `npm run test` | Run unit tests |
| `npm run test:ui` | Run tests with UI |
| `npm run test:coverage` | Run tests with coverage |

## Development

### Code Style

- ESLint + Prettier configured
- Run `npm run lint` before committing
- Follow the component structure in `src/components/`

### Adding New Pages

1. Create page component in `src/pages/<ModuleName>/`
2. Add route in `src/routes.jsx`
3. Add navigation item in `src/layouts/AppLayout.jsx` (if needed)

### API Integration

All API calls should go through the service layer in `src/services/`:
- `api.js` - Axios instance with interceptors
- `authService.js` - Authentication methods
- Feature-specific services (e.g., `hospitalService.js`)

### State Management

- Global state: React Context (`AuthContext`, `NotificationContext`)
- Server state: Custom hooks with `useReducer`
- Local state: `useState` / `useReducer` in components

### Styling

- Tailwind CSS utility-first approach
- Custom design system in `tailwind.config.js`
- Dark mode via class strategy
- Use `clsx` and `tailwind-merge` for conditional classes

## Testing

```bash
# Unit tests
npm run test

# With UI
npm run test:ui

# With coverage
npm run test:coverage

# E2E tests (requires backend running)
npm run test:e2e
```

## Building for Production

```bash
npm run build
```

Output will be in the `dist/` directory, ready for deployment to Vercel, Netlify, or any static hosting.

## Docker

```bash
# Build image
docker build -t medichain-frontend .

# Run container
docker run -p 5173:80 medichain-frontend
```

## Architecture Notes

- **Modular monolith**: Frontend and backend are separate but deployed together
- **No Redux**: Using React Context + useReducer for state management
- **Custom hooks**: Encapsulate data fetching and business logic
- **Service layer**: All API calls abstracted in `src/services/`
- **Component structure**: Presentational vs container components
- **Accessibility**: WCAG 2.1 AA compliance target

## Contributing

1. Follow the existing code style
2. Write tests for new features
3. Update documentation as needed
4. Ensure all checks pass before PR