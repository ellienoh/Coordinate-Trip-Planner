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

import TripMenuPage from './pages/TripMenuPage'


import TripLayout from './layouts/TripLayout'
import ItineraryTab from './pages/ItinViewPage'
import TripDetailsTab from './pages/TripDetailsPage'
import NewActivityPage from './pages/NewActivityPage'
import EditActivityPage from './pages/EditActivityPage'

createRoot(document.getElementById('root')!).render(
  <StrictMode>
    <BrowserRouter>
      <Routes>
        <Route element={<AppLayout />}>
          <Route index element={<HomePage />} />
          <Route path="trips" index element={<TripMenuPage />} />

          <Route path="trips/:trip_id" element={<TripLayout />}>
            <Route index element={<TripDetailsTab />} />
            <Route path="itinerary" element={<ItineraryTab />} />
            <Route path="itinerary/new" element={<NewActivityPage />} />
            <Route path="itinerary/:activity_id/edit" element={<EditActivityPage />} />
          </Route>
        </Route>

        <Route element={<AuthLayout />}>
          <Route path="login" element={<LoginPage />} />
          <Route path="signup" element={<SignUpPage />} />
        </Route>

        <Route path="trips/:trip_id/invite" element={<TripInvitePage />} />
        <Route path="trips/:trip_id/edit-trip" element={<EditTripPage />} />
        <Route path="new-trip" element={<NewTripPage />} />
        
      </Routes>
    </BrowserRouter>
  </StrictMode>,
)
