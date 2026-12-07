import { createBrowserRouter } from 'react-router-dom'
import AppLayout from './layouts/AppLayout'
import Dashboard from './pages/Dashboard'
import Login from './pages/Auth/Login'
import NotFound from './pages/NotFound'
import { HospitalList, HospitalDetail } from './pages/Hospitals'
import { MedicineList, MedicineDetail } from './pages/Medicines'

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
      // Additional routes will be added here in future phases
      // { path: 'inventory', element: <Inventory /> },
      // { path: 'consumption', element: <Consumption /> },
      // { path: 'forecasting', element: <Forecasting /> },
      // { path: 'expiry', element: <Expiry /> },
      // { path: 'redistribution', element: <Redistribution /> },
      // { path: 'procurement', element: <Procurement /> },
      // { path: 'simulator', element: <Simulator /> },
      // { path: 'network-map', element: <NetworkMap /> },
      // { path: 'analytics', element: <Analytics /> },
      // { path: 'settings', element: <Settings /> },
      // { path: 'profile', element: <Profile /> },
    ],
  },
])