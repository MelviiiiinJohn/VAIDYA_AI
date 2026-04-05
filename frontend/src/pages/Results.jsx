import React from 'react';
import { useLocation, useNavigate } from 'react-router-dom';

const Badge = ({ children, color = '#1B4332', bg = '#F1F7F4' }) => (
  <span style={{ 
    padding: '0.35rem 0.85rem', 
    borderRadius: '999px', 
    backgroundColor: bg, 
    color: color, 
    fontSize: '0.8rem', 
    fontWeight: 700,
    textTransform: 'uppercase',
    letterSpacing: '0.05em'
  }}>
    {children}
  </span>
);

const ResultCard = ({ title, children, icon }) => (
  <div style={{
    backgroundColor: 'white',
    borderRadius: '2rem',
    padding: '2.5rem',
    boxShadow: '0 10px 30px rgba(27, 67, 50, 0.05)',
    border: '1px solid #F0F0EE',
    marginBottom: '2rem'
  }}>
    <div style={{ display: 'flex', alignItems: 'center', gap: '1rem', marginBottom: '1.5rem' }}>
      <span style={{ fontSize: '1.5rem' }}>{icon}</span>
      <h3 style={{ fontSize: '1.25rem', fontWeight: 800, color: '#1B4332', margin: 0 }}>{title}</h3>
    </div>
    {children}
  </div>
);

export default function Results() {
  const location = useLocation();
  const navigate = useNavigate();
  const result = location.state?.result || null;

  if (!result) {
    return (
      <div style={{ maxWidth: '600px', margin: '6rem auto', textAlign: 'center' }}>
        <h1 style={{ fontSize: '2.5rem', fontWeight: 800, color: '#1B4332', marginBottom: '1rem' }}>No Result Found</h1>
        <p style={{ color: '#6B705C', marginBottom: '2.5rem' }}>Please start a consultation to see your personalized recommendations.</p>
        <button onClick={() => navigate('/query')} style={{ padding: '1rem 2.5rem', background: '#1B4332', color: 'white', border: 'none', borderRadius: '999px', fontWeight: 700, cursor: 'pointer' }}>
          Back to Query
        </button>
      </div>
    );
  }

  return (
    <div style={{ maxWidth: '1000px', margin: '2rem auto', paddingBottom: '6rem' }}>
      <div style={{ marginBottom: '4rem', textAlign: 'center' }}>
        <Badge bg="#F5F0E8" color="#D4A017">Consultation Result</Badge>
        <h1 style={{ fontSize: '3rem', fontWeight: 900, color: '#1B4332', marginTop: '1rem' }}>Vaidya's Insight</h1>
      </div>

      <div style={{ display: 'grid', gridTemplateColumns: 'repeat(auto-fit, minmax(300px, 1fr))', gap: '2rem', marginBottom: '2rem' }}>
        <ResultCard title="Diagnosis Summary" icon="🔍">
          <div style={{ display: 'flex', flexDirection: 'column', gap: '1.5rem' }}>
            <div>
              <div style={{ fontSize: '0.85rem', color: '#6B705C', marginBottom: '0.4rem' }}>Extracted Symptoms</div>
              <div style={{ display: 'flex', gap: '0.5rem', flexWrap: 'wrap' }}>
                {result?.symptoms_extracted?.length > 0
                  ? result.symptoms_extracted.map((s, i) => <Badge key={i}>{String(s)}</Badge>)
                  : <span style={{ color: '#9CA3AF', fontSize: '0.9rem' }}>None detected</span>
                }
              </div>
            </div>

            <div style={{ display: 'grid', gridTemplateColumns: '1fr 1fr', gap: '1.5rem' }}>
              <div>
                <div style={{ fontSize: '0.85rem', color: '#6B705C', marginBottom: '0.4rem' }}>Primary Imbalance</div>
                <div style={{ fontSize: '1.25rem', fontWeight: 800, color: '#1B4332' }}>
                  {String(result?.dosha_imbalance || 'None detected')}
                </div>
              </div>
              <div>
                <div style={{ fontSize: '0.85rem', color: '#6B705C', marginBottom: '0.4rem' }}>Severity Level</div>
                <div style={{ fontSize: '1.25rem', fontWeight: 800, color: '#1B4332' }}>
                  {String(result?.severity_level || 'None detected')}
                </div>
              </div>
            </div>

            <div style={{ display: 'grid', gridTemplateColumns: '1fr 1fr', gap: '1.5rem' }}>
              <div>
                <div style={{ fontSize: '0.85rem', color: '#6B705C', marginBottom: '0.4rem' }}>Confidence</div>
                <div style={{ fontSize: '1.1rem', fontWeight: 700, color: '#1B4332' }}>
                  {String(result?.confidence || 'N/A')}
                </div>
              </div>
              <div>
                <div style={{ fontSize: '0.85rem', color: '#6B705C', marginBottom: '0.4rem' }}>Source</div>
                <div style={{ fontSize: '0.9rem', fontWeight: 600, color: '#1B4332' }}>
                  {String(result?.retrieval_source || 'N/A')}
                </div>
              </div>
            </div>
          </div>
        </ResultCard>

        <ResultCard title="Reasoning" icon="🧠">
          <p style={{ margin: 0, lineHeight: 1.6, color: '#1B4332', fontSize: '1.05rem', fontStyle: 'italic' }}>
            {result?.groq_reasoning ? `"${String(result.groq_reasoning)}"` : "No reasoning available."}
          </p>
        </ResultCard>
      </div>

      {(result?.symptoms_extracted?.length > 0 || result?.dosha_imbalance || result?.recommendations?.length > 0) && (
        <ResultCard title="Knowledge Graph Path" icon="🕸️">
          <div style={{
            display: 'flex',
            alignItems: 'center',
            justifyContent: 'center',
            gap: '1.25rem',
            flexWrap: 'wrap',
            padding: '1rem 0'
          }}>
            <div style={{ display: 'flex', flexDirection: 'column', alignItems: 'center', gap: '0.5rem' }}>
              <div style={{ fontSize: '0.7rem', fontWeight: 800, color: '#6B705C', textTransform: 'uppercase' }}>Symptoms</div>
              <div style={{ display: 'flex', gap: '0.5rem', flexWrap: 'wrap', justifyContent: 'center' }}>
                {result?.symptoms_extracted?.length > 0
                  ? result.symptoms_extracted.map((s, i) => (
                      <span key={i} style={{
                        padding: '0.6rem 1.25rem',
                        borderRadius: '999px',
                        background: '#FEE2E2',
                        color: '#DC2626',
                        fontWeight: 700,
                        fontSize: '0.9rem'
                      }}>
                        {String(s)}
                      </span>
                    ))
                  : <span style={{ padding: '0.6rem 1.25rem', borderRadius: '999px', background: '#FEE2E2', color: '#DC2626', fontWeight: 700, fontSize: '0.9rem' }}>None</span>
                }
              </div>
            </div>

            <span style={{ fontSize: '1.5rem', color: '#D1D5DB' }}>→</span>

            <div style={{ display: 'flex', flexDirection: 'column', alignItems: 'center', gap: '0.5rem' }}>
              <div style={{ fontSize: '0.7rem', fontWeight: 800, color: '#6B705C', textTransform: 'uppercase' }}>Dosha</div>
              <span style={{
                padding: '0.6rem 1.25rem',
                borderRadius: '999px',
                background: String(result?.dosha_imbalance || '').toLowerCase().includes('vata') ? '#F3E8FF'
                  : String(result?.dosha_imbalance || '').toLowerCase().includes('pitta') ? '#FFF7ED'
                  : String(result?.dosha_imbalance || '').toLowerCase().includes('kapha') ? '#ECFDF5'
                  : '#F5F0E8',
                color: String(result?.dosha_imbalance || '').toLowerCase().includes('vata') ? '#7C3AED'
                  : String(result?.dosha_imbalance || '').toLowerCase().includes('pitta') ? '#EA580C'
                  : String(result?.dosha_imbalance || '').toLowerCase().includes('kapha') ? '#16A34A'
                  : '#1B4332',
                fontWeight: 700,
                fontSize: '0.9rem'
              }}>
                {String(result?.dosha_imbalance || 'Unknown')}
              </span>
            </div>

            <span style={{ fontSize: '1.5rem', color: '#D1D5DB' }}>→</span>

            <div style={{ display: 'flex', flexDirection: 'column', alignItems: 'center', gap: '0.5rem' }}>
              <div style={{ fontSize: '0.7rem', fontWeight: 800, color: '#6B705C', textTransform: 'uppercase' }}>Herbs</div>
              <span style={{
                padding: '0.6rem 1.25rem',
                borderRadius: '999px',
                background: '#ECFDF5',
                color: '#16A34A',
                fontWeight: 700,
                fontSize: '0.9rem'
              }}>
                {result?.recommendations?.length > 0
                  ? result.recommendations.slice(0, 3).map(h => String(h?.name || '')).filter(Boolean).join(', ')
                  : 'None'}
              </span>
            </div>
          </div>
        </ResultCard>
      )}

      <ResultCard title="Herbal Recommendations" icon="🌿">
        <div style={{ fontSize: '0.85rem', color: '#6B705C', marginBottom: '1.25rem', fontWeight: 600 }}>
          Powered by Knowledge Graph & AI
        </div>
        <div style={{ display: 'grid', gap: '1.5rem' }}>
          {result?.recommendations?.length > 0
            ? result.recommendations.map((herb, i) => {
                const src = String(herb?.source || '').toLowerCase();
                const sourceLabel = src === 'graph' ? '📍 Knowledge Graph'
                  : src === 'both' ? '🔮 Hybrid AI + Graph'
                  : src === 'semantic' ? '🧠 Semantic AI'
                  : String(herb?.source || 'N/A');
                const sourceBg = src === 'graph' ? '#ECFDF5'
                  : src === 'both' ? '#F3E8FF'
                  : src === 'semantic' ? '#EFF6FF'
                  : '#F5F0E8';
                const sourceColor = src === 'graph' ? '#16A34A'
                  : src === 'both' ? '#7C3AED'
                  : src === 'semantic' ? '#2563EB'
                  : '#D4A017';

                return (
                  <div key={i} style={{
                    padding: '1.5rem',
                    background: '#F9FAF6',
                    borderRadius: '1.5rem',
                    display: 'flex',
                    justifyContent: 'space-between',
                    alignItems: 'center',
                    border: '1px solid #E9EFED'
                  }}>
                    <div>
                      <h4 style={{ margin: '0 0 0.5rem 0', fontSize: '1.2rem', fontWeight: 800, color: '#1B4332' }}>
                        {String(herb?.name || 'Unknown')}
                      </h4>
                      <Badge bg={sourceBg} color={sourceColor}>{sourceLabel}</Badge>
                    </div>
                    <div style={{ textAlign: 'right' }}>
                      <div style={{ fontSize: '0.85rem', color: '#6B705C', marginBottom: '0.4rem' }}>
                        Relevance Score <strong style={{ color: '#1B4332' }}>{((herb?.score || 0) * 100).toFixed(0)}%</strong>
                      </div>
                      <div style={{ width: '150px', height: '8px', background: '#E5E5E0', borderRadius: '4px', overflow: 'hidden', marginLeft: 'auto' }}>
                        <div style={{ width: `${(herb?.score || 0) * 100}%`, height: '100%', background: '#1B4332' }}></div>
                      </div>
                      <div style={{ fontSize: '0.75rem', color: '#6B705C', marginTop: '0.5rem' }}>
                        <div>Graph: {(herb?.graph_score || 0).toFixed(2)}</div>
                        <div>Semantic: {(herb?.semantic_score || 0).toFixed(2)}</div>
                        {herb?.hybrid_boost > 0 && (
                          <div style={{ color: '#2D6A4F', fontWeight: 500 }}>
                            Boost: +{herb.hybrid_boost.toFixed(2)}
                          </div>
                        )}
                      </div>
                    </div>
                  </div>
                );
              })
            : <span style={{ color: '#9CA3AF', fontSize: '0.9rem' }}>No recommendations available.</span>
          }
        </div>
      </ResultCard>

      {result?.safety_note && (
        <div style={{
          padding: '2.5rem',
          background: '#FFF7ED',
          border: '2px solid #FED7AA',
          borderRadius: '2rem',
          display: 'flex',
          gap: '1.5rem',
          alignItems: 'flex-start'
        }}>
          <span style={{ fontSize: '2rem' }}>⚠️</span>
          <div>
            <h4 style={{ margin: '0 0 0.5rem 0', color: '#9A3412', fontWeight: 800 }}>Safety Note</h4>
            <p style={{ margin: 0, color: '#C2410C', fontWeight: 500, lineHeight: 1.6 }}>{String(result.safety_note)}</p>
          </div>
        </div>
      )}

      {result?.citations?.length > 0 && (
        <ResultCard title="Classical Citations" icon="📜">
          <div style={{ display: 'grid', gap: '1.5rem' }}>
            {result.citations.map((c, i) => (
              <div key={i} style={{
                borderBottom: i < result.citations.length - 1 ? '1px solid #F0F0EE' : 'none',
                paddingBottom: '1.5rem'
              }}>
                <div style={{ display: 'flex', justifyContent: 'space-between', marginBottom: '0.75rem', alignItems: 'center' }}>
                  <h5 style={{ margin: 0, fontSize: '1.1rem', fontWeight: 700, color: '#1B4332' }}>
                    {String(c?.title || 'Untitled')}
                  </h5>
                  <Badge
                    bg={String(c?.source_type || '').toLowerCase() === 'modern' ? '#EFF6FF' : '#F1F7F4'}
                    color={String(c?.source_type || '').toLowerCase() === 'modern' ? '#2563EB' : '#1B4332'}
                  >
                    {String(c?.source_type || 'classical')}
                  </Badge>
                </div>

                {c?.passage && (
                  <p style={{ margin: '0.5rem 0 0.75rem', color: '#4B5563', lineHeight: 1.7, fontSize: '0.95rem', fontStyle: 'italic', background: '#FAFAF8', padding: '1rem 1.25rem', borderRadius: '1rem', borderLeft: '3px solid #D4A017' }}>
                    "{String(c.passage)}"
                  </p>
                )}

                <div style={{ display: 'flex', gap: '1.5rem', flexWrap: 'wrap', marginTop: '0.5rem' }}>
                  {c?.chapter && (
                    <div style={{ fontSize: '0.85rem', color: '#6B705C' }}>
                      <span style={{ fontWeight: 700 }}>📖 Reference:</span> {String(c.chapter)}
                    </div>
                  )}
                  {c?.year && (
                    <div style={{ fontSize: '0.85rem', color: '#6B705C' }}>
                      <span style={{ fontWeight: 700 }}>📅 Year:</span> {String(c.year)}
                    </div>
                  )}
                  {c?.doi && (
                    <div style={{ fontSize: '0.85rem', color: '#6B705C' }}>
                      <span style={{ fontWeight: 700 }}>🔗 DOI:</span> {String(c.doi)}
                    </div>
                  )}
                </div>

                {!c?.passage && !c?.year && !c?.doi && c?.chapter === 'Multiple' && (
                  <p style={{ margin: '0.5rem 0 0', color: '#9CA3AF', fontSize: '0.9rem', fontStyle: 'italic' }}>
                    Referenced across multiple chapters for the recommended herbs.
                  </p>
                )}
              </div>
            ))}
          </div>
        </ResultCard>
      )}
    </div>
  );
}

