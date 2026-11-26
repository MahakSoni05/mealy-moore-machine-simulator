"""Local development server:  python run.py  →  http://127.0.0.1:5000

Serves the static dashboard (``public/``) and the JSON API (``/api/*``) from one
process.  On Vercel the same Flask app is used for ``/api/*`` and Vercel's CDN
serves ``public/``.
"""
import os

from api.index import app

if __name__ == "__main__":
    port = int(os.environ.get("PORT", "8000"))
    print(f"Mealy & Moore Simulator running at http://127.0.0.1:{port}  (Ctrl+C to stop)")
    app.run(host="127.0.0.1", port=port, debug=False)
