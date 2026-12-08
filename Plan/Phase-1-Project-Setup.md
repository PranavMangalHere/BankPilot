# Phase 1: Project Setup & Initialization

**Duration:** 2-3 hours  
**Status:** 🔵 Ready to Start  
**Prerequisites:** None

---

## 🎯 Objectives

- Initialize separate frontend and backend projects
- Setup Git version control
- Configure development environment
- Create basic folder structures
- Verify everything runs locally

---

## 📋 Checklist

### 1.1 Create Project Root Structure (5 mins)

```bash
# Navigate to project folder
cd "c:/Users/PranavMangal/Desktop/GEN-AI kata"

# Create main directories
mkdir -p frontend
mkdir -p backend
mkdir -p docs
```

**Expected Result:**
```
GEN-AI kata/
├── frontend/      (React + Vite app)
├── backend/       (FastAPI app)
├── docs/          (Documentation)
├── Plan/          (Phase plans - already exists)
└── kata.txt       (Requirements - already exists)
```

---

### 1.2 Initialize Git Repository (10 mins)

```bash
# Initialize Git in project root
git init

# Create .gitignore
cat > .gitignore << 'EOF'
# Python
__pycache__/
*.py[cod]
*$py.class
*.so
.Python
build/
develop-eggs/
dist/
downloads/
eggs/
.eggs/
lib/
lib64/
parts/
sdist/
var/
wheels/
*.egg-info/
.installed.cfg
*.egg
venv/
env/
ENV/

# Node
node_modules/
npm-debug.log*
yarn-debug.log*
yarn-error.log*
.pnpm-debug.log*
dist/
.next/
out/
build/

# Environment variables
.env
.env.local
.env.*.local
backend/.env
frontend/.env

# IDE
.vscode/
.idea/
*.swp
*.swo
*~
.DS_Store

# Database
*.db
*.sqlite
*.sqlite3

# Uploads
uploads/
backend/uploads/

# Logs
*.log
logs/
EOF

# Initial commit
git add .
git commit -m "Initial commit: Project structure

- Created frontend and backend folders
- Added .gitignore
- Phase planning documents

Co-Authored-By: Claude Code <noreply@anthropic.com>"
```

**Verification:**
```bash
git log --oneline
# Should show: Initial commit
```

---

### 1.3 Setup Backend (Python + FastAPI) (30 mins)

#### 1.3.1 Check Python Version
```bash
python --version
# Expected: Python 3.10 or higher
```

If not installed, download from: https://www.python.org/downloads/

#### 1.3.2 Create Backend Structure
```bash
cd backend

# Create virtual environment
python -m venv venv

# Activate virtual environment (Windows)
.\venv\Scripts\activate

# Or on Git Bash
source venv/Scripts/activate
```

#### 1.3.3 Create requirements.txt
```bash
cat > requirements.txt << 'EOF'
# FastAPI Framework
fastapi==0.104.1
uvicorn[standard]==0.24.0
python-multipart==0.0.6

# Database
sqlalchemy==2.0.23
alembic==1.12.1

# AI/ML
langchain==0.1.0
langgraph==0.0.20
anthropic==0.7.8

# Authentication & Security
python-jose[cryptography]==3.3.0
passlib[bcrypt]==1.7.4
python-dotenv==1.0.0

# Data Validation
pydantic==2.5.0
pydantic-settings==2.1.0

# CORS & Middleware
python-cors==1.0.0

# Testing
pytest==7.4.3
pytest-asyncio==0.21.1
httpx==0.25.2
EOF
```

#### 1.3.4 Install Dependencies
```bash
pip install -r requirements.txt
```

**Expected Output:** All packages install successfully

#### 1.3.5 Create Backend Folder Structure
```bash
mkdir -p app
mkdir -p app/models
mkdir -p app/schemas
mkdir -p app/routes
mkdir -p app/services
mkdir -p app/agents
mkdir -p app/utils
mkdir -p tests
mkdir -p uploads
```

**Expected Backend Structure:**
```
backend/
├── app/
│   ├── __init__.py
│   ├── main.py
│   ├── config.py
│   ├── database.py
│   ├── models/
│   ├── schemas/
│   ├── routes/
│   ├── services/
│   ├── agents/
│   └── utils/
├── tests/
├── uploads/
├── venv/
└── requirements.txt
```

#### 1.3.6 Create Basic FastAPI App
```bash
# Create app/__init__.py
touch app/__init__.py

# Create app/main.py
cat > app/main.py << 'EOF'
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

app = FastAPI(
    title="BankPilot API",
    description="AI-driven banking platform for loan applications",
    version="1.0.0"
)

# CORS middleware
app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:5173"],  # Vite dev server
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

@app.get("/")
def read_root():
    return {
        "message": "Welcome to BankPilot API",
        "status": "running",
        "version": "1.0.0"
    }

@app.get("/health")
def health_check():
    return {"status": "healthy"}
EOF
```

#### 1.3.7 Create .env.example
```bash
cat > .env.example << 'EOF'
# Database
DATABASE_URL=sqlite:///./bankpilot.db

# API Keys
CLAUDE_API_KEY=your_claude_api_key_here

# JWT
JWT_SECRET_KEY=your_secret_key_here_generate_with_openssl
JWT_ALGORITHM=HS256
ACCESS_TOKEN_EXPIRE_MINUTES=30

# File Upload
UPLOAD_DIR=./uploads
MAX_FILE_SIZE=5242880  # 5MB

# Environment
ENVIRONMENT=development
DEBUG=True
EOF
```

#### 1.3.8 Test Backend
```bash
# Start development server
uvicorn app.main:app --reload --port 8000
```

**Open browser:** http://localhost:8000
**Expected:** `{"message": "Welcome to BankPilot API", ...}`

**API Docs:** http://localhost:8000/docs
**Expected:** FastAPI Swagger UI

**Stop server:** `Ctrl+C`

---

### 1.4 Setup Frontend (React + Vite) (30 mins)

#### 1.4.1 Check Node.js Version
```bash
node --version
# Expected: v18.0.0 or higher

npm --version
# Expected: v9.0.0 or higher
```

If not installed, download from: https://nodejs.org/

#### 1.4.2 Create Vite + React Project
```bash
cd ../frontend

# Create Vite project with React + TypeScript
npm create vite@latest . -- --template react-ts

# Install dependencies
npm install
```

#### 1.4.3 Install Additional Dependencies
```bash
# Routing
npm install react-router-dom

# HTTP Client
npm install axios

# UI/Styling
npm install -D tailwindcss postcss autoprefixer
npx tailwindcss init -p

# Form Handling
npm install react-hook-form

# State Management (if needed)
npm install zustand

# Dev Tools
npm install -D @types/node
```

#### 1.4.4 Configure Tailwind CSS
```bash
# Update tailwind.config.js
cat > tailwind.config.js << 'EOF'
/** @type {import('tailwindcss').Config} */
export default {
  content: [
    "./index.html",
    "./src/**/*.{js,ts,jsx,tsx}",
  ],
  theme: {
    extend: {},
  },
  plugins: [],
}
EOF

# Update src/index.css
cat > src/index.css << 'EOF'
@tailwind base;
@tailwind components;
@tailwind utilities;
EOF
```

#### 1.4.5 Create Frontend Folder Structure
```bash
cd src
mkdir -p components
mkdir -p components/common
mkdir -p components/ui
mkdir -p components/forms
mkdir -p pages
mkdir -p services
mkdir -p hooks
mkdir -p types
mkdir -p utils
mkdir -p context
```

**Expected Frontend Structure:**
```
frontend/
├── src/
│   ├── components/
│   │   ├── common/
│   │   ├── ui/
│   │   └── forms/
│   ├── pages/
│   ├── services/
│   ├── hooks/
│   ├── types/
│   ├── utils/
│   ├── context/
│   ├── App.tsx
│   ├── main.tsx
│   └── index.css
├── public/
├── index.html
├── vite.config.ts
├── tailwind.config.js
└── package.json
```

#### 1.4.6 Create Basic Homepage
```tsx
// src/pages/Home.tsx
cat > pages/Home.tsx << 'EOF'
export default function Home() {
  return (
    <div className="min-h-screen bg-gradient-to-br from-blue-50 to-indigo-100">
      <div className="container mx-auto px-4 py-16">
        <h1 className="text-5xl font-bold text-gray-900 mb-4">
          Welcome to BankPilot 🚀
        </h1>
        <p className="text-xl text-gray-600 mb-8">
          AI-powered loan application platform
        </p>
        <div className="bg-white rounded-lg shadow-lg p-6">
          <h2 className="text-2xl font-semibold mb-4">Status</h2>
          <p className="text-green-600">✅ Frontend setup complete</p>
          <p className="text-green-600">✅ Backend setup complete</p>
          <p className="text-gray-500">⏳ Database setup pending</p>
        </div>
      </div>
    </div>
  );
}
EOF

# Update App.tsx
cat > App.tsx << 'EOF'
import Home from './pages/Home'

function App() {
  return <Home />
}

export default App
EOF
```

#### 1.4.7 Configure API Base URL
```ts
// src/services/api.ts
cat > services/api.ts << 'EOF'
import axios from 'axios';

const API_BASE_URL = import.meta.env.VITE_API_URL || 'http://localhost:8000';

export const apiClient = axios.create({
  baseURL: API_BASE_URL,
  headers: {
    'Content-Type': 'application/json',
  },
});

export default apiClient;
EOF
```

#### 1.4.8 Create .env
```bash
cd ..  # Back to frontend root
cat > .env << 'EOF'
VITE_API_URL=http://localhost:8000
EOF
```

#### 1.4.9 Test Frontend
```bash
npm run dev
```

**Open browser:** http://localhost:5173
**Expected:** Homepage with "Welcome to BankPilot"

**Stop server:** `Ctrl+C`

---

### 1.5 Verification & Testing (15 mins)

#### Test 1: Backend Health Check
```bash
# Terminal 1: Start backend
cd backend
source venv/Scripts/activate  # or .\venv\Scripts\activate on PowerShell
uvicorn app.main:app --reload --port 8000
```

**Browser:** http://localhost:8000/health
**Expected:** `{"status": "healthy"}`

#### Test 2: Frontend-Backend Connection
```bash
# Terminal 2: Start frontend
cd frontend
npm run dev
```

**Browser:** http://localhost:5173
**Expected:** Homepage loads with Tailwind styling

#### Test 3: API Documentation
**Browser:** http://localhost:8000/docs
**Expected:** Swagger UI with GET `/` and GET `/health` endpoints

---

## ✅ Success Criteria

- [ ] Git repository initialized with initial commit
- [ ] Backend runs on http://localhost:8000
- [ ] Frontend runs on http://localhost:5173
- [ ] Backend `/health` endpoint returns healthy
- [ ] Frontend displays homepage with Tailwind styling
- [ ] API documentation accessible at `/docs`
- [ ] Both servers run simultaneously without errors

---

## 📝 Git Commit

```bash
# Stop both servers (Ctrl+C)

# Add all changes
git add .

# Commit
git commit -m "Phase 1 Complete: Project setup

- Initialized FastAPI backend with basic structure
- Created React + Vite frontend with TypeScript
- Configured Tailwind CSS
- Added CORS middleware
- Created folder structures
- Both servers running successfully

Co-Authored-By: Claude Code <noreply@anthropic.com>"
```

---

## 🚀 Next Phase

**Phase 2: Database Setup**
- SQLAlchemy models
- Database migrations
- Initial schema creation

---

## 🐛 Troubleshooting

### Backend won't start
- Check Python version: `python --version` (need 3.10+)
- Activate venv: `source venv/Scripts/activate`
- Reinstall deps: `pip install -r requirements.txt`

### Frontend won't start
- Check Node version: `node --version` (need 18+)
- Clear cache: `rm -rf node_modules package-lock.json && npm install`

### Port already in use
- Backend: Use different port `uvicorn app.main:app --reload --port 8001`
- Frontend: Vite will auto-increment to 5174
