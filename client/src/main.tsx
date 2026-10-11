import { StrictMode } from 'react'
import { createRoot } from 'react-dom/client'
import { BrowserRouter, Routes, Route} from 'react-router'
import './index.css'

import HomePage from './pages/HomePage'
import LoginPage from './pages/LoginPage'
import SignUpPage from './pages/SignUpPage'
import TripInvitePage from './pages/TripInvitePage'
import AuthLayout from './layouts/AuthLayout'
import AppLayout from './layouts/AppLayout'
import NewTripPage from './pages/NewTripPage'
import EditTripPage from './pages/EditTripPage'
import TripDetailsPage from './pages/TripDetailsPage'
import TripMenuPage from './pages/TripMenuPage'
import ItinViewPage from './pages/ItinViewPage'

createRoot(document.getElementById('root')!).render(
  <StrictMode>
    <BrowserRouter>
      <Routes>
        <Route element={<AppLayout />}>
          <Route index element={<HomePage />} />
          <Route path="trips/:trip_id/itinerary" element={<ItinViewPage />} />
        </Route>

        <Route element={<AppLayout />}>
          <Route path="trips" index element={<TripMenuPage />} />
        </Route>

        <Route element={<AuthLayout />}>
          <Route path="login" element={<LoginPage />} />
          <Route path="signup" element={<SignUpPage />} />
        </Route>

        <Route path="trips/:trip_id" element={<TripDetailsPage />} />
        <Route path="trips/:trip_id/invite" element={<TripInvitePage />} />
        <Route path="trips/:trip_id/edit-trip" element={<EditTripPage />} />
        <Route path="new-trip" element={<NewTripPage />} />
      </Routes>
    </BrowserRouter>
  </StrictMode>,
)
