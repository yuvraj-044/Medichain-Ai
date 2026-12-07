# MediChain AI - UI Design System

## Design Philosophy
- **Clinical Clean**: High contrast, clear hierarchy, minimal decoration
- **Data-Dense**: Efficient information display for dashboard monitoring
- **Action-Oriented**: Clear CTAs, progressive disclosure
- **Accessible**: WCAG 2.1 AA compliance, keyboard navigation, screen reader support
- **Responsive**: Mobile-first, works on tablet/desktop

## Color System

### Light Theme (Default)
```css
:root {
  /* Primary - Medical Blue */
  --color-primary-50: #eef4ff;
  --color-primary-100: #dce8ff;
  --color-primary-200: #bccdff;
  --color-primary-300: #8aa3ff;
  --color-primary-400: #5c75ff;
  --color-primary-500: #3b51ff;  /* Main brand */
  --color-primary-600: #2d3fe8;
  --color-primary-700: #1f2ec4;
  --color-primary-800: #182399;
  --color-primary-900: #131b6e;

  /* Semantic Colors */
  --color-success-50: #ecfdf5;
  --color-success-500: #10b981;
  --color-success-700: #047857;
  
  --color-warning-50: #fffbeb;
  --color-warning-500: #f59e0b;
  --color-warning-700: #b45309;
  
  --color-danger-50: #fef2f2;
  --color-danger-500: #ef4444;
  --color-danger-700: #b91c1c;
  
  --color-info-50: #eff6ff;
  --color-info-500: #3b82f6;
  --color-info-700: #1d4ed8;

  /* Neutral */
  --color-neutral-0: #ffffff;
  --color-neutral-50: #f8fafc;
  --color-neutral-100: #f1f5f9;
  --color-neutral-200: #e2e8f0;
  --color-neutral-300: #cbd5e1;
  --color-neutral-400: #94a3b8;
  --color-neutral-500: #64748b;
  --color-neutral-600: #475569;
  --color-neutral-700: #334155;
  --color-neutral-800: #1e293b;
  --color-neutral-900: #0f172a;
  --color-neutral-950: #020617;

  /* Status-specific (for badges, indicators) */
  --color-stockout-critical: #ef4444;
  --color-stockout-high: #f97316;
  --color-stockout-medium: #f59e0b;
  --color-stockout-low: #22c55e;
  --color-stockout-minimal: #3b82f6;
  
  --color-expiry-expired: #dc2626;
  --color-expiry-critical: #ef4444;
  --color-expiry-high: #f97316;
  --color-expiry-medium: #f59e0b;
  --color-expiry-low: #22c55e;
}
```

### Dark Theme
```css
[data-theme="dark"] {
  --color-primary-50: #1e2a4a;
  --color-primary-100: #253858;
  --color-primary-200: #2d4a6e;
  --color-primary-300: #3d6b8e;
  --color-primary-400: #5a9bd8;
  --color-primary-500: #7cc0ff;  /* Lighter for dark bg */
  --color-primary-600: #a5d6ff;
  --color-primary-700: #ccebff;
  --color-primary-800: #e6f5ff;
  --color-primary-900: #f0faff;

  --color-neutral-0: #020617;
  --color-neutral-50: #0f172a;
  --color-neutral-100: #1e293b;
  --color-neutral-200: #334155;
  --color-neutral-300: #475569;
  --color-neutral-400: #64748b;
  --color-neutral-500: #94a3b8;
  --color-neutral-600: #cbd5e1;
  --color-neutral-700: #e2e8f0;
  --color-neutral-800: #f1f5f9;
  --color-neutral-900: #f8fafc;
  --color-neutral-950: #ffffff;

  /* Semantic adjusted for dark */
  --color-success-50: #064e3b;
  --color-success-500: #34d399;
  --color-success-700: #6ee7b7;
  
  --color-warning-50: #451a03;
  --color-warning-500: #fbbf24;
  --color-warning-700: #fcd34d;
  
  --color-danger-50: #450a0a;
  --color-danger-500: #f87171;
  --color-danger-700: #fca5a5;
  
  --color-info-50: #072545;
  --color-info-500: #60a5fa;
  --color-info-700: #93c5fd;
}
```

### Usage Guidelines
- **Primary**: Primary buttons, links, active states, chart primary series
- **Success**: Positive actions, completed transfers, normal status
- **Warning**: Pending actions, medium risk, attention needed
- **Danger**: Critical risk, expired, rejected, errors
- **Info**: Informational, in-progress, neutral actions
- **Neutral**: Text, borders, backgrounds, secondary elements

## Typography

### Font Stack
```css
--font-sans: 'Inter', -apple-system, BlinkMacSystemFont, 'Segoe UI', Roboto, sans-serif;
--font-mono: 'JetBrains Mono', 'Fira Code', Consolas, monospace;
```

### Scale
| Token | Size | Weight | Line Height | Usage |
|-------|------|--------|-------------|-------|
| --text-xs | 0.75rem (12px) | 400 | 1.5 | Labels, captions, badges |
| --text-sm | 0.875rem (14px) | 400 | 1.5 | Body small, table cells, inputs |
| --text-base | 1rem (16px) | 400 | 1.6 | Body text, paragraphs |
| --text-lg | 1.125rem (18px) | 400 | 1.6 | Body large, card titles |
| --text-xl | 1.25rem (20px) | 500 | 1.5 | Section headers |
| --text-2xl | 1.5rem (24px) | 600 | 1.4 | Page titles |
| --text-3xl | 1.875rem (30px) | 600 | 1.3 | Dashboard hero numbers |
| --text-4xl | 2.25rem (36px) | 700 | 1.2 | Large KPI displays |

### Font Weights
- **400**: Normal (body)
- **500**: Medium (emphasis, subheadings)
- **600**: Semibold (headings, stats)
- **700**: Bold (hero numbers, critical alerts)

## Spacing System
```css
--space-1: 0.25rem;  /* 4px */
--space-2: 0.5rem;   /* 8px */
--space-3: 0.75rem;  /* 12px */
--space-4: 1rem;     /* 16px */
--space-5: 1.25rem;  /* 20px */
--space-6: 1.5rem;   /* 24px */
--space-8: 2rem;     /* 32px */
--space-10: 2.5rem;  /* 40px */
--space-12: 3rem;    /* 48px */
--space-16: 4rem;    /* 64px */
```

### Layout Spacing
- **Page padding**: `--space-6` (24px) desktop, `--space-4` (16px) mobile
- **Card padding**: `--space-5` (20px)
- **Component gap**: `--space-4` (16px)
- **Section gap**: `--space-8` (32px)

## Border Radius
```css
--radius-none: 0;
--radius-sm: 0.25rem;   /* 4px - badges, tags */
--radius-md: 0.375rem;  /* 6px - inputs, buttons */
--radius-lg: 0.5rem;    /* 8px - cards, modals */
--radius-xl: 0.75rem;   /* 12px - large cards */
--radius-full: 9999px;  /* pills, avatars */
```

## Shadows
```css
--shadow-sm: 0 1px 2px 0 rgb(0 0 0 / 0.05);
--shadow-md: 0 4px 6px -1px rgb(0 0 0 / 0.1), 0 2px 4px -2px rgb(0 0 0 / 0.1);
--shadow-lg: 0 10px 15px -3px rgb(0 0 0 / 0.1), 0 4px 6px -4px rgb(0 0 0 / 0.1);
--shadow-xl: 0 20px 25px -5px rgb(0 0 0 / 0.1), 0 8px 10px -6px rgb(0 0 0 / 0.1);
```

## Component Library

### 1. Buttons
```css
/* Variants */
.btn-primary   { bg: var(--color-primary-500); color: white; }
.btn-secondary { bg: var(--color-neutral-100); color: var(--color-neutral-700); }
.btn-danger    { bg: var(--color-danger-500); color: white; }
.btn-ghost     { bg: transparent; color: var(--color-primary-500); }
.btn-outline   { border: 1px solid var(--color-primary-500); color: var(--color-primary-500); }

/* Sizes */
.btn-sm  { padding: 0.375rem 0.75rem; font-size: var(--text-sm); }
.btn-md  { padding: 0.5rem 1rem; font-size: var(--text-sm); }
.btn-lg  { padding: 0.75rem 1.5rem; font-size: var(--text-base); }

/* States */
:hover { opacity: 0.9; transform: translateY(-1px); }
:active { transform: translateY(0); }
:focus-visible { outline: 2px solid var(--color-primary-500); outline-offset: 2px; }
:disabled { opacity: 0.5; cursor: not-allowed; }
```

### 2. Cards
```css
.card {
  background: var(--color-neutral-0);
  border: 1px solid var(--color-neutral-200);
  border-radius: var(--radius-lg);
  box-shadow: var(--shadow-sm);
  padding: var(--space-5);
}

.card-hover:hover {
  box-shadow: var(--shadow-md);
  border-color: var(--color-neutral-300);
}
```

### 3. Stat Cards (KPIs)
```css
.stat-card {
  display: grid;
  grid-template-columns: auto 1fr;
  gap: var(--space-4);
  padding: var(--space-5);
}

.stat-icon {
  width: 48px; height: 48px;
  border-radius: var(--radius-lg);
  display: flex; align-items: center; justify-content: center;
}

.stat-value { font-size: var(--text-3xl); font-weight: 700; line-height: 1.2; }
.stat-label { font-size: var(--text-sm); color: var(--color-neutral-500); }
.stat-trend { font-size: var(--text-xs); display: flex; align-items: center; gap: 2px; }
```

### 4. Tables
```css
.table-container { overflow-x: auto; }
.table { width: 100%; border-collapse: collapse; }
.table th { 
  text-align: left; 
  padding: var(--space-3) var(--space-4); 
  font-size: var(--text-xs); 
  font-weight: 600; 
  text-transform: uppercase; 
  letter-spacing: 0.05em; 
  color: var(--color-neutral-500);
  border-bottom: 2px solid var(--color-neutral-200);
  background: var(--color-neutral-50);
}
.table td { 
  padding: var(--space-3) var(--space-4); 
  font-size: var(--text-sm); 
  border-bottom: 1px solid var(--color-neutral-100);
}
.table tr:hover td { background: var(--color-neutral-50); }
.table-striped tr:nth-child(even) td { background: var(--color-neutral-50); }
```

### 5. Badges/Status Indicators
```css
.badge {
  display: inline-flex; align-items: center;
  padding: 0.125rem 0.5rem;
  font-size: var(--text-xs);
  font-weight: 500;
  border-radius: var(--radius-full);
  gap: 0.25rem;
}

.badge-critical { bg: var(--color-danger-50); color: var(--color-danger-700); }
.badge-high     { bg: var(--color-warning-50); color: var(--color-warning-700); }
.badge-medium   { bg: var(--color-info-50); color: var(--color-info-700); }
.badge-low      { bg: var(--color-success-50); color: var(--color-success-700); }
.badge-neutral  { bg: var(--color-neutral-100); color: var(--color-neutral-700); }

/* With pulse animation for critical */
.badge-pulse::before {
  content: ''; width: 6px; height: 6px; border-radius: 50%;
  background: currentColor;
  animation: pulse 2s infinite;
}
@keyframes pulse { 0%, 100% { opacity: 1; } 50% { opacity: 0.4; } }
```

### 6. Forms
```css
.form-group { margin-bottom: var(--space-4); }
.form-label { 
  display: block; 
  margin-bottom: var(--space-1); 
  font-size: var(--text-sm); 
  font-weight: 500; 
  color: var(--color-neutral-700);
}
.form-input {
  width: 100%;
  padding: var(--space-2) var(--space-3);
  font-size: var(--text-sm);
  border: 1px solid var(--color-neutral-300);
  border-radius: var(--radius-md);
  background: var(--color-neutral-0);
  color: var(--color-neutral-900);
  transition: border-color 0.2s, box-shadow 0.2s;
}
.form-input:focus {
  outline: none;
  border-color: var(--color-primary-500);
  box-shadow: 0 0 0 3px var(--color-primary-100);
}
.form-input:invalid { border-color: var(--color-danger-500); }
.form-error { 
  margin-top: var(--space-1); 
  font-size: var(--text-xs); 
  color: var(--color-danger-600); 
}
.form-help { 
  margin-top: var(--space-1); 
  font-size: var(--text-xs); 
  color: var(--color-neutral-500); 
}
```

### 7. Modals/Drawers
```css
.modal-overlay {
  position: fixed; inset: 0;
  background: rgba(0, 0, 0, 0.5);
  display: flex; align-items: center; justify-content: center;
  z-index: 1000;
  animation: fadeIn 0.2s ease;
}
.modal-content {
  background: var(--color-neutral-0);
  border-radius: var(--radius-xl);
  box-shadow: var(--shadow-xl);
  max-width: 32rem; width: 90%;
  max-height: 90vh; overflow-y: auto;
  animation: slideUp 0.2s ease;
}
.modal-header { padding: var(--space-5); border-bottom: 1px solid var(--color-neutral-200); }
.modal-body { padding: var(--space-5); }
.modal-footer { padding: var(--space-4) var(--space-5); border-top: 1px solid var(--color-neutral-200); display: flex; justify-content: flex-end; gap: var(--space-3); }
```

### 8. Charts (Recharts Theme)
```javascript
const chartTheme = {
  colors: [
    'var(--color-primary-500)',
    'var(--color-success-500)',
    'var(--color-warning-500)',
    'var(--color-danger-500)',
    'var(--color-info-500)',
    'var(--color-neutral-500)'
  ],
  fontFamily: 'var(--font-sans)',
  axis: {
    stroke: 'var(--color-neutral-300)',
    fontSize: 12,
    fill: 'var(--color-neutral-500)'
  },
  grid: {
    stroke: 'var(--color-neutral-200)',
    strokeDasharray: '4 4'
  },
  tooltip: {
    background: 'var(--color-neutral-900)',
    color: 'var(--color-neutral-0)',
    borderRadius: 'var(--radius-md)',
    boxShadow: 'var(--shadow-lg)'
  },
  legend: {
    fontSize: 12,
    color: 'var(--color-neutral-600)'
  }
};
```

## Layout Structure

### Page Layout
```
┌─────────────────────────────────────────────────────────────┐
│  Header (64px) - Logo, Search, Notifications, User Menu    │
├──────────────┬──────────────────────────────────────────────┤
│              │                                              │
│  Sidebar     │  Main Content                                │
│  (280px)     │  ┌────────────────────────────────────────┐  │
│              │  │ Page Header (Title, Actions, Filters)  │  │
│  - Nav       │  ├────────────────────────────────────────┤  │
│  - Modules   │  │                                        │  │
│  - Settings  │  │        Page Content                    │  │
│              │  │   (Cards, Tables, Charts, Forms)       │  │
│              │  │                                        │  │
│              │  └────────────────────────────────────────┘  │
│              │                                              │
└──────────────┴──────────────────────────────────────────────┘
```

### Sidebar Navigation
```css
.sidebar {
  width: 280px;
  background: var(--color-neutral-0);
  border-right: 1px solid var(--color-neutral-200);
  display: flex; flex-direction: column;
  height: 100vh; position: sticky; top: 64px;
}

.nav-section { padding: var(--space-4); }
.nav-section-title { 
  font-size: var(--text-xs); 
  font-weight: 600; 
  text-transform: uppercase; 
  letter-spacing: 0.05em; 
  color: var(--color-neutral-500); 
  margin-bottom: var(--space-2);
}
.nav-item {
  display: flex; align-items: center; gap: var(--space-3);
  padding: var(--space-2) var(--space-3);
  border-radius: var(--radius-md);
  color: var(--color-neutral-600);
  font-size: var(--text-sm);
  font-weight: 500;
  transition: background 0.15s, color 0.15s;
}
.nav-item:hover { background: var(--color-neutral-100); color: var(--color-neutral-900); }
.nav-item.active { 
  background: var(--color-primary-50); 
  color: var(--color-primary-700); 
  font-weight: 600;
}
.nav-item.active::before { 
  content: ''; width: 3px; height: 20px; 
  background: var(--color-primary-500); 
  border-radius: 0 var(--radius-full) var(--radius-full) 0;
  margin-right: var(--space-3);
}
```

### Responsive Breakpoints
```css
/* Mobile First */
/* Base: 320px+ */
@media (min-width: 640px) { /* sm - tablets */ }
@media (min-width: 768px) { /* md - small laptops */ }
@media (min-width: 1024px) { /* lg - desktop */ }
@media (min-width: 1280px) { /* xl - large desktop */ }
@media (min-width: 1536px) { /* 2xl - ultra-wide */ }

/* Sidebar behavior */
@media (max-width: 1023px) {
  .sidebar { position: fixed; left: 0; top: 0; height: 100vh; z-index: 100; transform: translateX(-100%); transition: transform 0.3s; }
  .sidebar.open { transform: translateX(0); }
  .sidebar-overlay { display: none; position: fixed; inset: 0; background: rgba(0,0,0,0.5); z-index: 99; }
  .sidebar.open + .sidebar-overlay { display: block; }
}
```

## Page-Specific Designs

### 1. Dashboard
- **Hero Stats**: 4 stat cards (Hospitals, Medicines, Critical Risks, Expiry Value)
- **Charts Row**: 
  - Left: Consumption trend (line, 30 days)
  - Right: Risk distribution (donut: Critical/High/Medium/Low)
- **Bottom**: 
  - Top 5 stockout risks (table with inline sparklines)
  - Recent transfers (horizontal scroll cards)
  - Expiry alerts (timeline view)

### 2. Hospital List
- **Toolbar**: Search, filter by type/status, add button
- **Table**: Name, Type, Location, Bed Capacity, Risk Indicators (3 dots), Actions
- **Row hover**: Show quick stats tooltip
- **Click row**: Navigate to detail

### 3. Hospital Detail
- **Header**: Name, type, address, status badge, edit button
- **Tabs**: Overview | Inventory | Consumption | Forecasting | Expiry | Transfers
- **Overview**: 
  - Stat cards (medicines, batches, stockout risk, expiry risk)
  - Inventory health gauge
  - Recent activity feed
- **Inventory**: Filterable table with batch details expandable rows
- **Forecasting**: Chart with forecast vs actual, risk meter, recommendation panel

### 4. Network Map
- **Full-screen Leaflet map**
- **Sidebar panel** (collapsible): Filters, legend, hospital list
- **Markers**: 
  - Circle size = bed capacity
  - Color = status (green/yellow/orange/red)
  - Number = critical medicine count
- **Clustering**: At zoom < 10
- **Popups**: Hospital name, key metrics, "View Details" link
- **Transfer arcs**: Animated curved lines for in-progress transfers
- **Legend**: Status colors, marker sizes, transfer states

### 5. Redistribution Center
- **Split view**: Recommendations (left) | Transfer Builder (right)
- **Recommendations**: Cards with donor/recipient, qty, risk, validation, "Create Transfer" button
- **Transfer Builder**: 
  - Stepper: Select Medicines → Select Batches → Review → Submit
  - Real-time validation feedback
  - Transport time/cost calculator

### 6. Simulator
- **Scenario Builder**: Form with scenario type selector, dynamic parameters
- **Running State**: Progress bar, live log, cancel button
- **Results**: 
  - Summary cards
  - Hospital comparison table (sortable)
  - Medicine impact heatmap
  - Transfer network diagram (Sankey)
  - Daily timeline charts
  - Export buttons

## Interaction Patterns

### Loading States
- **Skeleton screens** for cards/tables (not spinners)
- **Progressive loading**: Load visible content first
- **Optimistic UI**: Immediate feedback for mutations

### Empty States
```css
.empty-state {
  display: flex; flex-direction: column; align-items: center;
  padding: var(--space-12); text-align: center;
}
.empty-icon { font-size: 3rem; color: var(--color-neutral-300); margin-bottom: var(--space-4); }
.empty-title { font-size: var(--text-lg); font-weight: 600; color: var(--color-neutral-700); }
.empty-description { font-size: var(--text-base); color: var(--color-neutral-500); max-width: 20rem; }
.empty-action { margin-top: var(--space-6); }
```

### Tooltips
- Delay: 300ms show, 100ms hide
- Position: Top (default), auto-flip
- Max width: 280px
- Arrow indicator

### Confirmation Dialogs
- Destructive actions: Red primary button, "Cancel" secondary
- Title: Action verb + object ("Delete Hospital")
- Description: Consequence explanation
- Checkbox for irreversible actions: "I understand this cannot be undone"

### Notifications (Toast)
- Position: Top-right
- Max 3 visible, queue others
- Auto-dismiss: 5s (success/info), 8s (warning), persistent (error)
- Action button for errors: "Retry", "Dismiss"

## Accessibility Checklist

- [ ] Semantic HTML (header, nav, main, section, article, aside, footer)
- [ ] Heading hierarchy (h1 → h2 → h3)
- [ ] Focus visible on all interactive elements
- [ ] Skip to main content link
- [ ] ARIA labels for icon-only buttons
- [ ] Live regions for dynamic updates (toasts, loading)
- [ ] Color contrast ≥ 4.5:1 (text), ≥ 3:1 (UI elements)
- [ ] Keyboard navigation: Tab, Enter, Escape, Arrow keys
- [ ] Screen reader announcements for status changes
- [ ] Form labels associated with inputs
- [ ] Error messages linked via aria-describedby
- [ ] Table headers with scope="col"
- [ ] Chart data available as accessible table alternative

## Icon System
- **Library**: Lucide React (consistent, clean, medical-relevant)
- **Size tokens**: 16px (inline), 20px (buttons), 24px (cards), 32px (hero)
- **Stroke width**: 2px (consistent)

### Key Icons
- Hospitals: `Building2`, `Hospital`
- Medicines: `Pill`, `Capsule`, `Syringe`
- Inventory: `Package`, `Boxes`, `Archive`
- Forecasting: `TrendingUp`, `BarChart`, `Activity`
- Expiry: `AlertTriangle`, `Clock`, `Calendar`
- Transfers: `ArrowRightLeft`, `Truck`, `RotateCcw`
- Procurement: `ShoppingCart`, `FileText`, `DollarSign`
- Map: `MapPin`, `Navigation`, `Globe`
- Alerts: `Bell`, `AlertCircle`, `CheckCircle`
- Settings: `Settings`, `UserCog`, `Shield`

## Animation Guidelines
- **Duration**: 150-300ms (fast, snappy)
- **Easing**: `cubic-bezier(0.4, 0, 0.2, 1)` (Material default)
- **Reduce motion**: Respect `prefers-reduced-motion`
- **No layout shifts**: Reserve space for animated elements

## Implementation Notes (Tailwind Config)
```javascript
// tailwind.config.js
module.exports = {
  darkMode: 'class',
  theme: {
    extend: {
      colors: {
        primary: { /* ... */ },
        neutral: { /* ... */ },
        success: { /* ... */ },
        warning: { /* ... */ },
        danger: { /* ... */ },
        info: { /* ... */ }
      },
      fontFamily: {
        sans: ['Inter', 'system-ui', 'sans-serif'],
        mono: ['JetBrains Mono', 'monospace']
      },
      spacing: { /* ... */ },
      borderRadius: { /* ... */ },
      boxShadow: { /* ... */ },
      animation: {
        'fade-in': 'fadeIn 0.2s ease-out',
        'slide-up': 'slideUp 0.2s ease-out',
        'pulse-soft': 'pulse 2s infinite',
        'spin-slow': 'spin 3s linear infinite'
      }
    }
  }
}
```