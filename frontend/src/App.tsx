import { useMemo, useState, useEffect, useRef } from 'react'
import { suggest, getMeta, browse } from './api'
import type { Recipe } from './types'
import './App.css'

// Icons are now provided directly by the API - no hardcoded mappings needed!

// Custom Dropdown Component
interface DropdownProps {
  value: string
  onChange: (value: string) => void
  options: Array<{ value: string; label: string; icon?: string }>
  placeholder?: string
}

function CustomDropdown({ value, onChange, options, placeholder = "(any)" }: DropdownProps) {
  const [isOpen, setIsOpen] = useState(false)
  const dropdownRef = useRef<HTMLDivElement>(null)

  useEffect(() => {
    function handleClickOutside(event: MouseEvent) {
      if (dropdownRef.current && !dropdownRef.current.contains(event.target as Node)) {
        setIsOpen(false)
      }
    }

    document.addEventListener('mousedown', handleClickOutside)
    return () => document.removeEventListener('mousedown', handleClickOutside)
  }, [])

  const selectedOption = options.find(opt => opt.value === value)
  const displayValue = selectedOption ? `${selectedOption.icon || ''} ${selectedOption.label}`.trim() : placeholder

  return (
    <div className="custom-dropdown" ref={dropdownRef}>
      <button 
        className="dropdown-trigger"
        onClick={() => setIsOpen(!isOpen)}
        type="button"
      >
        <span>{displayValue}</span>
        <span className="dropdown-arrow">▼</span>
      </button>
      {isOpen && (
        <div className="dropdown-menu">
          <button
            className={`dropdown-option ${value === '' ? 'selected' : ''}`}
            onClick={() => {
              onChange('')
              setIsOpen(false)
            }}
            type="button"
          >
            {placeholder}
          </button>
          {options.map(option => (
            <button
              key={option.value}
              className={`dropdown-option ${value === option.value ? 'selected' : ''}`}
              onClick={() => {
                onChange(option.value)
                setIsOpen(false)
              }}
              type="button"
            >
              {option.icon && <span className="option-icon">{option.icon}</span>}
              <span>{option.label}</span>
            </button>
          ))}
        </div>
      )}
    </div>
  )
}

function parseCSV(s: string) {
  return s.split(',').map(x => x.trim()).filter(Boolean);
}

export default function App() {
  // Pantry mode
  const [pantryInput, setPantryInput] = useState('egg, spinach, feta')
  const [cuisinesInput, setCuisinesInput] = useState('Mediterranean')
  const [dietInput, setDietInput] = useState('vegetarian')
  const [maxTime, setMaxTime] = useState<number | ''>('')

  const pantry = useMemo(() => parseCSV(pantryInput), [pantryInput])
  const cuisines = useMemo(() => parseCSV(cuisinesInput), [cuisinesInput])
  const diets = useMemo(() => parseCSV(dietInput), [dietInput])

  // Browse mode
  const [categories, setCategories] = useState<Array<{name: string, icon: string}>>([])
  const [areas, setAreas] = useState<Array<{name: string, icon: string}>>([])
  const [catSel, setCatSel] = useState<string>('')
  const [areaSel, setAreaSel] = useState<string>('')

  // Shared
  const [topK, setTopK] = useState()
  const [topKInput, setTopKInput] = useState('')
  const [loading, setLoading] = useState(false)
  const [results, setResults] = useState<Recipe[]>([])
  const [error, setError] = useState<string | null>(null)
  const [activeTab, setActiveTab] = useState<'browse' | 'pantry'>('browse')

  // Load meta for Browse panel
  useEffect(() => {
    (async () => {
      try {
        const meta = await getMeta()
        setCategories(meta.categories || [])
        setAreas(meta.areas || [])
      } catch (e) {
        // ignore meta load errors for now
      }
    })()
  }, [])

  async function onSearch() {
    setLoading(true); setError(null)
    try {
      const payload = {
        pantry,
        prefs: { cuisines, diet_tags: diets, max_time: maxTime ? Number(maxTime) : undefined, avoid: [] },
        top_k: topK,
        provider: 'themealdb' as const
      }
      const data = await suggest(payload)
      setResults((data as any).results || [])
    } catch (e:any) {
      setError(e.message || 'Request failed')
    } finally {
      setLoading(false)
    }
  }

  async function onBrowse() {
    setLoading(true); setError(null)
    try {
      const data = await browse(catSel || undefined, areaSel || undefined, topK)
      setResults((data as any).results || [])
    } catch (e:any) {
      setError(e.message || 'Request failed')
    } finally {
      setLoading(false)
    }
  }

  return (
    <div className="container">
      <header>
        <h1>FridgeWiz</h1>
        <p className="sub">Suggest recipes based on what you have — or browse by category/area.</p>
      </header>

      {/* Tab Navigation */}
      <div className="tabs">
        <button 
          className={`tab ${activeTab === 'browse' ? 'active' : ''}`}
          onClick={() => setActiveTab('browse')}
        >
          🔍 Browse
        </button>
        <button 
          className={`tab ${activeTab === 'pantry' ? 'active' : ''}`}
          onClick={() => setActiveTab('pantry')}
        >
          🥘 Pantry
        </button>
      </div>

      {/* Browse panel */}
      {activeTab === 'browse' && (
      <section className="panel">
        <h2 style={{marginTop:0}}>Browse</h2>
        <div style={{display: 'flex', gap: '12px', alignItems: 'end', flexWrap: 'wrap'}}>
          <div style={{flex: '1', minWidth: '200px'}}>
            <label style={{display: 'block', marginBottom: '4px', fontSize: '14px'}}>Category</label>
            <CustomDropdown
              value={catSel}
              onChange={setCatSel}
              options={categories.map(c => ({
                value: c.name,
                label: c.name,
                icon: c.icon
              }))}
              placeholder="(any)"
            />
          </div>
          <div style={{flex: '1', minWidth: '200px'}}>
            <label style={{display: 'block', marginBottom: '4px', fontSize: '14px'}}>Area</label>
            <CustomDropdown
              value={areaSel}
              onChange={setAreaSel}
              options={areas.map(a => ({
                value: a.name,
                label: a.name,
                icon: a.icon
              }))}
              placeholder="(any)"
            />
          </div>
          <div style={{flex: '0 0 120px'}}>
            <label style={{display: 'block', marginBottom: '4px', fontSize: '14px'}}>Max recipes</label>
            <input value={topKInput} onChange={e=>{
              const val = e.target.value;
              setTopKInput(val);
              if (val === '') {
                setTopK(999); // Large number to show all
              } else if (!isNaN(Number(val)) && Number(val) >= 1 && Number(val) <= 20) {
                setTopK(Number(val));
              }
            }} onBlur={e=>{
              const val = e.target.value;
              if (val === '') {
                setTopK(999);
              } else {
                const numVal = Number(val);
                if (isNaN(numVal) || numVal < 1) {
                  setTopK(5);
                  setTopKInput('5');
                } else if (numVal > 20) {
                  setTopK(20);
                  setTopKInput('20');
                } else {
                  setTopK(numVal);
                }
              }
            }} type="number" min={1} max={20} placeholder="All" style={{width: '100%'}} />
          </div>
          <button onClick={onBrowse} disabled={loading || (categories.length===0 && areas.length===0)} style={{flex: '0 0 auto'}}>
            {loading ? 'Loading…' : 'Explore'}
          </button>
        </div>
      </section>
      )}

      {/* Pantry panel */}
      {activeTab === 'pantry' && (
      <section className="panel">
        <h2 style={{marginTop:0}}>Pantry</h2>
        <div className="row">
          <label>Pantry (comma-separated)</label>
          <input value={pantryInput} onChange={e=>setPantryInput(e.target.value)} placeholder="egg, spinach, feta" />
        </div>
        <div className="row">
          <label>Preferred cuisines</label>
          <input value={cuisinesInput} onChange={e=>setCuisinesInput(e.target.value)} placeholder="Italian, Mediterranean" />
        </div>
        <div className="row">
          <label>Diet tags</label>
          <input value={dietInput} onChange={e=>setDietInput(e.target.value)} placeholder="vegetarian, vegan, gluten_free" />
        </div>
        <div style={{display: 'flex', gap: '12px', alignItems: 'end', flexWrap: 'wrap'}}>
          <div style={{flex: '1', minWidth: '120px'}}>
            <label style={{display: 'block', marginBottom: '4px', fontSize: '14px'}}>Max time (mins)</label>
            <input value={maxTime} onChange={e=>setMaxTime(e.target.value === '' ? '' : Number(e.target.value))} type="number" min={0} placeholder="Any" style={{width: '100%'}} />
          </div>
          <div style={{flex: '1', minWidth: '120px'}}>
            <label style={{display: 'block', marginBottom: '4px', fontSize: '14px'}}>Max recipes</label>
            <input value={topKInput} onChange={e=>{
              const val = e.target.value;
              setTopKInput(val);
              if (val === '') {
                setTopK(999); // Large number to show all
              } else if (!isNaN(Number(val)) && Number(val) >= 1 && Number(val) <= 20) {
                setTopK(Number(val));
              }
            }} onBlur={e=>{
              const val = e.target.value;
              if (val === '') {
                setTopK(999);
              } else {
                const numVal = Number(val);
                if (isNaN(numVal) || numVal < 1) {
                  setTopK(5);
                  setTopKInput('5');
                } else if (numVal > 20) {
                  setTopK(20);
                  setTopKInput('20');
                } else {
                  setTopK(numVal);
                }
              }
            }} type="number" min={1} max={20} placeholder="All" style={{width: '100%'}} />
          </div>
          <button onClick={onSearch} disabled={loading} style={{flex: '0 0 auto', alignSelf: 'end'}}>
            {loading ? 'Searching…' : 'Suggest Recipes'}
          </button>
        </div>
        {error && <div className="error">{error}</div>}
      </section>
      )}

      {/* Results */}
      <section>
        {(!results || results.length === 0) && !loading && <p className="muted">No results yet — try Explore or a broader pantry.</p>}
        <div className="grid">
          {results?.map(r => (
            <article key={r.id} className="card">
              {r.thumb && <img className="thumb" src={r.thumb} alt={r.title} />}
              <div className="content">
                <h3>{r.title}</h3>
                <div className="meta">
                  {r.cuisines?.[0] && <span className="chip">{r.cuisines[0]}</span>}
                  {activeTab === 'pantry' && <span className="chip">score {Number(r.score ?? 0).toFixed(2)}</span>}
                </div>
                <div className="lists">
                  {r.uses?.length > 0 && <p><strong>Uses:</strong> {r.uses.join(', ')}</p>}
                  {r.missing?.length > 0 && <p><strong>Missing:</strong> {r.missing.join(', ')}</p>}
                </div>
                {r.steps?.[0] && (
                  <details>
                    <summary>Steps</summary>
                    <pre className="steps">{r.steps[0]}</pre>
                  </details>
                )}
                {r.source && <a className="source" href={r.source} target="_blank" rel="noreferrer">Source</a>}
              </div>
            </article>
          ))}
        </div>
      </section>
    </div>
  )
}
