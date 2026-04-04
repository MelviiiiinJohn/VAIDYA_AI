import React, { useState } from 'react';
import { useNavigate } from 'react-router-dom';
import { useAuth } from '../context/AuthContext';

export default function Login() {
  const [email, setEmail] = useState('');
  const [password, setPassword] = useState('');
  const [error, setError] = useState('');
  const [message, setMessage] = useState('');
  const [loading, setLoading] = useState(false);
  const [isSignUp, setIsSignUp] = useState(false);
  const { signIn, signUp } = useAuth();
  const navigate = useNavigate();

  const handleSubmit = async (e) => {
    e.preventDefault();
    setError('');
    setMessage('');
    setLoading(true);

    try {
      if (isSignUp) {
        await signUp(email, password);
        setMessage('Check your email for a confirmation link.');
      } else {
        await signIn(email, password);
        navigate('/query');
      }
    } catch (err) {
      setError(err.message || 'Authentication failed.');
    } finally {
      setLoading(false);
    }
  };

  return (
    <div style={{ maxWidth: '420px', margin: '4rem auto', textAlign: 'center' }}>
      <div style={{
        fontSize: '3rem',
        marginBottom: '0.5rem'
      }}>🌿</div>
      <h1 style={{
        fontSize: '2rem',
        fontWeight: 900,
        color: '#1B4332',
        marginBottom: '0.5rem'
      }}>
        {isSignUp ? 'Create Account' : 'Welcome Back'}
      </h1>
      <p style={{ color: '#6B705C', marginBottom: '2.5rem', fontSize: '0.95rem' }}>
        {isSignUp ? 'Start your Ayurvedic wellness journey' : 'Sign in to your Vaidya AI account'}
      </p>

      <form onSubmit={handleSubmit} style={{ display: 'flex', flexDirection: 'column', gap: '1.25rem' }}>
        <input
          type="email"
          placeholder="Email address"
          value={email}
          onChange={(e) => setEmail(e.target.value)}
          required
          style={{
            padding: '1rem 1.25rem',
            borderRadius: '1rem',
            border: '2px solid #E5E5E0',
            backgroundColor: '#FAFAF8',
            fontSize: '1rem',
            color: '#1B4332',
            outline: 'none',
            transition: 'border-color 0.2s'
          }}
          onFocus={(e) => e.target.style.borderColor = '#D4A017'}
          onBlur={(e) => e.target.style.borderColor = '#E5E5E0'}
        />
        <input
          type="password"
          placeholder="Password"
          value={password}
          onChange={(e) => setPassword(e.target.value)}
          required
          minLength={6}
          style={{
            padding: '1rem 1.25rem',
            borderRadius: '1rem',
            border: '2px solid #E5E5E0',
            backgroundColor: '#FAFAF8',
            fontSize: '1rem',
            color: '#1B4332',
            outline: 'none',
            transition: 'border-color 0.2s'
          }}
          onFocus={(e) => e.target.style.borderColor = '#D4A017'}
          onBlur={(e) => e.target.style.borderColor = '#E5E5E0'}
        />

        {error && (
          <div style={{
            padding: '0.75rem 1rem',
            borderRadius: '0.75rem',
            background: '#FEE2E2',
            color: '#DC2626',
            fontSize: '0.9rem',
            fontWeight: 600
          }}>
            {error}
          </div>
        )}

        {message && (
          <div style={{
            padding: '0.75rem 1rem',
            borderRadius: '0.75rem',
            background: '#ECFDF5',
            color: '#16A34A',
            fontSize: '0.9rem',
            fontWeight: 600
          }}>
            {message}
          </div>
        )}

        <button
          type="submit"
          disabled={loading}
          style={{
            padding: '1rem',
            borderRadius: '999px',
            border: 'none',
            background: loading ? '#A5A58D' : 'linear-gradient(135deg, #1B4332, #2D6A4F)',
            color: 'white',
            fontSize: '1rem',
            fontWeight: 700,
            cursor: loading ? 'not-allowed' : 'pointer',
            transition: 'transform 0.15s, box-shadow 0.15s',
            boxShadow: '0 4px 15px rgba(27, 67, 50, 0.3)'
          }}
          onMouseEnter={(e) => { if (!loading) e.target.style.transform = 'scale(1.02)'; }}
          onMouseLeave={(e) => { e.target.style.transform = 'scale(1)'; }}
        >
          {loading ? 'Please wait...' : isSignUp ? 'Create Account' : 'Sign In'}
        </button>
      </form>

      <p style={{ marginTop: '2rem', color: '#6B705C', fontSize: '0.9rem' }}>
        {isSignUp ? 'Already have an account?' : "Don't have an account?"}{' '}
        <span
          onClick={() => { setIsSignUp(!isSignUp); setError(''); setMessage(''); }}
          style={{ color: '#1B4332', fontWeight: 700, cursor: 'pointer', textDecoration: 'underline' }}
        >
          {isSignUp ? 'Sign In' : 'Sign Up'}
        </span>
      </p>
    </div>
  );
}
