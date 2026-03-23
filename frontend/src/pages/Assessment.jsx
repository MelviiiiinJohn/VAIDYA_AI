import React, { useEffect, useState } from 'react';
import client from '../api/client';

const ProgressBar = ({ current, total }) => {
  const percentage = ((current + 1) / total) * 100;
  return (
    <div style={{ marginBottom: '3rem' }}>
      <div style={{ display: 'flex', justifyContent: 'space-between', marginBottom: '0.75rem', fontSize: '0.85rem', fontWeight: 600, color: '#6B705C' }}>
        <span>Progress</span>
        <span>{Math.round(percentage)}%</span>
      </div>
      <div style={{ width: '100%', height: '10px', backgroundColor: '#E5E5E0', borderRadius: '10px', overflow: 'hidden' }}>
        <div style={{ 
          width: `${percentage}%`, 
          height: '100%', 
          backgroundColor: '#D4A017', 
          backgroundImage: 'linear-gradient(90deg, #D4A017, #E9C46A)',
          transition: 'width 0.6s cubic-bezier(0.34, 1.56, 0.64, 1)' 
        }} />
      </div>
    </div>
  );
};

const OptionCard = ({ text, selected, onClick }) => (
  <div 
    onClick={onClick}
    onMouseEnter={(e) => {
      e.currentTarget.style.transform = 'translateY(-2px)';
      e.currentTarget.style.borderColor = selected ? '#1B4332' : '#D4A017';
    }}
    onMouseLeave={(e) => {
      e.currentTarget.style.transform = 'translateY(0)';
      e.currentTarget.style.borderColor = selected ? '#1B4332' : '#E5E5E0';
    }}
    style={{
      padding: '1.5rem',
      borderRadius: '1.25rem',
      border: `2px solid ${selected ? '#1B4332' : '#E5E5E0'}`,
      backgroundColor: selected ? '#F1F7F4' : 'white',
      cursor: 'pointer',
      transition: 'all 0.3s cubic-bezier(0.4, 0, 0.2, 1)',
      display: 'flex',
      alignItems: 'center',
      gap: '1.25rem',
      boxShadow: selected ? '0 10px 20px rgba(27, 67, 50, 0.1)' : '0 2px 4px rgba(0,0,0,0.02)',
      position: 'relative',
      overflow: 'hidden'
    }}
  >
    <div style={{ 
      width: '1.75rem', 
      height: '1.75rem', 
      borderRadius: '50%', 
      border: `2px solid ${selected ? '#1B4332' : '#E5E5E0'}`,
      display: 'flex',
      alignItems: 'center',
      justifyContent: 'center',
      backgroundColor: selected ? '#1B4332' : 'transparent',
      flexShrink: 0,
      transition: 'all 0.3s ease'
    }}>
      {selected && <div style={{ width: '8px', height: '8px', borderRadius: '50%', backgroundColor: 'white' }} />}
    </div>
    <span style={{ fontSize: '1.05rem', color: '#1B4332', fontWeight: selected ? 600 : 400, lineHeight: 1.5 }}>{text}</span>
    {selected && <div style={{ position: 'absolute', right: 0, top: 0, bottom: 0, width: '4px', backgroundColor: '#1B4332' }} />}
  </div>
);

export default function Assessment() {
  const [questions, setQuestions] = useState([]);
  const [currentIdx, setCurrentIdx] = useState(0);
  const [answers, setAnswers] = useState([]);
  const [loading, setLoading] = useState(false);
  const [submitting, setSubmitting] = useState(false);
  const [error, setError] = useState('');
  const [result, setResult] = useState(null);

  useEffect(() => {
    async function fetchQuestions() {
      setLoading(true);
      setError('');
      try {
        const res = await client.get('/prakriti/questions');
        setQuestions(res.data || []);
      } catch (e) {
        setError('Failed to load Prakriti questions.');
        console.error(e);
      } finally {
        setLoading(false);
      }
    }
    fetchQuestions();
  }, []);

  const current = questions[currentIdx];

  const handleOptionSelect = (optionId) => {
    if (!current) return;
    const updated = [...answers];
    const i = updated.findIndex((a) => a.question_id === current.question_id);
    const entry = { question_id: current.question_id, selected_option: optionId };
    if (i >= 0) updated[i] = entry;
    else updated.push(entry);
    setAnswers(updated);

    setTimeout(() => {
       if (currentIdx < questions.length - 1) setCurrentIdx((x) => x + 1);
    }, 400);
  };

  const handleSubmit = async () => {
    if (answers.length === 0) return;
    setSubmitting(true);
    setError('');
    setResult(null);
    try {
      const res = await client.post('/assess-prakriti', { answers });
      console.log("Prakriti response:", JSON.stringify(res.data));
      setResult(res.data);
    } catch (e) {
      setError('Failed to assess Prakriti.');
      console.error(e);
    } finally {
      setSubmitting(false);
    }
  };

  if (result) {
    const { dosha_scores } = result;
    const vata = dosha_scores?.vata || 0;
    const pitta = dosha_scores?.pitta || 0;
    const kapha = dosha_scores?.kapha || 0;
    const total = vata + pitta + kapha || 1;

    const vataPct = Math.round((vata / total) * 100);
    const pittaPct = Math.round((pitta / total) * 100);
    const kaphaPct = Math.round((kapha / total) * 100);

    // Determine primary and secondary doshas from scores
    const sortedEntries = Object.entries({ vata: vataPct, pitta: pittaPct, kapha: kaphaPct })
      .sort((a, b) => b[1] - a[1]);
    
    const primary = sortedEntries[0][0];
    const secondary = sortedEntries[1][0];
    
    const displayPrimary = primary.charAt(0).toUpperCase() + primary.slice(1);
    const displaySecondary = secondary.charAt(0).toUpperCase() + secondary.slice(1);

    const ScoreBar = ({ label, percentage, color }) => (
      <div style={{ marginBottom: '1.5rem', textAlign: 'left' }}>
        <div style={{ display: 'flex', justifyContent: 'space-between', marginBottom: '0.5rem', fontSize: '0.95rem', fontWeight: 700, color: '#1B4332' }}>
          <span>{label}</span>
          <span>{percentage}%</span>
        </div>
        <div style={{ width: '100%', height: '12px', backgroundColor: '#F0F0EE', borderRadius: '6px', overflow: 'hidden' }}>
          <div style={{ width: `${percentage}%`, height: '100%', backgroundColor: color, transition: 'width 1s ease-out' }} />
        </div>
      </div>
    );

    return (
      <div style={{ maxWidth: '800px', margin: '2rem auto', textAlign: 'center' }}>
        <div style={{ 
          backgroundColor: 'white', padding: '4rem 2rem', borderRadius: '2.5rem', 
          boxShadow: '0 20px 50px rgba(27, 67, 50, 0.08)', border: '1px solid #E5E5E0',
          position: 'relative', overflow: 'hidden'
        }}>
          <div style={{ position: 'absolute', top: 0, left: 0, right: 0, height: '8px', background: 'linear-gradient(90deg, #1B4332, #D4A017)' }} />
          <div style={{ fontSize: '3rem', marginBottom: '1.5rem' }}>✨</div>
          <h1 style={{ fontSize: '2.75rem', fontWeight: 800, color: '#1B4332', marginBottom: '1rem' }}>Your Unique Constitution</h1>
          <p style={{ color: '#6B705C', fontSize: '1.1rem', maxWidth: '500px', margin: '0 auto 3rem' }}>
            We've analyzed your responses through the lens of classical Ayurveda.
          </p>
          
          <div style={{ maxWidth: '400px', margin: '0 auto 3rem' }}>
            <ScoreBar label="Vata" percentage={vataPct} color="#7F77DD" />
            <ScoreBar label="Pitta" percentage={pittaPct} color="#D85A30" />
            <ScoreBar label="Kapha" percentage={kaphaPct} color="#1D9E75" />
          </div>

          <div style={{ 
            backgroundColor: '#F9FAF6', padding: '1.5rem 2.5rem', borderRadius: '999px', display: 'inline-block',
            border: '1px solid #E5E5E0', color: '#1B4332', fontWeight: 700, fontSize: '1.1rem'
          }}>
            Primary: <span style={{ color: '#1B4332' }}>{displayPrimary}</span> · Secondary: <span style={{ color: '#6B705C' }}>{displaySecondary}</span>
          </div>

          <div style={{ marginTop: '4rem', display: 'flex', gap: '1.5rem', justifyContent: 'center' }}>
            <button 
              onClick={() => {setResult(null); setCurrentIdx(0); setAnswers([]);}}
              style={{ padding: '1rem 2.5rem', borderRadius: '999px', border: '2px solid #1B4332', background: 'transparent', color: '#1B4332', fontWeight: 700, cursor: 'pointer', transition: 'all 0.3s' }}
              onMouseEnter={(e) => e.currentTarget.style.background = '#F1F7F4'}
              onMouseLeave={(e) => e.currentTarget.style.background = 'transparent'}
            >
              Retake Assessment
            </button>
            <button 
              onClick={() => window.location.href='/query'}
              style={{ padding: '1rem 2.5rem', borderRadius: '999px', border: 'none', background: '#1B4332', color: 'white', fontWeight: 700, cursor: 'pointer', boxShadow: '0 10px 20px rgba(27, 67, 50, 0.2)', transition: 'all 0.3s' }}
              onMouseEnter={(e) => e.currentTarget.style.transform = 'translateY(-2px)'}
              onMouseLeave={(e) => e.currentTarget.style.transform = 'translateY(0)'}
            >
              Get Recommendations
            </button>
          </div>
        </div>
      </div>
    );
  }

  return (
    <div style={{ maxWidth: '800px', margin: '2rem auto' }}>
      <div style={{ textAlign: 'center', marginBottom: '4rem' }}>
        <h1 style={{ fontSize: '2.5rem', fontWeight: 800, color: '#1B4332', marginBottom: '0.75rem' }}>Prakriti Assessment</h1>
        <p style={{ color: '#6B705C', fontSize: '1.1rem' }}>Discover your mind-body blueprint.</p>
      </div>

      <div style={{ 
        backgroundColor: 'white', padding: '3rem 4rem', borderRadius: '2.5rem', 
        boxShadow: '0 15px 40px rgba(0,0,0,0.04)', border: '1px solid #E5E5E0',
        minHeight: '500px'
      }}>
        {loading ? (
          <div style={{ textAlign: 'center', padding: '5rem', color: '#1B4332' }}>
            <div style={{ fontSize: '2rem', marginBottom: '1rem' }}>🌿</div>
            <div style={{ fontWeight: 600 }}>Gathering questions...</div>
          </div>
        ) : current ? (
          <>
            <ProgressBar current={currentIdx} total={questions.length} />
            
            <div style={{ marginBottom: '3rem' }}>
              <div style={{ display: 'inline-block', padding: '0.4rem 1rem', borderRadius: '999px', backgroundColor: '#F5F0E8', color: '#D4A017', fontSize: '0.8rem', fontWeight: 800, textTransform: 'uppercase', letterSpacing: '0.1em', marginBottom: '1.5rem' }}>
                {current.category}
              </div>
              <h2 style={{ fontSize: '1.85rem', fontWeight: 700, color: '#1B4332', lineHeight: 1.4, margin: 0 }}>
                {current.question_text}
              </h2>
            </div>

            <div style={{ display: 'flex', flexDirection: 'column', gap: '1.25rem' }}>
              {current.options.map((opt) => {
                const selected = answers.some(
                  (a) => a.question_id === current.question_id && a.selected_option === opt.option_id
                );
                return (
                  <OptionCard 
                    key={opt.option_id}
                    text={opt.text}
                    selected={selected}
                    onClick={() => handleOptionSelect(opt.option_id)}
                  />
                );
              })}
            </div>

             <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', marginTop: '4rem', paddingTop: '2rem', borderTop: '1px solid #F0F0EE' }}>
               {console.log("Current state:", { answers, currentIdx, currentId: current?.question_id })}
               <button
                 onClick={() => setCurrentIdx((x) => Math.max(0, x - 1))}
                 disabled={currentIdx === 0}
                 style={{
                   padding: '0.8rem 1.5rem',
                   borderRadius: '999px',
                   border: '1px solid #E5E5E0',
                   background: 'white',
                   color: currentIdx === 0 ? '#C0C0C0' : '#1B4332',
                   cursor: currentIdx === 0 ? 'default' : 'pointer',
                   fontWeight: 600,
                   fontSize: '0.9rem',
                   transition: 'all 0.2s'
                 }}
               >
                 ← Previous
               </button>
               
               <div style={{ fontSize: '0.9rem', color: '#6B705C', fontWeight: 500 }}>
                 Question {currentIdx + 1} of {questions.length}
               </div>
 
               {currentIdx === questions.length - 1 ? (
                 <button
                   onClick={handleSubmit}
                   disabled={submitting || !answers.some(a => a.question_id === current?.question_id)}
                   style={{
                     padding: '0.8rem 2.5rem',
                     borderRadius: '999px',
                     border: 'none',
                     background: submitting || !answers.some(a => a.question_id === current?.question_id) ? '#E5E5E0' : '#1B4332',
                     color: 'white',
                     cursor: submitting || !answers.some(a => a.question_id === current?.question_id) ? 'default' : 'pointer',
                     fontWeight: 700,
                     fontSize: '0.95rem',
                     boxShadow: '0 8px 25px rgba(27, 67, 50, 0.15)',
                     transition: 'all 0.3s'
                   }}
                 >
                   {submitting ? 'Calculating...' : 'See Results'}
                 </button>
               ) : (
                <button
                  onClick={() => setCurrentIdx(i => i + 1)}
                  disabled={!answers.some(a => a.question_id === current.question_id)}
                  style={{
                    padding: '0.8rem 2rem',
                    borderRadius: '999px',
                    border: 'none',
                    background: !answers.some(a => a.question_id === current.question_id) ? '#E5E5E0' : '#1B4332',
                    color: 'white',
                    cursor: !answers.some(a => a.question_id === current.question_id) ? 'default' : 'pointer',
                    fontWeight: 700,
                    fontSize: '0.95rem',
                    transition: 'all 0.3s'
                  }}
                >
                  Next Step →
                </button>
              )}
            </div>
          </>
        ) : null}
      </div>

      {error && <div style={{ marginTop: '2rem', padding: '1rem', background: '#FEF2F2', border: '1px solid #FECACA', borderRadius: '1rem', color: '#B91C1C', textAlign: 'center', fontWeight: 500 }}>{error}</div>}
    </div>
  );
}

