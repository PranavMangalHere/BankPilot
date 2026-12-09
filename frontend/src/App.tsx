import { BrowserRouter, Routes, Route } from 'react-router-dom';
import { AuthProvider } from './context/AuthContext';
import Navbar from './components/Navbar';
import ProtectedRoute from './components/ProtectedRoute';
import Home from './pages/Home';
import Login from './pages/Login';
import ProfileCreate from './pages/ProfileCreate';
import ProfileEdit from './pages/ProfileEdit';
import LoanApplication from './pages/LoanApplication';
import Dashboard from './pages/Dashboard';
import Notifications from './pages/Notifications';
import Branches from './pages/Branches';
import MyBookings from './pages/MyBookings';
import ChatWidget from './components/ChatWidget';

function App() {
  return (
    <BrowserRouter>
      <AuthProvider>
        <Navbar />
        <Routes>
          <Route path="/" element={<Home />} />
          <Route path="/login" element={<Login />} />
          <Route element={<ProtectedRoute />}>
            <Route path="/profile/create" element={<ProfileCreate />} />
            <Route path="/profile/edit" element={<ProfileEdit />} />
            <Route path="/loans/apply" element={<LoanApplication />} />
            <Route path="/dashboard" element={<Dashboard />} />
            <Route path="/notifications" element={<Notifications />} />
            <Route path="/branches" element={<Branches />} />
            <Route path="/bookings" element={<MyBookings />} />
          </Route>
        </Routes>
        <ChatWidget />
      </AuthProvider>
    </BrowserRouter>
  );
}

export default App;
