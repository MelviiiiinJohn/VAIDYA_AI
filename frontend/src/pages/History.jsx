import React, { useState, useEffect } from 'react';
import { useNavigate } from 'react-router-dom';
import supabase from '../lib/supabase';

export default function History() {
  const [records, setRecords] = useState([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState('');
  const navigate = useNavigate();

  useEffect(() => {
    const fetchHistory = async () => {
      try {
        const { data: { user } } = await supabase.auth.getUser();
        if (!user) {
          setError('Please sign in to view history.');
          setLoading(false);
          return;
        }

        const { data, error: fetchErr } = await supabase
          .from('recommendations')
          .select('*')
          .eq('user_id', user.id)
          .order('created_at', { ascending: false });

        if (fetchErr) throw fetchErr;
        setRecords(data || []);
      } catch (err) {
        console.error('History fetch failed:', err);
        setError('Failed to load history.');
      } finally {
        setLoading(false);
      }
    };

    fetchHistory();
  }, []);

  if (loading) {
    return (
      <div style={{ textAlign: 'center', padding: '6rem 2rem', color: '#6B705C' }}>
        <div style={{ fontSize: '2rem', marginBottom: '1rem' }}>⏳</div>
        Loading your consultation history...
      </div>
    );
  }

  if (error) {
    return (
      <div style={{ maxWidth: '600px', margin: '6rem auto', textAlign: 'center' }}>
        <div style={{ fontSize: '2rem', marginBottom: '1rem' }}>⚠️</div>
        <p style={{ color: '#6B705C', marginBottom: '2rem' }}>{error}</p>
        <button
          onClick={() => navigate('/login')}
          style={{
            padding: '0.75rem 2rem',
            background: '#1B4332',
            color: 'white',
            border: 'none',
            borderRadius: '999px',
            fontWeight: 700,
            cursor: 'pointer'
          }}
        >
          Sign In
        </button>
      </div>
    );
  }

  if (records.length === 0) {
    return (
      <div style={{ maxWidth: '600px', margin: '6rem auto', textAlign: 'center' }}>
        <div style={{ fontSize: '3rem', marginBottom: '1rem' }}>📭</div>
        <h2 style={{ fontSize: '1.5rem', fontWeight: 800, color: '#1B4332', marginBottom: '0.5rem' }}>No Consultations Yet</h2>
        <p style={{ color: '#6B705C', marginBottom: '2rem' }}>Start a consultation to see your history here.</p>
        <button
          onClick={() => navigate('/query')}
          style={{
            padding: '0.75rem 2rem',
            background: 'linear-gradient(135deg, #1B4332, #2D6A4F)',
            color: 'white',
            border: 'none',
            borderRadius: '999px',
            fontWeight: 700,
            cursor: 'pointer'
          }}
        >
          Talk to Vaidya
        </button>
      </div>
    );
  }

  return (
    <div style={{ maxWidth: '1000px', margin: '2rem auto', paddingBottom: '4rem' }}>
      <div style={{ textAlign: 'center', marginBottom: '3rem' }}>
        <span style={{
          padding: '0.35rem 0.85rem',
          borderRadius: '999px',
          backgroundColor: '#F5F0E8',
          color: '#D4A017',
          fontSize: '0.8rem',
          fontWeight: 700,
          textTransform: 'uppercase',
          letterSpacing: '0.05em'
        }}>
          Past Consultations
        </span>
        <h1 style={{ fontSize: '2.5rem', fontWeight: 900, color: '#1B4332', marginTop: '1rem' }}>
          Your History
        </h1>
        <p style={{ color: '#6B705C', fontSize: '0.95rem' }}>
          {records.length} consultation{records.length !== 1 ? 's' : ''} on record
        </p>
      </div>

      <div style={{ display: 'grid', gap: '1.5rem' }}>
        {records.map((rec, i) => {
          const result = rec.result || {};
          const date = new Date(rec.created_at);
          const formattedDate = date.toLocaleDateString('en-IN', {
            day: 'numeric', month: 'short', year: 'numeric'
          });
          const formattedTime = date.toLocaleTimeString('en-IN', {
            hour: '2-digit', minute: '2-digit'
          });

          return (
            <div
              key={rec.id || i}
              style={{
                background: 'white',
                borderRadius: '2rem',
                padding: '2rem 2.5rem',
                border: '1px solid #F0F0EE',
                boxShadow: '0 4px 15px rgba(27, 67, 50, 0.04)',
                cursor: 'pointer',
                transition: 'transform 0.15s, box-shadow 0.15s'
              }}
              onClick={() => navigate('/results', { state: { result: result } })}
              onMouseEnter={(e) => {
                e.currentTarget.style.transform = 'translateY(-2px)';
                e.currentTarget.style.boxShadow = '0 8px 25px rgba(27, 67, 50, 0.08)';
              }}
              onMouseLeave={(e) => {
                e.currentTarget.style.transform = 'translateY(0)';
                e.currentTarget.style.boxShadow = '0 4px 15px rgba(27, 67, 50, 0.04)';
              }}
            >
              <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'flex-start', marginBottom: '1rem' }}>
                <div>
                  <div style={{ fontSize: '0.8rem', color: '#6B705C', marginBottom: '0.5rem' }}>
                    {formattedDate} • {formattedTime}
                  </div>
                  <h3 style={{ margin: 0, fontSize: '1.15rem', fontWeight: 700, color: '#1B4332' }}>
                    {rec.symptoms || 'No symptoms recorded'}
                  </h3>
                </div>
                <div style={{ display: 'flex', gap: '0.5rem', flexShrink: 0 }}>
                  {rec.prakriti && (
                    <span style={{
                      padding: '0.3rem 0.75rem',
                      borderRadius: '999px',
                      fontSize: '0.75rem',
                      fontWeight: 700,
                      textTransform: 'uppercase',
                      background: rec.prakriti.toLowerCase().includes('vata') ? '#F3E8FF'
                        : rec.prakriti.toLowerCase().includes('pitta') ? '#FFF7ED'
                        : rec.prakriti.toLowerCase().includes('kapha') ? '#ECFDF5'
                        : '#F5F0E8',
                      color: rec.prakriti.toLowerCase().includes('vata') ? '#7C3AED'
                        : rec.prakriti.toLowerCase().includes('pitta') ? '#EA580C'
                        : rec.prakriti.toLowerCase().includes('kapha') ? '#16A34A'
                        : '#1B4332'
                    }}>
                      {rec.prakriti}
                    </span>
                  )}
                  {result.severity_level && (
                    <span style={{
                      padding: '0.3rem 0.75rem',
                      borderRadius: '999px',
                      fontSize: '0.75rem',
                      fontWeight: 700,
                      textTransform: 'uppercase',
                      background: '#F1F7F4',
                      color: '#1B4332'
                    }}>
                      {String(result.severity_level)}
                    </span>
                  )}
                </div>
              </div>

              <div style={{ display: 'flex', gap: '0.75rem', flexWrap: 'wrap', alignItems: 'center' }}>
                {result.dosha_imbalance && (
                  <span style={{ fontSize: '0.85rem', color: '#6B705C' }}>
                    Dosha: <strong style={{ color: '#1B4332' }}>{String(result.dosha_imbalance)}</strong>
                  </span>
                )}
                {result.recommendations?.length > 0 && (
                  <span style={{ fontSize: '0.85rem', color: '#6B705C' }}>
                    Herbs: <strong style={{ color: '#1B4332' }}>
                      {result.recommendations.slice(0, 3).map(h => String(h?.name || '')).filter(Boolean).join(', ')}
                    </strong>
                  </span>
                )}
                <span style={{ marginLeft: 'auto', fontSize: '0.85rem', color: '#D4A017', fontWeight: 600 }}>
                  View Details →
                </span>
              </div>
            </div>
          );
        })}
      </div>
    </div>
  );
}
