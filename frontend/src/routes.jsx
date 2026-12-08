import { createBrowserRouter } from 'react-router-dom'
import AppLayout from './layouts/AppLayout'
import Dashboard from './pages/Dashboard'
import Login from './pages/Auth/Login'
import NotFound from './pages/NotFound'
import { HospitalList, HospitalDetail } from './pages/Hospitals'
import { MedicineList, MedicineDetail } from './pages/Medicines'
import Inventory from './pages/Inventory'
import InventoryDetail from './pages/Inventory/InventoryDetail'
import Forecasting from './pages/Forecasting'
import Expiry from './pages/Expiry'
import Redistribution from './pages/Redistribution'
import Transfers from './pages/Transfers'
import Procurement from './pages/Procurement'
import Simulator from './pages/Simulator'
import NetworkMap from './pages/NetworkMap'
import Analytics from './pages/Analytics'
import AIAssistant from './pages/AIAssistant'
import Settings from './pages/Settings'
import Profile from './pages/Profile'

export const router = createBrowserRouter([
  {
    path: '/',
    element: <AppLayout />,
    errorElement: <NotFound />,
    children: [
      {
        index: true,
        element: <Dashboard />,
      },
      {
        path: 'login',
        element: <Login />,
      },
      {
        path: 'hospitals',
        element: <HospitalList />,
      },
      {
        path: 'hospitals/:id',
        element: <HospitalDetail />,
      },
      {
        path: 'medicines',
        element: <MedicineList />,
      },
      {
        path: 'medicines/:id',
        element: <MedicineDetail />,
      },
      {
        path: 'inventory',
        element: <Inventory />,
      },
      {
        path: 'inventory/:id',
        element: <InventoryDetail />,
      },
      {
        path: 'forecasting',
        element: <Forecasting />,
      },
      {
        path: 'expiry',
        element: <Expiry />,
      },
      {
        path: 'redistribution',
        element: <Redistribution />,
      },
      {
        path: 'transfers',
        element: <Transfers />,
      },
      {
        path: 'procurement',
        element: <Procurement />,
      },
      {
        path: 'simulator',
        element: <Simulator />,
      },
      {
        path: 'network-map',
        element: <NetworkMap />,
      },
      {
        path: 'analytics',
        element: <Analytics />,
      },
      {
        path: 'ai-assistant',
        element: <AIAssistant />,
      },
      {
        path: 'settings',
        element: <Settings />,
      },
      {
        path: 'profile',
        element: <Profile />,
      },
    ],
  },
])