import React from "react";
import { BrowserRouter, Navigate, Route, Routes } from "react-router-dom";
import { AuthProvider, useAuth } from "./hooks/useAuth";
import { CityProvider } from "./hooks/useCity";
import { ToastProvider } from "./hooks/useToast";
import { AdminLayout } from "./layouts/AdminLayout";
import { CustomerLayout } from "./layouts/CustomerLayout";
import { AdminBookingsQRPage } from "./pages/admin/AdminBookingsQRPage";
import { AdminFoodInventoryPage } from "./pages/admin/AdminFoodInventoryPage";
import {
  AdminAuditLogsPage,
  AdminNotificationsPage,
  AdminReviewsPage,
} from "./pages/admin/AdminGovernancePages";
import { AdminMoviesPage } from "./pages/admin/AdminMoviesPage";
import { AdminOverviewPage } from "./pages/admin/AdminOverviewPage";
import { AdminPaymentsRefundsPage } from "./pages/admin/AdminPaymentsRefundsPage";
import { AdminShowsPricingPage } from "./pages/admin/AdminShowsPricingPage";
import { AdminTheatresPage } from "./pages/admin/AdminTheatresPage";
import { CheckoutPage } from "./pages/customer/CheckoutPage";
import { ExploreMoviesPage } from "./pages/customer/ExploreMoviesPage";
import { HomePage } from "./pages/customer/HomePage";
import { LoginPage } from "./pages/customer/LoginPage";
import { MovieDetailPage } from "./pages/customer/MovieDetailPage";
import { MyBookingsPage } from "./pages/customer/MyBookingsPage";
import { ProfilePage } from "./pages/customer/ProfilePage";
import { RegisterPage } from "./pages/customer/RegisterPage";
import { SeatBookingPage } from "./pages/customer/SeatBookingPage";
import { TheatresPage } from "./pages/customer/TheatresPage";
import { WatchlistPage } from "./pages/customer/WatchlistPage";

function RequireAuth({ children }: { children: React.ReactElement }) {
  const { user, loading } = useAuth();
  if (loading) return <div className="p-12 text-center text-zinc-400">Loading session...</div>;
  if (!user) return <Navigate to="/login" replace />;
  return children;
}

function RequireAdmin({ children }: { children: React.ReactElement }) {
  const { user, loading } = useAuth();
  if (loading) return <div className="p-12 text-center text-zinc-400">Checking permissions...</div>;
  if (!user) return <Navigate to="/login" replace />;
  if (user.role !== "ADMIN") return <Navigate to="/" replace />;
  return children;
}

export function App() {
  return (
    <BrowserRouter>
      <ToastProvider>
        <AuthProvider>
          <CityProvider>
            <Routes>
              {/* Customer Storefront */}
              <Route element={<CustomerLayout />}>
                <Route path="/" element={<HomePage />} />
                <Route path="/explore" element={<ExploreMoviesPage />} />
                <Route path="/theatres" element={<TheatresPage />} />
                <Route path="/movies/:lookup" element={<MovieDetailPage />} />
                <Route path="/shows/:showId/seats" element={<SeatBookingPage />} />
                <Route path="/login" element={<LoginPage />} />
                <Route path="/register" element={<RegisterPage />} />
                <Route
                  path="/checkout/:bookingId"
                  element={
                    <RequireAuth>
                      <CheckoutPage />
                    </RequireAuth>
                  }
                />
                <Route
                  path="/my-bookings"
                  element={
                    <RequireAuth>
                      <MyBookingsPage />
                    </RequireAuth>
                  }
                />
                <Route
                  path="/watchlist"
                  element={
                    <RequireAuth>
                      <WatchlistPage />
                    </RequireAuth>
                  }
                />
                <Route
                  path="/profile"
                  element={
                    <RequireAuth>
                      <ProfilePage />
                    </RequireAuth>
                  }
                />
              </Route>

              {/* Admin Studio */}
              <Route
                path="/admin"
                element={
                  <RequireAdmin>
                    <AdminLayout />
                  </RequireAdmin>
                }
              >
                <Route index element={<AdminOverviewPage />} />
                <Route path="movies" element={<AdminMoviesPage />} />
                <Route path="theatres" element={<AdminTheatresPage />} />
                <Route path="shows-pricing" element={<AdminShowsPricingPage />} />
                <Route path="bookings" element={<AdminBookingsQRPage />} />
                <Route path="payments" element={<AdminPaymentsRefundsPage />} />
                <Route path="food" element={<AdminFoodInventoryPage />} />
                <Route path="reviews" element={<AdminReviewsPage />} />
                <Route path="notifications" element={<AdminNotificationsPage />} />
                <Route path="audit-logs" element={<AdminAuditLogsPage />} />
              </Route>

              <Route path="*" element={<Navigate to="/" replace />} />
            </Routes>
          </CityProvider>
        </AuthProvider>
      </ToastProvider>
    </BrowserRouter>
  );
}

export default App;
