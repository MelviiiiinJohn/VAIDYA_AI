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

  const {
    symptoms_extracted = [],
    dosha_imbalance = 'None detected',
    severity_level = 'None detected',
    confidence = 'None detected',
    retrieval_source = 'None detected',
    groq_reasoning,
    recommendations,
    citations,
    safety_note,
    graph_path
  } = result;

  const RenderGraphPath = () => {
    if (!graph_path || !Array.isArray(graph_path) || graph_path.length === 0) return null;
    
    // Extract unique nodes with robust parsing
    const extractLabel = (n) => {
      const match = n.match(/\(([^)]+)\)/);
      return match ? match[1] : n;
    };

    const symptoms = [...new Set(graph_path.filter(n => n.includes('Symptom(')).map(extractLabel))];
    const doshas = [...new Set(graph_path.filter(n => n.includes('Dosha(')).map(extractLabel))];
    const herbs = [...new Set(graph_path.filter(n => n.includes('Herb(')).map(extractLabel))];

    const Node = ({ type, items, color }) => (
      <div style={{ display: 'flex', flexDirection: 'column', alignItems: 'center', gap: '0.75rem' }}>
        <div style={{ fontSize: '0.7rem', fontWeight: 800, color: '#6B705C', textTransform: 'uppercase' }}>{type}</div>
        <div style={{ 
          padding: '1rem 1.5rem', 
          background: color, 
          color: 'white', 
          borderRadius: '1.25rem', 
          fontWeight: 700,
          boxShadow: '0 8px 15px rgba(0,0,0,0.1)',
          textAlign: 'center',
          minWidth: '100px'
        }}>
          {items.length > 0 ? items.join(', ') : 'None'}
        </div>
      </div>
    );

    return (
      <ResultCard title="Knowledge Graph Path" icon="🕸️">
        <div style={{ display: 'flex', alignItems: 'center', justifyContent: 'space-between', padding: '1rem 0' }}>
          <Node type="Symptoms" items={symptoms} color="#f87171" />
          <div style={{ fontSize: '1.5rem', color: '#E5E5E0' }}>→</div>
          <Node type="Dosha" items={doshas} color="#a855f7" />
          <div style={{ fontSize: '1.5rem', color: '#E5E5E0' }}>→</div>
          <Node type="Herbs" items={herbs} color="#22c55e" />
        </div>
      </ResultCard>
    );
  };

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
                {symptoms_extracted.length > 0 
                  ? symptoms_extracted.map(s => <Badge key={s}>{s}</Badge>)
                  : <span style={{ color: '#9CA3AF', fontSize: '0.9rem' }}>None detected</span>
                }
              </div>
            </div>

            <div style={{ display: 'grid', gridTemplateColumns: '1fr 1fr', gap: '1.5rem' }}>
              <div>
                <div style={{ fontSize: '0.85rem', color: '#6B705C', marginBottom: '0.4rem' }}>Primary Imbalance</div>
                <div style={{ fontSize: '1.25rem', fontWeight: 800, color: '#1B4332' }}>{dosha_imbalance}</div>
              </div>
              <div>
                <div style={{ fontSize: '0.85rem', color: '#6B705C', marginBottom: '0.4rem' }}>Severity Level</div>
                <div style={{ fontSize: '1.25rem', fontWeight: 800, color: '#1B4332' }}>{severity_level}</div>
              </div>
            </div>

            <div style={{ display: 'grid', gridTemplateColumns: '1fr 1fr', gap: '1.5rem' }}>
              <div>
                <div style={{ fontSize: '0.85rem', color: '#6B705C', marginBottom: '0.4rem' }}>Confidence</div>
                <div style={{ fontSize: '1.1rem', fontWeight: 700, color: '#1B4332' }}>{confidence}</div>
              </div>
              <div>
                <div style={{ fontSize: '0.85rem', color: '#6B705C', marginBottom: '0.4rem' }}>Source</div>
                <div style={{ fontSize: '0.9rem', fontWeight: 600, color: '#1B4332' }}>{retrieval_source}</div>
              </div>
            </div>
          </div>
        </ResultCard>

        <ResultCard title="Reasoning" icon="🧠">
          <p style={{ margin: 0, lineHeight: 1.6, color: '#1B4332', fontSize: '1.05rem', fontStyle: 'italic' }}>
            {groq_reasoning ? `"${groq_reasoning}"` : "No reasoning available."}
          </p>
        </ResultCard>
      </div>

      <RenderGraphPath />

      <ResultCard title="Herbal Recommendations" icon="🌿">
        <div style={{ display: 'grid', gap: '1.5rem' }}>
          {recommendations?.map((herb) => (
            <div key={herb.name} style={{ 
              padding: '1.5rem', 
              background: '#F9FAF6', 
              borderRadius: '1.5rem', 
              display: 'flex', 
              justifyContent: 'space-between', 
              alignItems: 'center',
              border: '1px solid #E9EFED' 
            }}>
              <div>
                <h4 style={{ margin: '0 0 0.5rem 0', fontSize: '1.2rem', fontWeight: 800, color: '#1B4332' }}>{herb.name}</h4>
                <Badge bg="#F5F0E8" color="#D4A017">{herb.source}</Badge>
              </div>
              <div style={{ textAlign: 'right' }}>
                <div style={{ fontSize: '0.85rem', color: '#6B705C', marginBottom: '0.4rem' }}>Relevance Score</div>
                <div style={{ width: '150px', height: '8px', background: '#E5E5E0', borderRadius: '4px', overflow: 'hidden' }}>
                  <div style={{ width: `${herb.score * 100}%`, height: '100%', background: '#1B4332' }}></div>
                </div>
              </div>
            </div>
          ))}
        </div>
      </ResultCard>

      <ResultCard title="Classical Citations" icon="📜">
        <div style={{ display: 'grid', gap: '1.5rem' }}>
          {citations?.map((c, i) => (
            <div key={i} style={{ borderBottom: i < citations.length - 1 ? '1px solid #F0F0EE' : 'none', paddingBottom: '1.5rem' }}>
              <div style={{ display: 'flex', justifyContent: 'space-between', marginBottom: '0.75rem', alignItems: 'center' }}>
                <h5 style={{ margin: 0, fontSize: '1.1rem', fontWeight: 700, color: '#1B4332' }}>{c.title}</h5>
                <Badge>{c.source_type}</Badge>
              </div>
              <p style={{ margin: '0.5rem 0', color: '#4B5563', lineHeight: 1.6 }}>{c.passage}</p>
              {c.chapter && <div style={{ fontSize: '0.85rem', color: '#6B705C', fontWeight: 600 }}>Reference: {c.chapter}</div>}
            </div>
          ))}
        </div>
      </ResultCard>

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
          <p style={{ margin: 0, color: '#C2410C', fontWeight: 500, lineHeight: 1.6 }}>{safety_note}</p>
        </div>
      </div>
    </div>
  );
}

