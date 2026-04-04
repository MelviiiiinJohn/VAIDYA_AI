import React from 'react';
import { Link, Routes, Route, useLocation } from 'react-router-dom';
import { AuthProvider, useAuth } from './context/AuthContext';
import Assessment from './pages/Assessment';
import Query from './pages/Query';
import Results from './pages/Results';
import HerbSearch from './pages/HerbSearch';
import DietLifestyle from './pages/DietLifestyle';
import Login from './pages/Login';
import History from './pages/History';
import ProtectedRoute from './components/ProtectedRoute';

const LeafIcon = () => (
  <svg width="24" height="24" viewBox="0 0 24 24" fill="none" xmlns="http://www.w3.org/2000/svg">
    <path d="M12 2C12 2 12 6 16 10C20 14 22 22 12 22C2 22 4 14 8 10C12 6 12 2 12 2Z" fill="#D4A017" stroke="#1B4332" strokeWidth="1.5" strokeLinecap="round" strokeLinejoin="round"/>
    <path d="M12 22V10" stroke="#1B4332" strokeWidth="1.5" strokeLinecap="round" strokeLinejoin="round"/>
  </svg>
);

const NavLink = ({ to, children }) => {
  const location = useLocation();
  const active = location.pathname === to || (to === '/query' && location.pathname === '/');
  return (
    <Link
      to={to}
      style={{
        padding: '0.6rem 1rem',
        textDecoration: 'none',
        fontSize: '0.95rem',
        fontWeight: 500,
        color: active ? '#1B4332' : '#6B705C',
        position: 'relative',
        transition: 'color 0.2s ease',
      }}
    >
      {children}
      {active && (
        <div style={{
          position: 'absolute',
          bottom: '0',
          left: '1rem',
          right: '1rem',
          height: '2px',
          backgroundColor: '#D4A017',
          borderRadius: '2px'
        }} />
      )}
    </Link>
  );
};

const AuthButton = () => {
  const { user, signOut } = useAuth();
  if (user) {
    return (
      <button
        onClick={signOut}
        style={{
          padding: '0.5rem 1.25rem',
          borderRadius: '999px',
          border: '2px solid #E5E5E0',
          background: 'transparent',
          color: '#1B4332',
          fontSize: '0.85rem',
          fontWeight: 600,
          cursor: 'pointer',
          transition: 'all 0.2s'
        }}
        onMouseEnter={(e) => { e.target.style.borderColor = '#DC2626'; e.target.style.color = '#DC2626'; }}
        onMouseLeave={(e) => { e.target.style.borderColor = '#E5E5E0'; e.target.style.color = '#1B4332'; }}
      >
        Sign Out
      </button>
    );
  }
  return <NavLink to="/login">Login</NavLink>;
};

function AppContent() {
  return (
    <div style={{ minHeight: '100vh', backgroundColor: '#FAFAF8', color: '#1B4332' }}>
      <header
        style={{
          position: 'sticky',
          top: 0,
          zIndex: 50,
          background: 'rgba(250, 250, 248, 0.85)',
          backdropFilter: 'blur(12px)',
          borderBottom: '1px solid #E5E5E0'
        }}
      >
        <div
          style={{
            maxWidth: '1200px',
            margin: '0 auto',
            padding: '1rem 2rem',
            display: 'flex',
            alignItems: 'center',
            justifyContent: 'space-between'
          }}
        >
          <div style={{ display: 'flex', alignItems: 'center', gap: '0.75rem' }}>
            <LeafIcon />
            <div>
              <div style={{ fontWeight: 700, fontSize: '1.2rem', letterSpacing: '-0.02em', color: '#1B4332' }}>Vaidya AI</div>
              <div style={{ fontSize: '0.7rem', color: '#D4A017', fontWeight: 600, textTransform: 'uppercase', letterSpacing: '0.05em' }}>Ayurvedic Intelligence</div>
            </div>
          </div>
          <nav style={{ display: 'flex', alignItems: 'center', gap: '0.5rem' }}>
            <NavLink to="/assessment">Assessment</NavLink>
            <NavLink to="/query">Talk to Vaidya</NavLink>
            <NavLink to="/results">Results</NavLink>
            <NavLink to="/herbs">Herb Database</NavLink>
            <NavLink to="/diet">Lifestyle</NavLink>
            <NavLink to="/history">History</NavLink>
            <AuthButton />
          </nav>
        </div>
      </header>

      <main
        style={{
          maxWidth: '1000px',
          margin: '0 auto',
          padding: '3rem 2rem'
        }}
      >
        <Routes>
          <Route path="/" element={<Query />} />
          <Route path="/login" element={<Login />} />
          <Route path="/assessment" element={<Assessment />} />
          <Route path="/query" element={<ProtectedRoute><Query /></ProtectedRoute>} />
          <Route path="/results" element={<ProtectedRoute><Results /></ProtectedRoute>} />
          <Route path="/herbs" element={<HerbSearch />} />
          <Route path="/diet" element={<DietLifestyle />} />
          <Route path="/history" element={<ProtectedRoute><History /></ProtectedRoute>} />
        </Routes>
      </main>
      
      <footer style={{ padding: '4rem 2rem', borderTop: '1px solid #E5E5E0', textAlign: 'center', color: '#A5A58D', fontSize: '0.85rem' }}>
        <p>&copy; 2026 Vaidya AI. Grounded in Classical Ayurveda.</p>
      </footer>
    </div>
  );
}

export default function App() {
  return (
    <AuthProvider>
      <AppContent />
    </AuthProvider>
  );
}

