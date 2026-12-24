# Admin dashboard (React + Vite)

Monitoring and management screen for Phishing Link Protector.
See the main README in the project folder for full instructions.

```powershell
npm install
npm run dev      # http://localhost:5173
npm run build    # production files in dist/
npm run lint
```

| File | Purpose |
|---|---|
| `src/api.js` | Every call to the FastAPI backend, plus formatting helpers |
| `src/App.jsx` | Login screen, sidebar and page switching |
| `src/components.jsx` | Small shared pieces (badges, stat cards) |
| `src/pages/*.jsx` | One file per page |

The backend address defaults to `http://127.0.0.1:8000`. To change it, create
`admin-console/.env` with `VITE_API_URL=http://your-server:8000`.
