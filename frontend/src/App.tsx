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

// Multiselect Dropdown Component
interface MultiselectProps {
  values: string[]
  onChange: (values: string[]) => void
  options: string[]
  placeholder?: string
  maxHeight?: string
  maxItems?: number
  itemName?: string
}

function MultiselectDropdown({ values, onChange, options, placeholder = "Select ingredients...", maxHeight = "200px", maxItems = 5, itemName = "ingredients" }: MultiselectProps) {
  const [isOpen, setIsOpen] = useState(false)
  const [searchTerm, setSearchTerm] = useState('')
  const dropdownRef = useRef<HTMLDivElement>(null)
  const searchInputRef = useRef<HTMLInputElement>(null)

  useEffect(() => {
    function handleClickOutside(event: MouseEvent) {
      if (dropdownRef.current && !dropdownRef.current.contains(event.target as Node)) {
        setIsOpen(false)
        setSearchTerm('')
      }
    }

    document.addEventListener('mousedown', handleClickOutside)
    return () => document.removeEventListener('mousedown', handleClickOutside)
  }, [])

  useEffect(() => {
    if (isOpen && searchInputRef.current) {
      searchInputRef.current.focus()
    }
  }, [isOpen])

  const filteredOptions = options.filter(option =>
    option.toLowerCase().includes(searchTerm.toLowerCase())
  )

  const handleToggle = (option: string) => {
    if (values.includes(option)) {
      onChange(values.filter(v => v !== option))
    } else if (values.length < maxItems) {
      onChange([...values, option])
      // Close dropdown after selection to make it more intuitive
      setIsOpen(false)
      setSearchTerm('')
    }
  }

  const handleRemove = (option: string) => {
    onChange(values.filter(v => v !== option))
  }

  const displayValue = values.length > 0 
    ? `${values.length}/${maxItems} ${itemName} selected`
    : placeholder

  return (
    <div className="multiselect-dropdown" ref={dropdownRef}>
      <button 
        className="multiselect-trigger"
        onClick={() => setIsOpen(!isOpen)}
        type="button"
      >
        <span>{displayValue}</span>
        <span className="dropdown-arrow">▼</span>
      </button>
      
      {values.length > 0 && (
        <div className="selected-tags">
          {values.map(value => (
            <span key={value} className="selected-tag">
              {value}
              <button 
                type="button"
                className="remove-tag-btn"
                onClick={(e) => {
                  e.stopPropagation()
                  handleRemove(value)
                }}
              >
                ✕
              </button>
            </span>
          ))}
        </div>
      )}

      {isOpen && (
        <div className="multiselect-menu">
          <div className="search-container">
            <input
              ref={searchInputRef}
              type="text"
              placeholder="Search ingredients..."
              value={searchTerm}
              onChange={(e) => setSearchTerm(e.target.value)}
              className="search-input"
            />
          </div>
                 <div className="options-container" style={{maxHeight}}>
                   {values.length >= maxItems && (
                     <div className="limit-message">
                       Maximum {maxItems} {itemName} selected. Remove one to add more.
                     </div>
                   )}
            {filteredOptions.length === 0 ? (
              <div className="no-options">No {itemName} found</div>
            ) : (
              filteredOptions.map(option => {
                const isSelected = values.includes(option)
                const isDisabled = !isSelected && values.length >= maxItems
                return (
                  <button
                    key={option}
                    className={`multiselect-option ${isSelected ? 'selected' : ''} ${isDisabled ? 'disabled' : ''}`}
                    onClick={() => handleToggle(option)}
                    type="button"
                    disabled={isDisabled}
                  >
                    <span className="checkbox">
                      {isSelected ? '✓' : ''}
                    </span>
                    <span>{option}</span>
                           {isDisabled && <span className="limit-reached">(Max {maxItems})</span>}
                  </button>
                )
              })
            )}
          </div>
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
  const [pantrySelected, setPantrySelected] = useState<string[]>([])
  const [cuisinesSelected, setCuisinesSelected] = useState<string[]>([])
  const [dietSelected, setDietSelected] = useState<string[]>([])
  const [maxTime, setMaxTime] = useState<number | ''>('')

  const pantry = useMemo(() => pantrySelected, [pantrySelected])
  const cuisines = useMemo(() => cuisinesSelected, [cuisinesSelected])
  const diets = useMemo(() => dietSelected, [dietSelected])

  // Common cuisines and diet options
  const cuisineOptions = [
    'Italian', 'Mexican', 'Chinese', 'Japanese', 'Thai', 'Indian', 'French', 'Mediterranean',
    'American', 'Korean', 'Vietnamese', 'Greek', 'Spanish', 'Middle Eastern', 'Caribbean',
    'German', 'British', 'Russian', 'Brazilian', 'Peruvian', 'Ethiopian', 'Moroccan', 'Turkish'
  ]

  const dietOptions = [
    'Vegetarian', 'Vegan', 'Gluten Free', 'Dairy Free', 'Keto', 'Paleo', 'Low Carb',
    'High Protein', 'Low Fat', 'Low Sodium', 'Sugar Free', 'Nut Free', 'Soy Free',
    'Raw', 'Whole30', 'Mediterranean', 'DASH', 'Flexitarian', 'Pescatarian'
  ]

  // Browse mode
  const [categories, setCategories] = useState<Array<{name: string, icon: string}>>([])
  const [areas, setAreas] = useState<Array<{name: string, icon: string}>>([])
  const [ingredients, setIngredients] = useState<string[]>([])
  const [catSel, setCatSel] = useState<string>('')
  const [areaSel, setAreaSel] = useState<string>('')

  // Shared
  const [topK, setTopK] = useState<number>(999)
  const [topKInput, setTopKInput] = useState('')
  const [loading, setLoading] = useState(false)
  const [results, setResults] = useState<Recipe[]>([])
  const [error, setError] = useState<string | null>(null)
  const [activeTab, setActiveTab] = useState<'browse' | 'pantry'>('browse')
  
  // Clear results when switching tabs
  const handleTabChange = (tab: 'browse' | 'pantry') => {
    setActiveTab(tab)
    setResults([])
    setError('')
  }

  // Load meta for Browse panel and ingredients for Pantry
  useEffect(() => {
    (async () => {
      try {
        const meta = await getMeta()
        setCategories(meta.categories || [])
        setAreas(meta.areas || [])
        setIngredients(meta.ingredients || [])
      } catch (e) {
        console.error('Failed to load meta:', e)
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
        <h1>CukupChi</h1>
        <p className="sub">Suggest recipes based on what you have — or browse by category/area.</p>
      </header>

      {/* Tab Navigation */}
      <div className="tabs">
        <button 
          className={`tab ${activeTab === 'browse' ? 'active' : ''}`}
          onClick={() => handleTabChange('browse')}
        >
          🔍 Browse
        </button>
        <button 
          className={`tab ${activeTab === 'pantry' ? 'active' : ''}`}
          onClick={() => handleTabChange('pantry')}
        >
          🥘 Pantry
        </button>
      </div>

      {/* Browse panel */}
      {activeTab === 'browse' && (
      <section className="panel">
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
        <div style={{display: 'flex', gap: '12px', alignItems: 'start', flexWrap: 'wrap', marginBottom: '16px'}}>
          <div style={{flex: '1', minWidth: '200px'}}>
            <label style={{display: 'block', marginBottom: '4px', fontSize: '14px'}}>Pantry ingredients</label>
            <MultiselectDropdown
              values={pantrySelected}
              onChange={setPantrySelected}
              options={ingredients}
              placeholder="Select ingredients..."
              maxHeight="300px"
              maxItems={5}
              itemName="ingredients"
            />
          </div>
          <div style={{flex: '1', minWidth: '200px'}}>
            <label style={{display: 'block', marginBottom: '4px', fontSize: '14px'}}>Preferred cuisines</label>
            <MultiselectDropdown
              values={cuisinesSelected}
              onChange={setCuisinesSelected}
              options={cuisineOptions}
              placeholder="Select cuisines..."
              maxHeight="200px"
              maxItems={10}
              itemName="cuisines"
            />
          </div>
        </div>
        <div style={{display: 'flex', gap: '12px', alignItems: 'flex-start', flexWrap: 'wrap'}}>
          <div className="diet-tags-mobile" style={{flex: '1', minWidth: '200px'}}>
            <label style={{display: 'block', marginBottom: '4px', fontSize: '14px'}}>Diet tags</label>
            <MultiselectDropdown
              values={dietSelected}
              onChange={setDietSelected}
              options={dietOptions}
              placeholder="Select diet preferences..."
              maxHeight="200px"
              maxItems={8}
              itemName="diet preferences"
            />
          </div>
          <div className="mobile-full-width" style={{flex: '0 0 120px'}}>
            <label style={{display: 'block', marginBottom: '4px', fontSize: '14px'}}>Max time (mins)</label>
            <input value={maxTime} onChange={e=>setMaxTime(e.target.value === '' ? '' : Number(e.target.value))} type="number" min={0} placeholder="Any" style={{width: '100%'}} />
          </div>
          <div className="mobile-full-width" style={{flex: '0 0 120px'}}>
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
          <div className="suggest-button-wrapper" style={{flex: '0 0 auto'}}>
            <button className="suggest-button" onClick={onSearch} disabled={loading || pantrySelected.length === 0}>
              {loading ? 'Searching…' : 'Suggest Recipes'}
            </button>
          </div>
        </div>
        {error && <div className="error">{error}</div>}
      </section>
      )}

      {/* Results */}
      <section>
        {(!results || results.length === 0) && !loading && <p className="muted">No results yet — try exploring with a broader pantry.</p>}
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
