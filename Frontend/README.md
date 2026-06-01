# Movie Recommendation System - Frontend

A modern React application built with Vite for the NLP-Based Movie Recommendation and Sentiment Analysis System. Features a responsive UI with Tailwind CSS, fast development experience with HMR, and seamless integration with the FastAPI backend.

## Technology Stack

- **Framework**: React 19
- **Build Tool**: Vite
- **Styling**: Tailwind CSS (utility-first CSS framework)
- **Icons**: Lucide React (beautiful icon library)
- **Routing**: React Router v7
- **HTTP Client**: Axios
- **Linting**: ESLint with React plugin rules

## Prerequisites

Before running the frontend, ensure you have:

- **Node.js 16+** and **npm 8+** installed
- **Git** installed
- Text editor or IDE (VS Code recommended)
- Backend server running on `http://localhost:8000`

## Initial Setup (First Time)

### Step 1: Navigate to Frontend Directory

```bash
# From the project root
cd Frontend
```

### Step 2: Install Dependencies

```bash
# Install all node modules
npm install
```

This will install all packages listed in `package.json`, including:
- React and React DOM
- React Router for navigation
- Axios for API calls
- Tailwind CSS for styling
- Lucide React for icons
- ESLint for code quality

### Step 3: Verify Backend Configuration

Ensure the backend is running on `http://localhost:8000` before starting the frontend dev server.

Check [Backend/README.md](../Backend/README.md) for backend setup instructions.

### Step 4: Run the Development Server for the First Time

```bash
# Start the Vite development server with hot module replacement (HMR)
npm run dev
```

**Expected Output:**
```
  VITE v8.0.12  ready in xxx ms

  ➜  Local:   http://localhost:5173/
  ➜  press h + enter to show help
```

The application will be available at: `http://localhost:5173`

**HMR (Hot Module Replacement):** Changes to your React components will automatically refresh in the browser without losing state.

## Running the Server Subsequently

### After Initial Setup

Simply navigate to the Frontend directory and run:

```bash
# Activate development server (subsequent runs)
npm run dev
```

The server will start on `http://localhost:5173` with HMR enabled.

## Available Scripts

```bash
# Start development server with HMR
npm run dev

# Build production bundle
npm run build

# Preview production build locally
npm run preview

# Run ESLint to check code quality
npm run lint

# Fix ESLint errors automatically
npm run lint --fix
```

## Project Structure

```
Frontend/
├── public/                 # Static assets (images, fonts, etc.)
├── src/
│   ├── assets/            # Global styles and theme configurations
│   ├── components/        # Reusable UI components
│   │   ├── MovieCard.jsx       # Movie grid card component
│   │   ├── ReviewForm.jsx      # Review submission form
│   │   ├── Navbar.jsx          # Navigation bar
│   │   └── Signup/             # Signup flow components
│   │       ├── SigninPage.jsx  # Sign in page
│   │       ├── Signuppage.jsx  # Sign up page
│   │       ├── Stepone.jsx     # Preference selection step 1
│   │       ├── Steptwo.jsx     # Preference selection step 2
│   │       └── Stepthree.jsx   # Preference selection step 3
│   ├── pages/             # Full page layouts/views
│   │   ├── Home.jsx       # Main dashboard with carousels
│   │   ├── MovieDetails.jsx   # Movie detail and review page
│   │   └── Profile.jsx    # User profile and watchlist
│   ├── services/          # API client wrappers
│   │   ├── api.js         # Shared Axios instance with backend configuration
│   │   ├── movieService.js    # Movie API endpoints
│   │   └── reviewService.js   # Review API endpoints
│   ├── hooks/             # Custom React hooks
│   ├── App.jsx            # Root component with routing
│   ├── App.css            # App-level styles
│   ├── main.jsx           # React entry point
│   └── index.css          # Global CSS
├── index.html             # HTML template
├── vite.config.js         # Vite configuration
├── tailwind.config.js     # Tailwind CSS configuration
├── eslint.config.js       # ESLint configuration
├── package.json           # Dependencies and scripts
└── README.md              # This file
```

## Tailwind CSS Setup (v3 - Enforced)

**CRITICAL: This project uses Tailwind CSS v3.4.1**

Tailwind CSS v3 is pre-configured for utility-first styling. Use Tailwind classes directly in your JSX:

```jsx
<div className="flex justify-center items-center h-screen bg-gray-100">
  <button className="px-4 py-2 bg-blue-500 text-white rounded-lg hover:bg-blue-600 transition-colors">
    Click me
  </button>
</div>
```

### Customization (Tailwind v3)

To customize Tailwind v3 theme, edit `tailwind.config.js`:

```javascript
// tailwind.config.js - Tailwind CSS v3 Configuration
module.exports = {
  content: [
    "./index.html",
    "./src/**/*.{js,jsx}",
  ],
  theme: {
    extend: {
      colors: {
        primary: '#your-color',
        secondary: '#another-color',
      },
      spacing: {
        '128': '32rem',
      },
    },
  },
  plugins: [],
}
```

### Tailwind CSS v3 Key Features
- Utility-first approach
- Just-in-time (JIT) compilation
- Mobile-first breakpoints
- No custom CSS needed in most cases
- Full customization through config

### DO NOT Use Tailwind v4
- This project is locked to v3.4.1
- v4 has breaking changes and different syntax
- Ensure `package.json` shows `tailwindcss@^3.4.1`

### Common Tailwind v3 Classes

```jsx
// Flexbox
className="flex justify-center items-center gap-4"

// Spacing
className="p-4 m-2 px-8 py-4"

// Colors
className="bg-blue-500 text-white border-gray-300"

// Responsive (Mobile-first)
className="w-full md:w-1/2 lg:w-1/3"

// Hover/Interactive
className="hover:bg-blue-600 active:bg-blue-700 transition-all"

// Display
className="block md:flex lg:grid"
```

## API Integration Pattern

All API calls should go through service files in `src/services/`:

### Example: movieService.js

```javascript
import api from './api';

export const getMovies = async () => {
  const response = await api.get('/get_movie');
  return response.data;
};
```

### Example: Using in Component

```javascript
import { useEffect, useState } from 'react';
import { getMovies } from '../services/movieService';

export default function MovieList() {
  const [movies, setMovies] = useState([]);

  useEffect(() => {
    const fetchMovies = async () => {
      const data = await getMovies();
      setMovies(data);
    };
    fetchMovies();
  }, []);

  return <div>{/* render movies */}</div>;
}
```

## Environment Configuration

The frontend communicates with the backend via `src/services/api.js` using Axios. Ensure it's configured correctly:

```javascript
import axios from 'axios';

const api = axios.create({
  baseURL: 'http://localhost:8000',
  headers: {
    'Content-Type': 'application/json',
  },
});

export default api;
```

## CORS Configuration

The backend already has CORS enabled for:
- `http://localhost:5173` (Vite default port)
- `http://localhost:5174` (Alternative port)

If using a different port, update the backend's `allow_origins` list in `app/main.py`.

## Troubleshooting

### Issue: "npm: command not found"

**Solution**: Install Node.js from [nodejs.org](https://nodejs.org). npm comes bundled with Node.js.

### Issue: "Failed to fetch" or "Connection refused" errors

**Solution**: Ensure:
1. Backend server is running on `http://localhost:8000`
2. Check backend CORS configuration includes your frontend URL
3. Verify API endpoints in `src/services/api.js`

### Issue: "Module not found" errors

**Solution**: Run `npm install` again to reinstall dependencies:
```bash
npm install
```

### Issue: Tailwind CSS classes not showing

**CRITICAL: Verify Tailwind v3 Configuration**

**Solution**: 
1. Check `package.json` contains `tailwindcss@^3.4.1` (not v4)
   ```json
   "tailwindcss": "^3.4.1"
   ```

2. Verify `tailwind.config.js` includes all template paths:
   ```javascript
   module.exports = {
     content: [
       "./index.html",
       "./src/**/*.{js,jsx}",
     ],
     theme: { extend: {} },
     plugins: [],
   }
   ```

3. Verify `src/index.css` includes Tailwind directives:
   ```css
   @tailwind base;
   @tailwind components;
   @tailwind utilities;
   ```

4. Restart dev server: `npm run dev`

5. Clear cache if still not working:
   ```bash
   rm -rf node_modules/.cache
   npm run dev
   ```

### Issue: Port 5173 already in use

**Solution**: Run the dev server on a different port:
```bash
npm run dev -- --port 5174
```

### Issue: HMR not working

**Solution**: Check browser console for errors. Restart the dev server:
```bash
npm run dev
```

## Production Build

To create an optimized production build:

```bash
# Build the project
npm run build

# Preview the production build locally
npm run preview
```

The production bundle will be in the `dist/` directory, ready to be deployed to any static hosting service.

## Code Quality

Run ESLint to check code quality:

```bash
# Check for linting errors
npm run lint

# Automatically fix fixable issues
npm run lint --fix
```

## Development Best Practices

1. **Component Organization**: Keep components small and focused
2. **Styling**: Use Tailwind CSS utility classes, avoid custom CSS
3. **API Calls**: Always use service files for API communication
4. **State Management**: Use React hooks and context for state
5. **Error Handling**: Handle errors gracefully with user feedback
6. **Testing**: Write tests for critical components

## Common Commands Reference

```bash
# Development workflow
npm install          # Install dependencies
npm run dev         # Start dev server
npm run lint        # Check code quality
npm run lint --fix  # Fix linting issues
npm run build       # Build for production
npm run preview     # Preview production build
```

## Performance Tips

- Use React Router's lazy loading for code splitting
- Implement component-level memoization with `React.memo()`
- Use Tailwind CSS's PurgeCSS to reduce bundle size
- Optimize images before adding to `public/`
- Monitor bundle size with Vite's build analysis

## Deployment

For deployment platforms like Vercel, Netlify, or GitHub Pages:

1. Build the project: `npm run build`
2. Deploy the `dist/` folder
3. Ensure backend URL is correctly configured for production environment

## Support

For issues or questions related to this frontend, please refer to:
- [Frontend Documentation](./README.md)
- [Backend Documentation](../Backend/README.md)
- [Project Proposal](../AI_Project_Proposal%20(1).docx)
- [Architecture Blueprint](../ArchitecturalDesign&ImplementationBlueprints.docx)

## Team

- **Lead Frontend Developer**: Affan Asim
- **Team Members**: Hassan Raza, Muhammad Umair, Muhammad jamal matloob
