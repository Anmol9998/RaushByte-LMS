import { Navigate } from "react-router-dom";
import { useAuth } from "../../context/AuthContext";

function ProtectedRoute({
  children,
  adminOnly = false,
  mentorOnly = false,
  studentOnly = false,
}) {
  const { isAuthenticated, isAdmin, isMentor, isStudent } = useAuth();

  if (!isAuthenticated) {
    return <Navigate to="/login" replace />;
  }

  // Redirect users to their correct dashboard.
  const dashboardPath = isAdmin
    ? "/admin-dashboard"
    : isMentor
      ? "/mentor-dashboard"
      : "/dashboard";

  if (adminOnly && !isAdmin) {
    return <Navigate to={dashboardPath} replace />;
  }

  if (mentorOnly && !isMentor) {
    return <Navigate to={dashboardPath} replace />;
  }

  if (studentOnly && !isStudent) {
    return <Navigate to={dashboardPath} replace />;
  }

  return children;
}

export default ProtectedRoute;
