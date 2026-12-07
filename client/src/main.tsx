import { StrictMode } from 'react'
import { createRoot } from 'react-dom/client'
import { BrowserRouter, Routes, Route} from 'react-router'
import './index.css'

import HomePage from './pages/HomePage'
import LoginPage from './pages/auth/LoginPage'
import SignUpPage from './pages/auth/SignUpPage'
import TripInvitePage from './pages/trip/details/TripInvitePage'
import AuthLayout from './layouts/AuthLayout'
import AppLayout from './layouts/AppLayout'
import NewTripPage from './pages/trip/NewTripPage'
import EditTripPage from './pages/trip/EditTripPage'
import TripMenuPage from './pages/trip/TripMenuPage'
import NewOrgPage from './pages/organization/NewOrgPage'
import EditOrgPage from './pages/organization/EditOrgPage'
import OrgMenuPage from './pages/organization/OrgMenuPage'
import PublicOrgsPage from './pages/organization/PublicOrgsPage'
import FriendsPage from './pages/social/FriendsPage'
import SocialLayout from './layouts/SocialLayout'
import ProfilePage from './pages/profile/ProfilePage'
import NotifCenter from './pages/NotifCenter'

import TripLayout from './layouts/TripLayout'
import ItineraryTab from './pages/trip/itinerary/ItineraryPage'
import TripDetailsTab from './pages/trip/details/TripDetailsPage'
import LandingPage from './pages/LandingPage'
import NewActivityPage from './pages/trip/itinerary/NewActivityPage'
import EditActivityPage from './pages/trip/itinerary/EditActivityPage'
import ExpensesPage from './pages/trip/ExpensesPage'
import InvitationsPage from './pages/trip/details/InvitationsPage'
import AvailabilityPage from './pages/trip/details/AvailabilityPage'
import UserSearchPage from './pages/social/UserSearchPage'
import TripSearchPage from './pages/trip/TripSearchPage'
import UserProfilePage from './pages/social/UserProfilePage'
import FaqPage from './pages/FaqPage'
import BugReportPage from './pages/BugReportPage'
import AdminDashboardPage from './pages/AdminDashboardPage'
import ForgotPasswordPage from './pages/auth/ForgotPasswordPage'
import ResetPasswordPage from './pages/auth/ResetPasswordPage'
import OrgLayout from './layouts/OrgLayout'
import OrgDetailsPage from './pages/organization/OrgDetailsPage'
import OrgMembersPage from './pages/organization/OrgMembersPage'
import OrgInvitesPage from './pages/organization/OrgInvitesPage'
import OrgTripsPage from './pages/organization/OrgTripsPage'
import OrgChatsPage from './pages/organization/OrgChatsPage'
import OrgChatSettingsPage from './pages/organization/OrgChatSettingsPage'
import Messages from './pages/messaging/Messages'
import { ToastContainer } from 'react-toastify'

createRoot(document.getElementById('root')!).render(
  <StrictMode>
    <BrowserRouter>
      <Routes>
        <Route index element={<LandingPage />} />

        <Route element={<AppLayout />}>
          <Route path="home" element={<HomePage />} />
          <Route element={<SocialLayout />}>
            <Route path="friends" index element={<FriendsPage />} />
            <Route path="search" element={<UserSearchPage />} />
          </Route>
          <Route path="trips" index element={<TripMenuPage />} />
          <Route path="my-orgs" index element={<OrgMenuPage />} />
          <Route path="invitations" element={<InvitationsPage />} />
          <Route path="profile" element={<ProfilePage />} />
          <Route path="messages" element={<Messages />} />
          <Route path="faq" element={<FaqPage />} />
          <Route path="report-bug" element={<BugReportPage />} />
          <Route path="admin" element={<AdminDashboardPage />} />
          <Route path="trip-search" element={<TripSearchPage />} />
          <Route path="users/:username" element={<UserProfilePage />} />
          <Route path="public-orgs" element={<PublicOrgsPage />} />
          <Route path="notifications" element={<NotifCenter />} />
        </Route>

        <Route element={<AppLayout />}>
          <Route path="trips" index element={<TripMenuPage />} />
          <Route path="trips/:trip_id" element={<TripLayout />}>
            <Route index element={<TripDetailsTab />} />
            <Route path="itinerary" element={<ItineraryTab />} />
            <Route path="itinerary/new" element={<NewActivityPage />} />
            <Route path="itinerary/:activity_id/edit" element={<EditActivityPage />} />
            <Route path="availability" element={<AvailabilityPage />} />
            <Route path="expenses" element={<ExpensesPage />} />
          </Route>
        </Route>

        <Route element={<AppLayout />}>
          <Route path="orgs/:org_id" element={<OrgLayout />}>
            <Route index element={<OrgDetailsPage />} />
            <Route path="trips" element={<OrgTripsPage />} />
            <Route path="members" element={<OrgMembersPage />} />
            <Route path="join-requests" element={<OrgInvitesPage />} />
            <Route path="chats" element={<OrgChatsPage />} />
            <Route path="chats/:channel_id/settings" element={<OrgChatSettingsPage />} />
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
    <ToastContainer />
  </StrictMode>,
)
