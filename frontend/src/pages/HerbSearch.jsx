import React, { useState, useEffect } from 'react';
import client from '../api/client';

const DoshaBadge = ({ dosha }) => {
  const getColors = (d) => {
    const low = d.toLowerCase();
    if (low.includes('vata')) return { bg: '#F5F3FF', text: '#7C3AED', border: '#DDD6FE' };
    if (low.includes('pitta')) return { bg: '#FFF7ED', text: '#EA580C', border: '#FFEDD5' };
    if (low.includes('kapha')) return { bg: '#F0FDF4', text: '#16A34A', border: '#DCFCE7' };
    return { bg: '#F9FAFB', text: '#6B7280', border: '#E5E7EB' };
  };
  const { bg, text, border } = getColors(dosha);
  return (
    <span style={{ 
      padding: '0.4rem 1rem', 
      borderRadius: '999px', 
      backgroundColor: bg, 
      color: text, 
      border: `1px solid ${border}`,
      fontSize: '0.85rem', 
      fontWeight: 700,
      display: 'inline-flex',
      alignItems: 'center',
      gap: '0.4rem'
    }}>
      <span style={{ width: '8px', height: '8px', borderRadius: '50%', backgroundColor: text }} />
      {dosha}
    </span>
  );
};

export default function HerbSearch() {
  const [name, setName] = useState('');
  const [herb, setHerb] = useState(null);
  const [allHerbs, setAllHerbs] = useState([]);
  const [error, setError] = useState('');
  const [notFound, setNotFound] = useState(false);
  const [loading, setLoading] = useState(false);

  useEffect(() => {
    fetchHerbsList();
  }, []);

  const fetchHerbsList = async () => {
    try {
      const res = await client.get('/herbs');
      setAllHerbs(res.data.herbs || []);
    } catch (err) {
      console.error('Failed to fetch herbs list:', err);
    }
  };

  const onSubmit = async (e, manualName = null) => {
    if (e) e.preventDefault();
    const q = manualName || name.trim();
    if (!q) return;
    
    if (manualName) setName(manualName);
    
    setLoading(true);
    setError('');
    setNotFound(false);
    setHerb(null);
    try {
      const res = await client.get(`/herb/${encodeURIComponent(q)}`);
      setHerb(res.data);
    } catch (err) {
      if (err?.response?.status === 404) setNotFound(true);
      else {
        setError('Failed to fetch herb details.');
        console.error(err);
      }
    } finally {
      setLoading(false);
    }
  };

  return (
    <div style={{ maxWidth: '1000px', margin: '0 auto', paddingBottom: '6rem' }}>
      <div style={{ textAlign: 'center', margin: '4rem 0' }}>
        <h1 style={{ fontSize: '3rem', fontWeight: 900, color: '#1B4332', marginBottom: '1rem' }}>Herb Database</h1>
        <p style={{ color: '#6B705C', fontSize: '1.2rem' }}>Explore the healing properties of classical Ayurvedic herbs.</p>
      </div>

      <div style={{ marginBottom: '4rem' }}>
        <div style={{ fontSize: '0.9rem', fontWeight: 800, color: '#1B4332', marginBottom: '1.5rem', textTransform: 'uppercase', letterSpacing: '0.05em' }}>
          Classical Collection
        </div>
        <div style={{ display: 'flex', flexWrap: 'wrap', gap: '0.75rem' }}>
          {allHerbs.map((h) => (
            <div
              key={h}
              onClick={() => onSubmit(null, h)}
              style={{
                padding: '0.6rem 1.5rem',
                borderRadius: '999px',
                background: name === h ? '#1B4332' : 'white',
                color: name === h ? 'white' : '#1B4332',
                fontSize: '0.95rem',
                fontWeight: 600,
                cursor: 'pointer',
                border: `2px solid ${name === h ? '#1B4332' : '#F0F0EE'}`,
                transition: 'all 0.3s cubic-bezier(0.175, 0.885, 0.32, 1.275)',
                boxShadow: name === h ? '0 10px 20px rgba(27, 67, 50, 0.15)' : 'none'
              }}
              onMouseEnter={(e) => {
                if (name !== h) {
                  e.currentTarget.style.borderColor = '#1B4332';
                  e.currentTarget.style.transform = 'translateY(-2px)';
                }
              }}
              onMouseLeave={(e) => {
                if (name !== h) {
                  e.currentTarget.style.borderColor = '#F0F0EE';
                  e.currentTarget.style.transform = 'translateY(0)';
                }
              }}
            >
              {h}
            </div>
          ))}
        </div>
      </div>

      <div style={{ position: 'relative', marginBottom: '4rem' }}>
        <form onSubmit={onSubmit} style={{ display: 'flex', gap: '1rem', backgroundColor: 'white', padding: '0.75rem', borderRadius: '1.5rem', boxShadow: '0 20px 40px rgba(0,0,0,0.05)', border: '1px solid #F0F0EE' }}>
          <input
            value={name}
            onChange={(e) => setName(e.target.value)}
            placeholder="Search for an herb..."
            style={{
              flex: 1,
              padding: '1rem 1.5rem',
              borderRadius: '1rem',
              border: 'none',
              background: '#FAFAF8',
              color: '#1B4332',
              fontSize: '1.1rem',
              outline: 'none',
              fontWeight: 500
            }}
          />
          <button
            type="submit"
            disabled={loading || !name.trim()}
            style={{
              padding: '0.5rem 2.5rem',
              borderRadius: '1rem',
              border: 'none',
              background: loading || !name.trim() ? '#E5E5E0' : '#1B4332',
              color: 'white',
              fontWeight: 700,
              fontSize: '1rem',
              cursor: loading || !name.trim() ? 'default' : 'pointer',
              transition: 'all 0.3s'
            }}
          >
            {loading ? 'Searching...' : 'Search'}
          </button>
        </form>
      </div>

      {error && <div style={{ padding: '1.5rem', background: '#FEF2F2', borderRadius: '1.5rem', color: '#B91C1C', textAlign: 'center', marginBottom: '2rem' }}>{error}</div>}
      {notFound && <div style={{ padding: '3rem', background: '#F9FAFB', borderRadius: '1.5rem', color: '#6B7280', textAlign: 'center', marginBottom: '2rem' }}>Herb not found in our classical database.</div>}

      {herb && (
        <div style={{ 
          backgroundColor: 'white', 
          borderRadius: '3rem', 
          padding: '4rem', 
          boxShadow: '0 40px 80px rgba(27, 67, 50, 0.08)',
          border: '1px solid #F0F0EE'
        }}>
          <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'flex-start', marginBottom: '3rem' }}>
            <div>
              <h2 style={{ fontSize: '3.5rem', fontWeight: 900, color: '#1B4332', margin: '0 0 1rem 0' }}>{herb.name}</h2>
              <div style={{ display: 'flex', gap: '0.75rem', flexWrap: 'wrap' }}>
                {herb.related_doshas?.map(d => <DoshaBadge key={d} dosha={d} />)}
              </div>
            </div>
            <div style={{ backgroundColor: '#F5F0E8', padding: '1rem 2rem', borderRadius: '1rem', textAlign: 'center' }}>
              <div style={{ fontSize: '0.75rem', fontWeight: 800, color: '#D4A017', textTransform: 'uppercase', marginBottom: '0.25rem' }}>Type</div>
              <div style={{ fontSize: '1.25rem', fontWeight: 700, color: '#1B4332' }}>{herb.type}</div>
            </div>
          </div>

          <div style={{ display: 'grid', gridTemplateColumns: 'repeat(auto-fit, minmax(300px, 1fr))', gap: '3rem' }}>
            <div>
              <h3 style={{ fontSize: '1.1rem', fontWeight: 800, color: '#1B4332', marginBottom: '1.5rem', display: 'flex', alignItems: 'center', gap: '0.5rem' }}>
                <span style={{ fontSize: '1.5rem' }}>⚠️</span> Contraindications
              </h3>
              <div style={{ display: 'flex', flexWrap: 'wrap', gap: '0.75rem' }}>
                {herb.contraindications?.length ? herb.contraindications.map(c => (
                  <span key={c} style={{
                    background: '#FEF2F2',
                    color: '#B91C1C',
                    padding: '0.5rem 1rem',
                    borderRadius: '0.75rem',
                    fontSize: '0.9rem',
                    fontWeight: 600,
                    border: '1px solid #FEE2E2'
                  }}>
                    {c}
                  </span>
                )) : <span style={{ color: '#6B705C', fontWeight: 500 }}>None known</span>}
              </div>
            </div>

            <div>
              <h3 style={{ fontSize: '1.1rem', fontWeight: 800, color: '#1B4332', marginBottom: '1.5rem', display: 'flex', alignItems: 'center', gap: '0.5rem' }}>
                <span style={{ fontSize: '1.5rem' }}>📜</span> Classical Sources
              </h3>
              {herb.sources?.length ? (
                <div style={{ display: 'flex', flexDirection: 'column', gap: '0.75rem' }}>
                  {herb.sources.map(s => (
                    <div key={s} style={{ 
                      padding: '1rem', 
                      background: '#F9FAFB', 
                      borderRadius: '1rem', 
                      fontSize: '1rem', 
                      color: '#4B5563',
                      fontWeight: 500,
                      border: '1px solid #F3F4F6'
                    }}>
                      {s}
                    </div>
                  ))}
                </div>
              ) : <div style={{ color: '#6B705C', fontWeight: 500 }}>No classical sources listed</div>}
            </div>
          </div>
        </div>
      )}
    </div>
  );
}

