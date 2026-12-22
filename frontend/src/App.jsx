import { BrowserRouter, Routes, Route } from "react-router-dom";
import { AuthProvider } from "./context/AuthContext";

import Home from "./pages/Home";
import Register from "./pages/auth/Register";
import Login from "./pages/auth/Login";

import Dashboard from "./pages/student/Dashboard";
import ExploreCourses from "./pages/student/ExploreCourses";
import CourseDetails from "./pages/student/CourseDetails";
import TakeQuiz from "./pages/student/TakeQuiz";

import AdminDashboard from "./pages/admin/AdminDashboard";
import MentorDashboard from "./pages/mentor/MentorDashboard";
import SubmissionDetails from "./pages/mentor/SubmissionDetails";

import ProtectedRoute from "./components/common/ProtectedRoute";
import MainLayout from "./layouts/MainLayout";
import NotFound from "./pages/NotFound";

function App() {
  return (
    <AuthProvider>
      <BrowserRouter>
        <Routes>
          {/* Public Routes */}
          <Route
            path="/"
            element={
              <MainLayout>
                <Home />
              </MainLayout>
            }
          />

          <Route path="/register" element={<Register />} />
          <Route path="/login" element={<Login />} />

          {/* Student Routes */}
          <Route
            path="/dashboard"
            element={
              <ProtectedRoute studentOnly>
                <Dashboard />
              </ProtectedRoute>
            }
          />

          <Route
            path="/explore-courses"
            element={
              <ProtectedRoute studentOnly>
                <ExploreCourses />
              </ProtectedRoute>
            }
          />

          <Route
            path="/courses/:courseId"
            element={
              <ProtectedRoute studentOnly>
                <CourseDetails />
              </ProtectedRoute>
            }
          />

          <Route
            path="/quizzes/:quizId"
            element={
              <ProtectedRoute studentOnly>
                <TakeQuiz />
              </ProtectedRoute>
            }
          />

          {/* Mentor Route */}
          <Route
            path="/mentor-dashboard"
            element={
              <ProtectedRoute mentorOnly>
                <MentorDashboard />
              </ProtectedRoute>
            }
          />
          <Route
            path="/mentor/assignments/:assignmentId/submissions/:submissionId"
            element={
              <ProtectedRoute mentorOnly>
                <SubmissionDetails />
              </ProtectedRoute>
            }
          />
          {/* Admin Route */}
          <Route
            path="/admin-dashboard"
            element={
              <ProtectedRoute adminOnly>
                <AdminDashboard />
              </ProtectedRoute>
            }
          />

          {/* 404 Route */}
          <Route path="*" element={<NotFound />} />
        </Routes>
      </BrowserRouter>
    </AuthProvider>
  );
}

export default App;
