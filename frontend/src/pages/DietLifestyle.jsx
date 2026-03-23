import React, { useState } from 'react';
import client from '../api/client';

const prakritiToDosha = {
  Vata: 'vata',
  Pitta: 'pitta',
  Kapha: 'kapha'
};

const RoutineItem = ({ time, activity }) => (
  <div style={{ display: 'flex', gap: '2rem', marginBottom: '2rem', position: 'relative' }}>
    <div style={{ minWidth: '100px', textAlign: 'right', fontWeight: 800, color: '#D4A017', fontSize: '0.9rem', paddingTop: '0.2rem' }}>{time}</div>
    <div style={{ 
      flex: 1, 
      padding: '1.5rem 2rem', 
      backgroundColor: 'white', 
      borderRadius: '1.5rem', 
      border: '1px solid #F0F0EE',
      fontSize: '1rem',
      color: '#1B4332',
      boxShadow: '0 4px 15px rgba(0,0,0,0.02)',
      position: 'relative'
    }}>
      <div style={{ position: 'absolute', left: '-1rem', top: '50%', transform: 'translateY(-50%)', width: '10px', height: '10px', borderRadius: '50%', backgroundColor: '#D4A017', border: '3px solid white' }} />
      {activity}
    </div>
  </div>
);

const RecommendationCard = ({ title, items, type, icon }) => (
  <div style={{ 
    backgroundColor: 'white', 
    padding: '2.5rem', 
    borderRadius: '2.5rem', 
    border: '1px solid #F0F0EE',
    boxShadow: '0 15px 35px rgba(27, 67, 50, 0.04)'
  }}>
    <div style={{ display: 'flex', alignItems: 'center', gap: '1rem', marginBottom: '2rem' }}>
      <span style={{ fontSize: '1.5rem' }}>{icon}</span>
      <h2 style={{ fontSize: '1.35rem', fontWeight: 800, color: '#1B4332', margin: 0 }}>{title}</h2>
    </div>
    <div style={{ display: 'flex', flexDirection: 'column', gap: '1.25rem' }}>
      {items.map((item, i) => (
        <div key={i} style={{ 
          padding: '1.25rem', 
          borderRadius: '1.25rem', 
          backgroundColor: type === 'diet' ? '#F9FAF6' : '#FFF7ED', 
          border: `1px solid ${type === 'diet' ? '#E9EFED' : '#FFEDD5'}`
        }}>
          <div style={{ display: 'flex', justifyContent: 'space-between', marginBottom: '0.5rem', alignItems: 'center' }}>
            <strong style={{ color: '#1B4332', fontSize: '1.1rem' }}>{item.food || item.practice}</strong>
            <span style={{ 
              fontSize: '0.75rem', 
              fontWeight: 800, 
              color: item.action === 'Favor' ? '#16A34A' : item.action === 'Avoid' ? '#DC2626' : '#7C3AED',
              textTransform: 'uppercase',
              letterSpacing: '0.05em',
              backgroundColor: 'white',
              padding: '0.25rem 0.75rem',
              borderRadius: '999px',
              border: '1px solid #F0F0EE'
            }}>
              {item.action || item.timing}
            </span>
          </div>
          <p style={{ margin: 0, fontSize: '0.9rem', color: '#6B705C', lineHeight: 1.5 }}>{item.reason}</p>
        </div>
      ))}
    </div>
  </div>
);

export default function DietLifestyle() {
  const [prakritiType, setPrakritiType] = useState('Vata');
  const [season, setSeason] = useState('');
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState('');
  const [data, setData] = useState(null);

  const onSubmit = async (e) => {
    e.preventDefault();
    setLoading(true);
    setError('');
    setData(null);
    try {
      const dosha = prakritiToDosha[prakritiType] || 'vata';
      const res = await client.post('/diet-lifestyle', {
        dosha_imbalance: dosha,
        symptoms: [],
        season: season.trim() ? season.trim() : null
      });
      setData(res.data);
    } catch (err) {
      setError('Failed to fetch diet & lifestyle recommendations.');
      console.error(err);
    } finally {
      setLoading(false);
    }
  };

  return (
    <div style={{ maxWidth: '1000px', margin: '0 auto', paddingBottom: '6rem' }}>
      <div style={{ textAlign: 'center', padding: '6rem 0 4rem' }}>
        <h1 style={{ fontSize: '3.5rem', fontWeight: 900, color: '#1B4332', marginBottom: '1rem', letterSpacing: '-0.02em' }}>Harmonius Living</h1>
        <p style={{ color: '#6B705C', fontSize: '1.2rem', maxWidth: '600px', margin: '0 auto' }}>Align your daily rhythms with the elemental wisdom of Ayurveda.</p>
      </div>

      <div style={{ 
        backgroundColor: '#F5F0E8', 
        padding: '3rem', 
        borderRadius: '3rem', 
        marginBottom: '5rem',
        border: '1px solid #E5E5E0',
        boxShadow: '0 20px 40px rgba(0,0,0,0.02)'
      }}>
        <form onSubmit={onSubmit} style={{ display: 'grid', gridTemplateColumns: 'repeat(auto-fit, minmax(250px, 1fr))', gap: '2rem', alignItems: 'flex-end' }}>
          <div>
            <label style={{ display: 'block', fontSize: '1rem', fontWeight: 800, color: '#1B4332', marginBottom: '0.75rem' }}>Your Dominant Dosha</label>
            <select
              value={prakritiType}
              onChange={(e) => setPrakritiType(e.target.value)}
              style={{
                width: '100%',
                padding: '1rem 1.25rem',
                borderRadius: '1rem',
                border: '2px solid #D4A017',
                background: 'white',
                color: '#1B4332',
                fontSize: '1.1rem',
                fontFamily: 'inherit',
                outline: 'none',
                fontWeight: 600,
                cursor: 'pointer'
              }}
            >
              <option value="Vata">Vata (Air & Ether)</option>
              <option value="Pitta">Pitta (Fire & Water)</option>
              <option value="Kapha">Kapha (Earth & Water)</option>
            </select>
          </div>
          <div>
            <label style={{ display: 'block', fontSize: '1rem', fontWeight: 800, color: '#1B4332', marginBottom: '0.75rem' }}>The Current Season</label>
            <input
              value={season}
              onChange={(e) => setSeason(e.target.value)}
              placeholder="e.g. Early Spring, Summer"
              style={{
                width: '100%',
                padding: '1rem 1.25rem',
                borderRadius: '1rem',
                border: '2px solid #E5E5E0',
                background: 'white',
                color: '#1B4332',
                fontSize: '1.1rem',
                fontFamily: 'inherit',
                outline: 'none',
                fontWeight: 500
              }}
            />
          </div>
          <button
            type="submit"
            disabled={loading}
            style={{
              padding: '1rem 2rem',
              borderRadius: '999px',
              border: 'none',
              background: '#1B4332',
              color: 'white',
              fontWeight: 800,
              cursor: loading ? 'wait' : 'pointer',
              fontSize: '1.1rem',
              boxShadow: '0 10px 25px rgba(27, 67, 50, 0.2)',
              transition: 'all 0.3s'
            }}
            onMouseEnter={(e) => { if(!loading) e.currentTarget.style.transform = 'translateY(-2px)'; }}
            onMouseLeave={(e) => { e.currentTarget.style.transform = 'translateY(0)'; }}
          >
            {loading ? 'Consulting...' : 'Get Personalized Advice'}
          </button>
        </form>
      </div>

      {error && <div style={{ color: '#B91C1C', textAlign: 'center', marginBottom: '2rem', fontWeight: 600 }}>{error}</div>}

      {data && (
        <div style={{ display: 'flex', flexDirection: 'column', gap: '5rem' }}>
          
          <div style={{ display: 'grid', gridTemplateColumns: 'repeat(auto-fit, minmax(400px, 1fr))', gap: '3rem' }}>
            <RecommendationCard 
              title="Dietary Guidelines" 
              icon="🥗" 
              type="diet"
              items={data.diet_recommendations || []} 
            />
            <RecommendationCard 
              title="Daily Practices" 
              icon="🧘" 
              type="lifestyle"
              items={data.lifestyle_recommendations || []} 
            />
          </div>

          {data.seasonal_notes && (
            <div style={{ 
              backgroundColor: '#1B4332', 
              color: 'white', 
              padding: '4rem', 
              borderRadius: '3rem', 
              textAlign: 'center',
              position: 'relative',
              overflow: 'hidden',
              boxShadow: '0 30px 60px rgba(27, 67, 50, 0.15)'
            }}>
              <div style={{ position: 'absolute', top: 0, left: 0, right: 0, height: '8px', background: 'linear-gradient(90deg, #D4A017, #E9C46A)' }} />
              <h3 style={{ fontSize: '1.1rem', color: '#D4A017', marginBottom: '1rem', fontWeight: 800, textTransform: 'uppercase', letterSpacing: '0.2em' }}>Seasonal Wisdom</h3>
              <p style={{ margin: '0 auto', fontSize: '1.5rem', fontWeight: 600, maxWidth: '800px', lineHeight: 1.5 }}>
                "{data.seasonal_notes}"
              </p>
            </div>
          )}

          <div>
            <div style={{ textAlign: 'center', marginBottom: '4rem' }}>
              <h2 style={{ fontSize: '2.5rem', fontWeight: 900, color: '#1B4332', marginBottom: '1rem' }}>Dinacharya</h2>
              <p style={{ color: '#6B705C', fontSize: '1.1rem' }}>The sacred daily routine for balance and longevity.</p>
            </div>
            <div style={{ maxWidth: '700px', margin: '0 auto', position: 'relative' }}>
              <div style={{ position: 'absolute', left: '104px', top: '10px', bottom: '10px', width: '2px', backgroundColor: '#F0F0EE' }} />
              <RoutineItem time="05:30 AM" activity="Wake up in Brahma Muhurta. Start your day with gratitude and a glass of warm water." />
              <RoutineItem time="06:30 AM" activity="Self-care ritual. Tongue scraping, oil pulling, and gentle full-body Abhyanga." />
              <RoutineItem time="07:30 AM" activity="Meditation & Movement. Connect with your breath and move through gentle Yoga." />
              <RoutineItem time="12:30 PM" activity="Solar Fuel. Lunch should be your largest, most nourishing meal of the day." />
              <RoutineItem time="06:00 PM" activity="Slowing Down. Sunset walk or light stretching followed by a simple, warm dinner." />
              <RoutineItem time="10:00 PM" activity="Restorative Sleep. Unplug from screens and allow your body to heal in darkness." />
            </div>
          </div>
        </div>
      )}
    </div>
  );
}

