import React, { useState } from 'react';
import { useNavigate } from 'react-router-dom';
import client from '../api/client';

const DoshaCard = ({ type, description, selected, onClick }) => {
  const colors = {
    Vata: { main: '#7C3AED', bg: '#F1F0FF' },
    Pitta: { main: '#EA580C', bg: '#FFF7ED' },
    Kapha: { main: '#16A34A', bg: '#F0FDF4' }
  };
  const color = colors[type];
  
  return (
    <div 
      onClick={onClick}
      onMouseEnter={(e) => {
        e.currentTarget.style.transform = 'translateY(-5px)';
        e.currentTarget.style.boxShadow = `0 15px 30px ${color.main}15`;
      }}
      onMouseLeave={(e) => {
        e.currentTarget.style.transform = selected ? 'translateY(-2px)' : 'translateY(0)';
        e.currentTarget.style.boxShadow = selected ? `0 8px 20px ${color.main}20` : 'none';
      }}
      style={{
        flex: 1,
        minWidth: '200px',
        padding: '2rem',
        borderRadius: '2rem',
        border: `3px solid ${selected ? color.main : 'transparent'}`,
        backgroundColor: selected ? 'white' : '#F5F0E8',
        cursor: 'pointer',
        transition: 'all 0.4s cubic-bezier(0.175, 0.885, 0.32, 1.275)',
        display: 'flex',
        flexDirection: 'column',
        alignItems: 'center',
        textAlign: 'center',
        boxShadow: selected ? `0 8px 20px ${color.main}20` : 'none',
        transform: selected ? 'translateY(-2px)' : 'none',
        position: 'relative',
        overflow: 'hidden'
      }}
    >
      <div style={{ 
        width: '3.5rem', 
        height: '3.5rem', 
        borderRadius: '50%', 
        backgroundColor: `${color.main}15`, 
        marginBottom: '1.25rem',
        display: 'flex',
        alignItems: 'center',
        justifyContent: 'center',
        fontSize: '1.75rem'
      }}>
        {type === 'Vata' ? '💨' : type === 'Pitta' ? '🔥' : '💧'}
      </div>
      <div style={{ fontWeight: 800, color: '#1B4332', fontSize: '1.2rem', marginBottom: '0.5rem' }}>{type}</div>
      <div style={{ fontSize: '0.9rem', color: '#6B705C', lineHeight: 1.5 }}>{description}</div>
      {selected && <div style={{ position: 'absolute', bottom: 0, left: 0, right: 0, height: '4px', backgroundColor: color.main }} />}
    </div>
  );
};

export default function Query() {
  const [symptoms, setSymptoms] = useState('');
  const [prakritiType, setPrakritiType] = useState('Vata');
  const [language, setLanguage] = useState('en');
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState('');
  const navigate = useNavigate();

  const handleSubmit = async (e) => {
    e.preventDefault();
    if (!symptoms.trim()) return;
    setLoading(true);
    setError('');
    try {
      const res = await client.post('/recommend', {
        symptoms,
        prakriti_type: prakritiType.toLowerCase(),
        language
      });
      navigate('/results', { state: { result: res.data } });
    } catch (err) {
      console.error(err);
      setError('Connection issues. Please ensure the backend is running.');
    } finally {
      setLoading(false);
    }
  };

  return (
    <div style={{ maxWidth: '1000px', margin: '0 auto', paddingBottom: '6rem' }}>
      <div style={{ textAlign: 'center', padding: '6rem 0 4rem' }}>
        <h1 style={{ 
          fontSize: '4rem', 
          fontWeight: 900, 
          letterSpacing: '-0.04em', 
          color: '#1B4332', 
          marginBottom: '1.5rem',
          lineHeight: 1
        }}>
          Describe how you feel,<br/>
          <span style={{ 
            background: 'linear-gradient(120deg, #D4A017 0%, #E9C46A 100%)',
            WebkitBackgroundClip: 'text',
            WebkitTextFillColor: 'transparent'
          }}>in your own words.</span>
        </h1>
        <p style={{ fontSize: '1.3rem', color: '#6B705C', maxWidth: '600px', margin: '0 auto', opacity: 0.9 }}>
          Bridging ancient wisdom with artificial intelligence for your personalized wellness.
        </p>
      </div>

      <div style={{ 
        backgroundColor: 'white', 
        padding: '4rem', 
        borderRadius: '3rem', 
        boxShadow: '0 40px 80px rgba(27, 67, 50, 0.06)',
        border: '1px solid #F0F0EE',
        position: 'relative'
      }}>
        <form onSubmit={handleSubmit} style={{ display: 'flex', flexDirection: 'column', gap: '3.5rem' }}>
          <div>
            <label style={{ display: 'block', fontSize: '1.1rem', fontWeight: 800, color: '#1B4332', marginBottom: '1.25rem' }}>
              What symptoms are you experiencing?
            </label>
            <div style={{ position: 'relative' }}>
              <textarea
                value={symptoms}
                onChange={(e) => setSymptoms(e.target.value)}
                placeholder="I've been feeling a bit sluggish lately, especially in the mornings..."
                style={{
                  width: '100%',
                  minHeight: '200px',
                  borderRadius: '2rem',
                  border: '2px solid #F5F0E8',
                  padding: '2rem',
                  background: '#FAFAF8',
                  color: '#1B4332',
                  fontSize: '1.15rem',
                  outline: 'none',
                  transition: 'all 0.3s cubic-bezier(0.4, 0, 0.2, 1)',
                  fontFamily: 'inherit',
                  lineHeight: 1.6,
                  resize: 'none',
                  boxSizing: 'border-box'
                }}
                onFocus={(e) => {
                  e.target.style.borderColor = '#1B4332';
                  e.target.style.backgroundColor = 'white';
                  e.target.style.boxShadow = '0 15px 30px rgba(27, 67, 50, 0.05)';
                }}
                onBlur={(e) => {
                  e.target.style.borderColor = '#F5F0E8';
                  e.target.style.backgroundColor = '#FAFAF8';
                  e.target.style.boxShadow = 'none';
                }}
              />
            </div>
          </div>

          <div>
            <label style={{ display: 'block', fontSize: '1.1rem', fontWeight: 800, color: '#1B4332', marginBottom: '1.5rem' }}>
              Your body constitution (Prakriti)
            </label>
            <div style={{ display: 'flex', gap: '1.5rem', flexWrap: 'wrap' }}>
              <DoshaCard 
                type="Vata" 
                description="Creative, quick, but prone to anxiety." 
                selected={prakritiType === 'Vata'} 
                onClick={() => setPrakritiType('Vata')}
              />
              <DoshaCard 
                type="Pitta" 
                description="Focused, intelligent, but prone to heat." 
                selected={prakritiType === 'Pitta'} 
                onClick={() => setPrakritiType('Pitta')}
              />
              <DoshaCard 
                type="Kapha" 
                description="Calm, loyal, but prone to sluggishness." 
                selected={prakritiType === 'Kapha'} 
                onClick={() => setPrakritiType('Kapha')}
              />
            </div>
          </div>

          <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', flexWrap: 'wrap', gap: '2rem', borderTop: '1px solid #F0F0EE', paddingTop: '3rem' }}>
            <div style={{ display: 'flex', gap: '1rem' }}>
              {['en', 'hi'].map((l) => (
                <button 
                  key={l}
                  type="button"
                  onClick={() => setLanguage(l)}
                  style={{
                    padding: '0.75rem 1.5rem',
                    borderRadius: '1rem',
                    border: '2px solid',
                    borderColor: language === l ? '#1B4332' : '#E5E5E0',
                    background: language === l ? '#1B4332' : 'white',
                    color: language === l ? 'white' : '#1B4332',
                    cursor: 'pointer',
                    fontSize: '0.95rem',
                    fontWeight: 700,
                    transition: 'all 0.3s ease',
                    display: 'flex',
                    alignItems: 'center',
                    gap: '0.5rem'
                  }}
                >
                  <span>{l === 'en' ? '🇺🇸' : '🇮🇳'}</span>
                  <span>{l === 'en' ? 'English' : 'Hindi'}</span>
                </button>
              ))}
            </div>

            <button
              type="submit"
              disabled={loading || !symptoms.trim()}
              style={{
                padding: '1.25rem 3.5rem',
                borderRadius: '999px',
                border: 'none',
                background: loading || !symptoms.trim() ? '#E5E5E0' : 'linear-gradient(135deg, #1B4332, #2D6A4F)',
                color: 'white',
                cursor: loading || !symptoms.trim() ? 'default' : 'pointer',
                fontWeight: 800,
                fontSize: '1.1rem',
                transition: 'all 0.3s cubic-bezier(0.34, 1.56, 0.64, 1)',
                boxShadow: symptoms.trim() ? '0 20px 40px rgba(27, 67, 50, 0.2)' : 'none'
              }}
              onMouseEnter={(e) => { if (!loading && symptoms.trim()) e.currentTarget.style.transform = 'scale(1.05)'; }}
              onMouseLeave={(e) => { e.currentTarget.style.transform = 'scale(1)'; }}
            >
              {loading ? 'Consulting Vaidya...' : 'Consult Vaidya AI'}
            </button>
          </div>
          
          {error && (
            <div style={{ 
              padding: '1.5rem', 
              background: '#FEF2F2', 
              border: '2px solid #FECACA', 
              borderRadius: '1.5rem', 
              color: '#B91C1C', 
              fontSize: '1rem', 
              textAlign: 'center',
              fontWeight: 600
            }}>
              {error}
            </div>
          )}
        </form>
      </div>
    </div>
  );
}

