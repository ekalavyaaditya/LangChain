"""TinyTales: a tiny Gemini story generator with PostgreSQL history."""
import json, os
from datetime import datetime, timezone
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import urlsplit

ROOT = Path(__file__).parent
MODEL = os.getenv("GEMINI_MODEL", "gemini-2.5-flash")

def load_env():
    file = ROOT / ".env"
    if file.exists():
        for line in file.read_text(encoding="utf-8").splitlines():
            line = line.strip()
            if line and not line.startswith("#") and "=" in line:
                key, value = line.split("=", 1)
                os.environ.setdefault(key.strip().lstrip("\ufeff"), value.strip().strip("\"'"))

def connect_db():
    try:
        import psycopg
        from psycopg.rows import dict_row
    except ImportError:
        raise RuntimeError("PostgreSQL driver missing. Run: pip install -r requirements.txt")
    url = os.getenv("DATABASE_URL")
    if not url:
        raise RuntimeError("DATABASE_URL is missing from your .env file.")
    db = psycopg.connect(url, row_factory=dict_row)
    db.execute("""CREATE TABLE IF NOT EXISTS stories (
        id BIGSERIAL PRIMARY KEY, prompt TEXT NOT NULL,
        story TEXT NOT NULL, created_at TIMESTAMPTZ NOT NULL,
        usage_metadata JSONB NOT NULL DEFAULT '{}'::jsonb,
        model_version TEXT, response_id TEXT, finish_reason TEXT,
        llm_metadata JSONB NOT NULL DEFAULT '{}'::jsonb)""")
    db.execute("ALTER TABLE stories ADD COLUMN IF NOT EXISTS usage_metadata JSONB NOT NULL DEFAULT '{}'::jsonb")
    db.execute("ALTER TABLE stories ADD COLUMN IF NOT EXISTS model_version TEXT")
    db.execute("ALTER TABLE stories ADD COLUMN IF NOT EXISTS response_id TEXT")
    db.execute("ALTER TABLE stories ADD COLUMN IF NOT EXISTS finish_reason TEXT")
    db.execute("ALTER TABLE stories ADD COLUMN IF NOT EXISTS llm_metadata JSONB NOT NULL DEFAULT '{}'::jsonb")
    return db

def generate(prompt):
    from monitor import generate_story
    return generate_story(prompt)

class Handler(BaseHTTPRequestHandler):
    def send_json(self, data, status=200):
        body = json.dumps(data).encode()
        self.send_response(status)
        self.send_header("Content-Type","application/json; charset=utf-8")
        self.send_header("Content-Length",str(len(body)))
        self.send_header("Cache-Control","no-store")
        self.end_headers()
        self.wfile.write(body)

    def do_GET(self):
        path = urlsplit(self.path).path
        if path == "/api/stories":
            with connect_db() as db:
                rows = db.execute("SELECT id,prompt,story,created_at,usage_metadata,model_version,response_id,finish_reason,llm_metadata FROM stories ORDER BY id DESC LIMIT 30").fetchall()
            return self.send_json([{**dict(row), "created_at": row["created_at"].isoformat()} for row in rows])
        files = {"/":("index.html","text/html; charset=utf-8"),
                 "/style.css":("style.css","text/css; charset=utf-8"),
                 "/script.js":("script.js","text/javascript; charset=utf-8")}
        if path not in files:
            return self.send_error(404)
        name, mime = files[path]
        body = (ROOT/name).read_bytes()
        self.send_response(200)
        self.send_header("Content-Type",mime)
        self.send_header("Content-Length",str(len(body)))
        self.send_header("Cache-Control","no-store")
        self.end_headers()
        self.wfile.write(body)

    def do_POST(self):
        if self.path not in ("/api/stories", "/api/cover-prompts"):
            return self.send_json({"error":"Not found."},404)
        try:
            length = int(self.headers.get("Content-Length", "0"))
            if length > 15000:
                return self.send_json({"error":"Request is too large."},413)
            payload = json.loads(self.rfile.read(length))
            if not isinstance(payload, dict):
                return self.send_json({"error":"Request body must be a JSON object."},400)
        except (json.JSONDecodeError, AttributeError):
            return self.send_json({"error":"Please send a valid JSON request."},400)

        if self.path == "/api/cover-prompts":
            return self.create_cover_prompt(payload)
        return self.create_story(payload)

    def create_cover_prompt(self, payload):
        story = str(payload.get("story", "")).strip()
        if not story:
            return self.send_json({"error":"Story text is required to create a cover prompt."},400)
        from monitor import build_cover_prompt
        try:
            return self.send_json({"cover_prompt":build_cover_prompt(story[:12000])})
        except RuntimeError as exc:
            return self.send_json({"error":str(exc)},502)

    def create_story(self, payload):
        prompt = str(payload.get("prompt","")).strip()
        if not prompt:
            return self.send_json({"error":"Add a story idea first."},400)
        if len(prompt) > 3000:
            return self.send_json({"error":"Keep the idea under 3,000 characters."},400)
        try:
            generated = generate(prompt)
            created = datetime.now(timezone.utc).isoformat()
            from psycopg.types.json import Jsonb
            with connect_db() as db:
                row = db.execute("""INSERT INTO stories
                    (prompt,story,created_at,usage_metadata,model_version,response_id,finish_reason,llm_metadata)
                    VALUES(%s,%s,%s,%s,%s,%s,%s,%s) RETURNING id""",
                    (prompt, generated["story"], created, Jsonb(generated["usage_metadata"]),
                     generated["model_version"], generated["response_id"], generated["finish_reason"],
                     Jsonb(generated["llm_metadata"]))).fetchone()
                story_id = row["id"]
            return self.send_json({"id":story_id,"prompt":prompt,"created_at":created,**generated},201)
        except RuntimeError as exc:
            return self.send_json({"error":str(exc)},502)

    def log_message(self, *_args): pass

if __name__ == "__main__":
    load_env()
    with connect_db(): pass
    port = int(os.getenv("PORT","8000"))
    print(f"TinyTales ready at http://localhost:{port}")
    ThreadingHTTPServer(("127.0.0.1",port),Handler).serve_forever()
