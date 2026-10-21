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
import NewOrgPage from './pages/NewOrgPage'
import EditOrgPage from './pages/EditOrgPage'
import OrgMenuPage from './pages/OrgMenuPage'
import FriendsPage from './pages/FriendsPage'
import ProfilePage from './pages/ProfilePage'

import TripLayout from './layouts/TripLayout'
import ItineraryTab from './pages/ItinViewPage'
import TripDetailsTab from './pages/TripDetailsPage'
import LandingPage from './pages/LandingPage'
import NewActivityPage from './pages/NewActivityPage'
import EditActivityPage from './pages/EditActivityPage'
import InvitationsPage from './pages/InvitationsPage'
import UserSearchPage from './pages/UserSearchPage'
import UserProfilePage from './pages/UserProfilePage'
import ForgotPasswordPage from './pages/ForgotPasswordPage'
import ResetPasswordPage from './pages/ResetPasswordPage'

createRoot(document.getElementById('root')!).render(
  <StrictMode>
    <BrowserRouter>
      <Routes>
        <Route index element={<LandingPage />} />

        <Route element={<AppLayout />}>
          <Route path="home" element={<HomePage />} />
          <Route path="trips" index element={<TripMenuPage />} />
          <Route path="orgs" index element={<OrgMenuPage />} />
          <Route path="invitations" element={<InvitationsPage />} />
          <Route path="friends" index element={<FriendsPage />} />
          <Route path="profile" element={<ProfilePage />} />
          <Route path="search" element={<UserSearchPage />} />
          <Route path="users/:username" element={<UserProfilePage />} />
        </Route>

        <Route element={<AppLayout />}>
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
          <Route path="forgot-password" element={<ForgotPasswordPage />} />
          <Route path="reset-password" element={<ResetPasswordPage />} />
        </Route>

        <Route path="trips/:trip_id/invite" element={<TripInvitePage />} />
        <Route path="trips/:trip_id/edit-trip" element={<EditTripPage />} />
        <Route path="new-trip" element={<NewTripPage />} />
        <Route path="orgs/:org_id/edit-org" element={<EditOrgPage />} />
        <Route path="new-org" element={<NewOrgPage />} />
        
      </Routes>
    </BrowserRouter>
  </StrictMode>,
)
