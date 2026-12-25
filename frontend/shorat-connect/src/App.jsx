import { useState, useEffect, useContext } from "react";
import { Toaster } from "@/components/ui/toaster";
import { Toaster as Sonner } from "@/components/ui/sonner";
import { TooltipProvider } from "@/components/ui/tooltip";
import { QueryClient, QueryClientProvider } from "@tanstack/react-query";
import { Routes, Route, Navigate, useNavigate } from "react-router-dom";

import NotFound from "./pages/NotFound";
import { LoginForm } from "./components/auth/LoginForm";
import { AuthContext } from "./pages/Admin/context/AuthContext";

// Layouts for roles
import FranchiseLayout from "./pages/Franchise/Layout/FranchiseLayout";
import StaffLayout from "./pages/Staff/Layout/StaffLayout";
import AdminLayout from "./pages/Admin/Layout/AdminLayout";
import RequiredPasswordChange from "./components/auth/RequiredPasswordChange";
import PasswordResetRequest from "./components/auth/PasswordResetRequest";
import PasswordResetConfirm from "./components/auth/PasswordResetConfirm";

const queryClient = new QueryClient();

const App = () => {
  const [isAuthenticated, setIsAuthenticated] = useState(false);
  const [user, setUser] = useState(null);
  const [loading, setLoading] = useState(true);

  const navigate = useNavigate();
  const { logout: clearSharedAuth } = useContext(AuthContext);

  const getRoleDisplayName = (role) => {
    switch (role) {
      case "admin":
        return "Admin User";
      case "franchise_head":
        return "Franchise Head";
      case "staff":
        return "Staff Member";
      default:
        return "User";
    }
  };

  // Restore session from localStorage
  useEffect(() => {
    const token = localStorage.getItem("token");
    const role = localStorage.getItem("role");
    const email = localStorage.getItem("email");
    const expiry = localStorage.getItem("expiry");

    if (token && role && email && expiry && Date.now() < +expiry) {
      setUser({
        name: getRoleDisplayName(role),
        role,
        email,
        token,
        passwordChangeRequired: localStorage.getItem("password_change_required") === "true",
      });
      setIsAuthenticated(true);
    } else {
      handleLogout(false);
    }
    setLoading(false);
  }, []);

  useEffect(() => {
    if (isAuthenticated && user) {
      const expiry = localStorage.getItem("expiry");
      if (expiry) {
        const remaining = +expiry - Date.now();
        const timer = setTimeout(() => handleLogout(), remaining);
        return () => clearTimeout(timer);
      }
    }
  }, [isAuthenticated, user]);

  const handleLoginSuccess = (credentials) => {
    const { token, role, email, passwordChangeRequired = false } = credentials;

    const userData = {
      name: getRoleDisplayName(role),
      role,
      email,
      token,
      passwordChangeRequired,
    };

    localStorage.setItem("token", token);
    localStorage.setItem("role", role);
    localStorage.setItem("email", email);
    localStorage.setItem("password_change_required", String(passwordChangeRequired));
    localStorage.setItem("expiry", Date.now() + 1000 * 60 * 60); // 1 hour

    setUser(userData);
    setIsAuthenticated(true);

    // Redirect based on role
    if (passwordChangeRequired) navigate("/must-change-password", { replace: true });
    else if (role === "admin") navigate("/admin/dashboard", { replace: true });
    else if (role === "franchise_head") navigate("/franchise/dashboard", { replace: true });
    else if (role === "staff") navigate("/staff/dashboard", { replace: true });
    else navigate("/login", { replace: true });
  };

  const handleLogout = (redirect = true) => {
    localStorage.clear();
    clearSharedAuth();
    setIsAuthenticated(false);
    setUser(null);

    if (redirect) navigate("/login", { replace: true });
  };

  const handleGoBack = () => navigate(-1);

  if (loading) {
    return (
      <div className="flex h-screen items-center justify-center">
        Loading...
      </div>
    );
  }

  // Protect routes by role
  const ProtectedRoute = ({ children, allowedRoles }) => {
    if (!isAuthenticated || !user) return <Navigate to="/login" replace />;
    if (user.passwordChangeRequired) return <Navigate to="/must-change-password" replace />;
    if (!allowedRoles.includes(user.role)) return <Navigate to="/login" replace />;
    return children;
  };

  return (
    <QueryClientProvider client={queryClient}>
      <TooltipProvider>
        <Toaster />
        <Sonner />

        <Routes>
          {/* Default route */}
          <Route path="/" element={<Navigate to="/login" replace />} />
          <Route path="/forgot-password" element={<PasswordResetRequest />} />
          <Route path="/reset-password" element={<PasswordResetConfirm />} />
          <Route
            path="/must-change-password"
            element={isAuthenticated && user?.passwordChangeRequired ? (
              <RequiredPasswordChange onComplete={() => {
                const nextUser = { ...user, passwordChangeRequired: false };
                localStorage.setItem("password_change_required", "false");
                setUser(nextUser);
                navigate(user.role === "admin" ? "/admin/dashboard" : user.role === "franchise_head" ? "/franchise/dashboard" : "/staff/dashboard", { replace: true });
              }} />
            ) : <Navigate to="/login" replace />}
          />

          {/* Login route */}
          <Route
            path="/login"
            element={
              !isAuthenticated ? (
                <LoginForm onLogin={handleLoginSuccess} />
              ) : (
                <Navigate
                  to={
                    user?.role === "admin"
                      ? "/admin/dashboard"
                      : user?.role === "franchise_head"
                      ? "/franchise/dashboard"
                      : "/staff/dashboard"
                  }
                  replace
                />
              )
            }
          />

          {/* Admin routes */}
          <Route
            path="/admin/*"
            element={
              <ProtectedRoute allowedRoles={["admin"]}>
                <AdminLayout
                  user={user}
                  onLogout={handleLogout}
                  onGoBack={handleGoBack}
                />
              </ProtectedRoute>
            }
          />

          {/* Franchise Head routes */}
          <Route
            path="/franchise/*"
            element={
              <ProtectedRoute allowedRoles={["franchise_head"]}>
                <FranchiseLayout
                  user={user}
                  onLogout={handleLogout}
                  onGoBack={handleGoBack}
                  email_user={user?.email}
                />
              </ProtectedRoute>
            }
          />

          {/* Staff routes */}
          <Route
            path="/staff/*"
            element={
              <ProtectedRoute allowedRoles={["staff"]}>
                <StaffLayout
                  user={user}
                  onLogout={handleLogout}
                  onGoBack={handleGoBack}
                />
              </ProtectedRoute>
            }
          />

          {/* Not Found */}
          <Route path="/not-found" element={<NotFound />} />
          <Route path="*" element={<Navigate to="/not-found" replace />} />
        </Routes>
      </TooltipProvider>
    </QueryClientProvider>
  );
};

export default App;
