
import { useEffect, useState } from 'react'
import ReactMarkdown from 'react-markdown'
import {
  Leaf, MessageSquare, ChefHat, Apple,
  SlidersHorizontal, Database, Send, Plus,
  Sparkles, Search, LoaderCircle, ShieldAlert,
  Menu, X, ArrowRight, BookOpen, CheckCircle,
  Bot, User, Utensils, Activity
} from 'lucide-react'
import './App.css'
import Auth from './Auth'
import { LogOut } from 'lucide-react'

const API = import.meta.env.VITE_API_URL || 'http://localhost:8000'

const navigation = [
  { name: 'AI Assistant', icon: MessageSquare },
  { name: 'Recipe Explorer', icon: ChefHat },
  { name: 'Nutrition Lookup', icon: Apple },
  { name: 'Preferences', icon: SlidersHorizontal },
  { name: 'Knowledge Base', icon: Database }
]

const allergens = [
  'Peanut', 'Milk', 'Egg', 'Tree Nuts',
  'Soy', 'Wheat', 'Fish', 'Shellfish'
]

const suggestions = [
  {
    title: 'High-protein meals',
    text: 'Suggest a high protein vegetarian recipe',
    icon: Utensils
  },
  {
    title: 'Nutrition insights',
    text: 'What is the nutritional value of an apple?',
    icon: Apple
  },
  {
    title: 'Recipe ideas',
    text: 'Suggest a healthy chicken and rice recipe',
    icon: ChefHat
  },
  {
    title: 'Ingredient alternatives',
    text: 'Suggest ingredient substitutes for milk in a recipe',
    icon: Leaf
  }
]

async function apiRequest(path, options = {}) {
  const token = sessionStorage.getItem('foodinsight_token')
  const response = await fetch(`${API}${path}`, {
    ...options,
    headers: {
      ...options.headers,
      ...(token ? { Authorization: `Bearer ${token}` } : {})
    }
  })

  if (response.status === 401) {
    sessionStorage.removeItem('foodinsight_token')
    window.dispatchEvent(new Event('foodinsight-logout'))
  }
  const data = await response.json()

  if (!response.ok) {
    throw new Error(
      typeof data.detail === 'string'
        ? data.detail
        : `Request failed (${response.status})`
    )
  }

  return data
}
function parseRecipeList(value) {
  if (!value) return []

  if (Array.isArray(value)) return value

  const text = String(value).trim()

  if (text.startsWith('c(')) {
    const matches = [
      ...text.matchAll(/"((?:\\.|[^"\\])*)"/g)
    ]

    if (matches.length) {
      return matches.map(item =>
        item[1]
          .replace(/\\"/g, '"')
          .replace(/\\n/g, '\n')
      )
    }
  }

  return [text]
}
function App() {
  const [user, setUser] = useState(null)
  const [checking, setChecking] = useState(
    Boolean(sessionStorage.getItem('foodinsight_token'))
  )
  const [sessionError, setSessionError] = useState('')

  useEffect(() => {
    let active = true

    function logout() {
      sessionStorage.removeItem('foodinsight_token')
      setUser(null)
      setChecking(false)
    }

    window.addEventListener('foodinsight-logout', logout)

    if (sessionStorage.getItem('foodinsight_token')) {
      apiRequest('/api/auth/me')
        .then(profile => {
          if (active) setUser(profile)
        })
        .catch(err => {
          if (active) {
            logout()
            setSessionError(err.message)
          }
        })
        .finally(() => {
          if (active) setChecking(false)
        })
    }

    return () => {
      active = false
      window.removeEventListener('foodinsight-logout', logout)
    }
  }, [])

  function login(token, profile) {
    sessionStorage.setItem('foodinsight_token', token)
    setSessionError('')
    setUser(profile)
  }

  function logout() {
    sessionStorage.removeItem('foodinsight_token')
    setUser(null)
  }

  if (checking) {
    return <div className="loading">Restoring your session...</div>
  }

  if (!user) {
    return (
      <>
        {sessionError && <div className="error-box">{sessionError}</div>}
        <Auth onLogin={login} />
      </>
    )
  }

  return (
    <Dashboard
      key={user.user_id}
      user={user}
      onLogout={logout}
    />
  )
}

function Dashboard({ user, onLogout }) {
  const [page, setPage] = useState('AI Assistant')
  const [menuOpen, setMenuOpen] = useState(false)
  const [query, setQuery] = useState('')
  const [messages, setMessages] = useState([])
  const [busy, setBusy] = useState(false)
  const [error, setError] = useState('')
  const [stats, setStats] = useState(null)
  const [online, setOnline] = useState(false)

  const [diet, setDiet] = useState(
    user.dietary_preference || 'Not specified'
  )
  const [excluded, setExcluded] = useState(
    user.exclude_allergens || []
  )
  const [maxCalories, setMaxCalories] = useState(
    user.max_calories == null ? '' : String(user.max_calories)
  )
  const [minProtein, setMinProtein] = useState(
    user.min_protein == null ? '' : String(user.min_protein)
  )

  const [recipeQuery, setRecipeQuery] = useState('')
  const [recipes, setRecipes] = useState([])
  const [recipeDetail, setRecipeDetail] = useState(null)
  const [recipeSearched, setRecipeSearched] = useState(false)

  const [foodQuery, setFoodQuery] = useState('')
  const [foods, setFoods] = useState([])
  const [nutrition, setNutrition] = useState(null)
  const [foodSearched, setFoodSearched] = useState(false)

  useEffect(() => {
    apiRequest('/api/stats')
      .then(data => {
        setStats(data)
        setOnline(true)
      })
      .catch(() => setOnline(false))
  }, [])

  async function savePreferences() {
    setBusy(true)
    setError('')

    try {
      await apiRequest('/api/auth/preferences', {
        method: 'PUT',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({
          dietary_preference: diet,
          exclude_allergens: excluded,
          max_calories: maxCalories === '' ? null : Number(maxCalories),
          min_protein: minProtein === '' ? null : Number(minProtein)
        })
      })

      navigate('AI Assistant')
    } catch (err) {
      setError(err.message)
    } finally {
      setBusy(false)
    }
  }

  function navigate(name) {
    setPage(name)
    setError('')
    setMenuOpen(false)
  }

  function toggleAllergen(name) {
    setExcluded(old =>
      old.includes(name)
        ? old.filter(item => item !== name)
        : [...old, name]
    )
  }

  async function sendMessage(text = query) {
    const question = text.trim()

    if (!question || busy) return

    setPage('AI Assistant')
    setQuery('')
    setError('')
    setBusy(true)

    setMessages(old => [
      ...old,
      { role: 'user', content: question }
    ])

    try {
      const data = await apiRequest('/api/chat', {
        method: 'POST',
        headers: {
          'Content-Type': 'application/json'
        },
        body: JSON.stringify({
          query: question,
          dietary_preference: diet,
          exclude_allergens: excluded,
          max_calories: maxCalories
            ? Number(maxCalories) : null,
          min_protein: minProtein
            ? Number(minProtein) : null,
          document_type: 'auto',
          top_k: 3
        })
      })

      setMessages(old => [
        ...old,
        {
          role: 'assistant',
          content: data.answer,
          sources: data.sources || [],
          warning: data.warning,
          model: data.model
        }
      ])

      setOnline(true)
    } catch (err) {
      setError(err.message)
      setQuery(question)
    } finally {
      setBusy(false)
    }
  }

  async function searchRecipes(event) {
    event?.preventDefault()

    setBusy(true)
    setError('')
    setRecipeDetail(null)
    setRecipeSearched(true)
    setRecipes([])

    try {
      const params = new URLSearchParams({
        q: recipeQuery,
        dietary_preference: diet,
        limit: '24'
      })

      if (maxCalories)
        params.set('max_calories', maxCalories)

      if (minProtein)
        params.set('min_protein', minProtein)

      if (excluded.length)
        params.set('exclude_allergens', excluded.join(','))

      const data = await apiRequest(
        `/api/recipes?${params}`
      )

      setRecipes(data.recipes || [])
    } catch (err) {
      setError(err.message)
    } finally {
      setBusy(false)
    }
  }

  async function openRecipe(id) {
    setBusy(true)
    setError('')

    try {
      const data = await apiRequest(`/api/recipes/${id}`)
      setRecipeDetail(data.recipe || data)
    } catch (err) {
      setError(err.message)
    } finally {
      setBusy(false)
    }
  }

  async function searchFoods(event) {
    event?.preventDefault()

    setBusy(true)
    setError('')
    setNutrition(null)
    setFoodSearched(true)

    try {
      const params = new URLSearchParams({
        q: foodQuery,
        limit: '24'
      })

      const data = await apiRequest(
        `/api/foods?${params}`
      )

      setFoods(data.foods || [])
    } catch (err) {
      setError(err.message)
    } finally {
      setBusy(false)
    }
  }

  async function openNutrition(id) {
    setBusy(true)
    setError('')

    try {
      const data = await apiRequest(
        `/api/foods/${id}/nutrition`
      )
      setNutrition(data)
    } catch (err) {
      setError(err.message)
    } finally {
      setBusy(false)
    }
  }

  function newConversation() {
    if (busy) return
    setMessages([])
    setQuery('')
    navigate('AI Assistant')
  }

  const counts = stats?.counts || stats?.tables || stats || {}

  const displayNumber = value =>
    typeof value === 'number'
      ? value.toLocaleString()
      : '—'

  return (
    <div className="app-shell">

      <aside className={`sidebar ${menuOpen ? 'open' : ''}`}>

        <div className="brand">
          <div className="brand-icon"><Leaf size={26} /></div>
          <div>
            <h2>FoodInsight<span>AI</span></h2>
            <p>Intelligent food companion</p>
          </div>
        </div>

        <button
          className="primary-button new-chat"
          onClick={newConversation}
          disabled={busy}
        >
          <Plus size={18} /> New conversation
        </button>

        <p className="nav-label">WORKSPACE</p>

        <nav>
          {navigation.map(item => (
            <button
              key={item.name}
              className={`nav-item ${page === item.name ? 'active' : ''}`}
              onClick={() => navigate(item.name)}
              disabled={busy}
            >
              <item.icon size={19} />
              {item.name}
            </button>
          ))}
        </nav>

        <div className="sidebar-info">
          <Database size={21} />
          <h3>Knowledge powered</h3>
          <strong>10,468</strong>
          <p>Indexed food and recipe documents</p>
          <span>USDA · Food.com</span>
        </div>

        <div className="account-box">
          <User size={22} />
          <div>
            <strong>{user.name}</strong>
            <small>{user.email}</small>
          </div>
          <button
            className="icon-button"
            onClick={onLogout}
            aria-label="Log out"
            title="Log out"
          >
            <LogOut size={19} />
          </button>
        </div>

        <div className="sidebar-footer">
          <span className={`status-dot ${online ? 'online' : ''}`} />
          {online ? 'Backend connected' : 'Backend unavailable'}
        </div>
      </aside>

      {menuOpen && (
        <div
          className="overlay"
          onClick={() => setMenuOpen(false)}
        />
      )}

      <main className="main-area">

        <header className="topbar">
          <div className="topbar-left">
            <button
              className="icon-button mobile-menu"
              onClick={() => setMenuOpen(!menuOpen)}
              aria-label="Open navigation"
            >
              <Menu />
            </button>
            <h3>{page}</h3>
          </div>
          <span className="ai-badge">
            <Sparkles size={15} /> RAG-powered AI
          </span>
        </header>

        <div className="page-content">

          {error && (
            <div className="error-box">
              <ShieldAlert size={20} />
              <span>{error}</span>
              <button
                className="icon-button"
                onClick={() => setError('')}
                aria-label="Dismiss error"
              >
                <X size={17} />
              </button>
            </div>
          )}

          {page === 'AI Assistant' && (
            <>
              {messages.length === 0 && (
                <>
                  <section className="hero">
                    <div className="hero-content">
                      <span className="eyebrow">
                        <Sparkles size={16} />
                        YOUR PERSONAL FOOD COMPANION
                      </span>
                      <h1>Eat smarter.<br />Cook better.</h1>
                      <p>
                        Discover recipes, understand nutrition,
                        and make informed food choices with
                        knowledge-grounded artificial intelligence.
                      </p>
                      <button
                        className="hero-button"
                        onClick={() => navigate('Recipe Explorer')}
                      >
                        Explore recipes <ArrowRight size={18} />
                      </button>
                    </div>
                    <div className="hero-art">
                      <Leaf size={145} strokeWidth={1} />
                      <Apple size={65} strokeWidth={1.2} />
                      <ChefHat size={75} strokeWidth={1.2} />
                    </div>
                  </section>

                  <div className="section-heading">
                    <h2>What would you like to explore?</h2>
                    <p>Try one of these suggestions to get started.</p>
                  </div>

                  <div className="suggestion-grid">
                    {suggestions.map(item => (
                      <button
                        className="suggestion-card"
                        key={item.title}
                        onClick={() => sendMessage(item.text)}
                        disabled={busy}
                      >
                        <div className="feature-icon">
                          <item.icon size={24} />
                        </div>
                        <h3>{item.title}</h3>
                        <p>{item.text}</p>
                        <ArrowRight size={17} />
                      </button>
                    ))}
                  </div>
                </>
              )}

              <div className="messages">
                {messages.map((message, index) => (
                  <article
                    className={`message ${message.role}`}
                    key={index}
                  >
                    <div className="message-avatar">
                      {message.role === 'assistant'
                        ? <Bot size={23} />
                        : <User size={21} />}
                    </div>

                    <div className="message-body">
                      <h4>
                        {message.role === 'assistant'
                          ? 'FoodInsightAI' : 'You'}
                      </h4>

                      <ReactMarkdown>
                        {message.content}
                      </ReactMarkdown>

                      {!!message.sources?.length && (
                        <div className="source-section">
                          <h4>
                            <BookOpen size={16} />
                            Retrieved sources
                          </h4>

                          {message.sources.map(source => (
                            <div
                              className="source-card"
                              key={`${source.type}-${source.id}`}
                            >
                              <span className="source-number">
                                {source.source_number}
                              </span>
                              <div>
                                <strong>{source.title}</strong>
                                <small>
                                  {source.source} · ID {source.id}
                                </small>
                              </div>
                              <span className="similarity">
                                {source.similarity?.toFixed(3)}
                              </span>
                            </div>
                          ))}
                        </div>
                      )}

                      {message.warning && (
                        <div className="warning">
                          <ShieldAlert size={17} />
                          {message.warning}
                        </div>
                      )}
                    </div>
                  </article>
                ))}

                {busy && (
                  <div className="loading">
                    <LoaderCircle className="spin" size={22} />
                    Retrieving knowledge and generating your answer...
                  </div>
                )}
              </div>

              <section className="chat-composer">
                <div className="composer-heading">
                  <Sparkles size={19} />
                  <strong>Ask FoodInsightAI</strong>
                  <button
                    className="text-button"
                    onClick={() => navigate('Preferences')}
                    disabled={busy}
                  >
                    <SlidersHorizontal size={16} />
                    Preferences
                  </button>
                </div>

                <form
                  className="chat-input"
                  onSubmit={event => {
                    event.preventDefault()
                    sendMessage()
                  }}
                >
                  <input
                    value={query}
                    onChange={event => setQuery(event.target.value)}
                    placeholder="Ask about recipes, nutrition or ingredients..."
                    maxLength={2000}
                    disabled={busy}
                  />
                  <button
                    className="send-button"
                    disabled={busy || !query.trim()}
                    aria-label="Send message"
                  >
                    <Send size={21} />
                  </button>
                </form>

                <p className="disclaimer">
                  AI-generated information may be inaccurate.
                  Verify nutrition and allergy information independently.
                </p>
              </section>
            </>
          )}

          {page === 'Recipe Explorer' && (
            <>
              <div className="page-heading">
                <span className="eyebrow">DISCOVER YOUR NEXT MEAL</span>
                <h1>Recipe Explorer</h1>
                <p>Explore our database of 10,000 recipes.</p>
              </div>

              <form className="search-panel" onSubmit={searchRecipes}>
                <div className="search-input">
                  <Search size={20} />
                  <input
                    placeholder="Search chicken, biryani, pasta..."
                    value={recipeQuery}
                    onChange={e => setRecipeQuery(e.target.value)}
                  />
                </div>

                <div className="filter-row">
                  <label>
                    Maximum reported calories
                    <input
                      type="number"
                      min="0"
                      value={maxCalories}
                      onChange={e => setMaxCalories(e.target.value)}
                      placeholder="Any"
                    />
                  </label>

                  <label>
                    Minimum reported protein (g)
                    <input
                      type="number"
                      min="0"
                      value={minProtein}
                      onChange={e => setMinProtein(e.target.value)}
                      placeholder="Any"
                    />
                  </label>

                  <button className="primary-button" disabled={busy}>
                    <Search size={17} /> Search recipes
                  </button>
                </div>

                <small>
                  Dietary preference: {diet}
                  {' | '}
                  Excluded allergens: {excluded.join(', ') || 'None selected'}
                </small>
              </form>

              <div className="warning">
                <ShieldAlert size={18} />
                Nutrition serving basis is unverified.
                Allergen filtering does not guarantee safety.
              </div>

              {busy && (
                <div className="loading">
                  <LoaderCircle className="spin" /> Loading recipes...
                </div>
              )}

              {!busy && recipeSearched && recipes.length === 0 && (
                <div className="empty-state">No matching recipes found.</div>
              )}

              <div className="recipe-grid">
                {recipes.map(recipe => (
                  <article className="recipe-card" key={recipe.recipe_id}>
                    <div className="recipe-art">
                      <ChefHat size={48} strokeWidth={1.3} />
                    </div>
                    <div className="recipe-body">
                      <span className="category">
                        {recipe.category || 'Recipe'}
                      </span>
                      <h3>{recipe.name}</h3>
                      <div className="nutrition-mini">
                        <div>
                          <strong>{recipe.calories ?? '—'}</strong>
                          <small>Calories</small>
                        </div>
                        <div>
                          <strong>{recipe.protein ?? '—'} g</strong>
                          <small>Protein</small>
                        </div>
                      </div>
                      <button
                        className="outline-button"
                        disabled={busy}
                        onClick={() => openRecipe(recipe.recipe_id)}
                      >
                        View recipe <ArrowRight size={16} />
                      </button>
                    </div>
                  </article>
                ))}
              </div>

              {recipeDetail && (
                <div className="modal-backdrop">
                  <section className="modal">
                    <button
                      className="icon-button close-modal"
                      onClick={() => setRecipeDetail(null)}
                      aria-label="Close recipe"
                    >
                      <X />
                    </button>
                    <span className="eyebrow">RECIPE DETAILS</span>
                    <h2>{recipeDetail.name}</h2>
                    <p>{recipeDetail.description}</p>
                    <h3>Ingredients</h3>
                   <ul className="recipe-list">
                     {parseRecipeList(recipeDetail.ingredients).map(
                       (ingredient, index) => (
                         <li key={index}>{ingredient}</li>
                       )
                       )}
                    </ul>
                    {recipeDetail.ingredient_quantities && (
                      <>
                        <h3>Reported ingredient quantities</h3>
                        <p className="disclaimer">
                          Quantities are shown in dataset order.
                          Check the original instructions before cooking.
                        </p>
                        <ul className="recipe-list">
                          {parseRecipeList(
                            recipeDetail.ingredient_quantities
                          ).map((quantity, index) => (
                            <li key={index}>{quantity || 'Not specified'}</li>
                          ))}
                        </ul>
                      </>
                    )}
                    <h3>Preparation instructions</h3>
                    <ol className="recipe-list">
                      {parseRecipeList(recipeDetail.instructions).map(
                        (instruction, index) => (
                        <li key={index}>{instruction}</li>
                      )
                      )}
                    </ol>
                    <h3>Reported nutrition</h3>
                    <p>
                      Calories: {recipeDetail.calories ?? 'Unknown'} |
                      Protein: {recipeDetail.protein ?? 'Unknown'} g
                    </p>
                    <h3>Detected allergens</h3>
                    <p>
                      {recipeDetail.potential_allergens?.join(', ')
                        || 'None detected by the keyword filter'}
                    </p>
                    <div className="warning">
                      Verify ingredients, cooking safety and nutrition
                      independently.
                    </div>
                  </section>
                </div>
              )}
            </>
          )}

          {page === 'Nutrition Lookup' && (
            <>
              <div className="page-heading">
                <span className="eyebrow">KNOW WHAT YOU EAT</span>
                <h1>Nutrition Lookup</h1>
                <p>Explore USDA FoodData Central nutrition records.</p>
              </div>

              <form className="search-panel" onSubmit={searchFoods}>
                <div className="search-input">
                  <Search size={20} />
                  <input
                    placeholder="Search apple, milk, rice..."
                    value={foodQuery}
                    onChange={e => setFoodQuery(e.target.value)}
                  />
                  <button className="primary-button" disabled={busy}>
                    Search
                  </button>
                </div>
              </form>

              {busy && (
                <div className="loading">
                  <LoaderCircle className="spin" /> Loading nutrition...
                </div>
              )}

              {!busy && foodSearched && foods.length === 0 && (
                <div className="empty-state">No matching foods found.</div>
              )}

              <div className="food-list">
                {foods.map(food => (
                  <button
                    className="food-item"
                    key={food.fdc_id}
                    disabled={busy}
                    onClick={() => openNutrition(food.fdc_id)}
                  >
                    <div className="feature-icon"><Apple size={22} /></div>
                    <div>
                      <strong>{food.description}</strong>
                      <small>
                        {food.category || 'Foundation food'} · FDC {food.fdc_id}
                      </small>
                    </div>
                    <ArrowRight size={18} />
                  </button>
                ))}
              </div>

              {nutrition && (
                <div className="modal-backdrop">
                  <section className="modal">
                    <button
                      className="icon-button close-modal"
                      onClick={() => setNutrition(null)}
                      aria-label="Close nutrition"
                    >
                      <X />
                    </button>

                    <span className="eyebrow">USDA FOODDATA CENTRAL</span>
                    <h2>{nutrition.food?.description}</h2>
                    <p>{nutrition.basis || 'Per 100 grams of food'}</p>

                    <table>
                      <thead>
                        <tr>
                          <th>Nutrient</th>
                          <th>Amount</th>
                          <th>Unit</th>
                        </tr>
                      </thead>
                      <tbody>
                        {nutrition.nutrients?.map((item, index) => (
                          <tr key={index}>
                            <td>{item.name}</td>
                            <td>{item.amount}</td>
                            <td>{item.unit}</td>
                          </tr>
                        ))}
                      </tbody>
                    </table>
                  </section>
                </div>
              )}
            </>
          )}

          {page === 'Preferences' && (
            <>
              <div className="page-heading">
                <span className="eyebrow">MAKE IT YOURS</span>
                <h1>Your Preferences</h1>
                <p>Personalize your AI food recommendations.</p>
              </div>

              <section className="settings-card">
                <h2><Leaf size={22} /> Dietary preference</h2>
                <p>Guide the AI towards your preferred eating style.</p>
                <div className="option-grid">
                  {[
                    'Not specified', 'Vegetarian', 'Vegan',
                    'Non-vegetarian', 'Pescatarian',
                    'High protein', 'Low carbohydrate'
                  ].map(item => (
                    <button
                      key={item}
                      className={`option ${diet === item ? 'selected' : ''}`}
                      onClick={() => setDiet(item)}
                    >
                      {item}
                      {diet === item && <CheckCircle size={16} />}
                    </button>
                  ))}
                </div>
                <small>
                  Vegetarian and vegan preferences also filter recipe search.
                  Other dietary preferences guide AI generation.
                  Strict dietary classification is not guaranteed.
                </small>
              </section>

              <section className="settings-card">
                <h2><ShieldAlert size={22} /> Allergen exclusions</h2>
                <p>Select ingredients you want the recipe filter to exclude.</p>

                <div className="option-grid">
                  {allergens.map(item => (
                    <button
                      key={item}
                      className={`option ${excluded.includes(item) ? 'selected' : ''}`}
                      onClick={() => toggleAllergen(item)}
                    >
                      {item}
                      {excluded.includes(item) && <CheckCircle size={16} />}
                    </button>
                  ))}
                </div>

                <div className="warning">
                  Keyword-based detection may miss allergens,
                  derivatives and cross-contamination.
                </div>
              </section>

              <section className="settings-card">
                <h2><Activity size={22} /> Nutrition targets</h2>

                <div className="filter-row">
                  <label>
                    Maximum reported calories
                    <input
                      type="number"
                      min="0"
                      value={maxCalories}
                      onChange={e => setMaxCalories(e.target.value)}
                      placeholder="No limit"
                    />
                  </label>

                  <label>
                    Minimum reported protein (g)
                    <input
                      type="number"
                      min="0"
                      value={minProtein}
                      onChange={e => setMinProtein(e.target.value)}
                      placeholder="No limit"
                    />
                  </label>
                </div>

                <small>
                  These filters apply to reported recipe values,
                  not independently verified serving sizes.
                </small>
              </section>

              <button
                className="primary-button"
                onClick={savePreferences}
                disabled={busy}
              >
                Save preferences <ArrowRight size={18} />
              </button>

              <p className="disclaimer">
                Saved preferences are linked to your account.
              </p>
            </>
          )}

          {page === 'Knowledge Base' && (
            <>
              <div className="page-heading">
                <span className="eyebrow">TRANSPARENT INTELLIGENCE</span>
                <h1>Knowledge Base</h1>
                <p>The data and technology behind FoodInsightAI.</p>
              </div>

              <div className="stats-grid">
                {[
                  ['Food records', counts.foods, Apple],
                  ['Nutrition records', counts.nutrition, Activity],
                  ['Recipes', counts.recipes, ChefHat],
                  ['Nutrient definitions', counts.nutrients, Database],
                  ['Food portions', counts.food_portions, Utensils],
                  ['Indexed documents', 10468, BookOpen]
                ].map(([label, value, Icon]) => (
                  <div className="stat-card" key={label}>
                    <Icon size={25} />
                    <strong>{displayNumber(value)}</strong>
                    <p>{label}</p>
                  </div>
                ))}
              </div>

              <section className="settings-card">
                <h2>Our data sources</h2>
                <div className="data-source">
                  <h3>USDA FoodData Central</h3>
                  <p>
                    Food composition, nutrients, categories
                    and portion measurements.
                  </p>
                </div>
                <div className="data-source">
                  <h3>Food.com Recipes</h3>
                  <p>
                    Recipe ingredients, instructions and
                    reported nutritional information.
                  </p>
                </div>
              </section>

              <section className="settings-card">
                <h2>Technology architecture</h2>
                <div className="tech-stack">
                  {[
                    'React', 'FastAPI', 'Python', 'SQLite',
                    'PyTorch', 'Sentence Transformers',
                    'FAISS', 'RAG', 'Gemini'
                  ].map(tech => <span key={tech}>{tech}</span>)}
                </div>
              </section>
            </>
          )}

          <footer>
            FoodInsightAI · Knowledge-grounded food intelligence
            <br />
            Academic project prototype
          </footer>
        </div>
      </main>
    </div>
  )
}

export default App
