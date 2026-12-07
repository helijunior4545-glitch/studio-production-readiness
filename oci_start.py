"""Runtime-only migrations, followed by a non-root Gunicorn process."""
import os
import subprocess
import sys
import psycopg

def main():
    print("[studio:migrate] starting", flush=True)
    try:
        with psycopg.connect(os.environ["DATABASE_URL"], connect_timeout=5) as lock:
            if not lock.execute("SELECT pg_try_advisory_lock(736281406)").fetchone()[0]:
                raise RuntimeError("another migration is active")
            subprocess.run([sys.executable, "manage.py", "migrate", "--noinput"], check=True, timeout=180)
    except Exception:
        print("[studio:migrate] failed; application was not started", flush=True)
        return 1
    print("[studio:migrate] completed", flush=True)
    os.execvp("gunicorn", ["gunicorn", "config.wsgi:application", "--bind", "0.0.0.0:8000",
                           "--workers", "1", "--threads", "2", "--worker-tmp-dir", "/tmp",
                           "--access-logfile", "-", "--error-logfile", "-"])

if __name__ == "__main__":
    sys.exit(main())
