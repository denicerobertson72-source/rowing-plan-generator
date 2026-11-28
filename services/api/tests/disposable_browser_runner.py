"""Lifecycle support for Step 6B browser acceptance; never targets the developer DB."""
from __future__ import annotations

import os
import subprocess
import sys
import time
from contextlib import contextmanager
from pathlib import Path

import httpx

from services.api.tests.disposable_browser_fixture import REAL_DB, disposable_browser_fixture

TEMP_DEPS=Path("/private/tmp/rowing-plan-api-test-deps")

@contextmanager
def running_disposable_api(port: int = 8011):
    with disposable_browser_fixture() as fixture:
        db=fixture["database"].resolve()
        if not db.exists() or db == REAL_DB or db.parent.resolve() == REAL_DB.parent.resolve():
            raise RuntimeError("Refusing to start browser acceptance API against a non-disposable database")
        env=os.environ.copy(); env["ROWING_PLAN_DB_PATH"]=str(db)
        env["ROWING_PLAN_DISPOSABLE_E2E"]="1"
        env["ROWING_PLAN_TEST_PLANNING_DATE"]="2026-09-07"
        env.pop("SUPABASE_DB_URL", None)
        env["PYTHONPATH"]=os.pathsep.join([str(TEMP_DEPS), str(Path.cwd()), env.get("PYTHONPATH","")])
        # Keep the same interpreter used by the caller, but make the bundled
        # API dependencies importable for the disposable subprocess.
        cwd=Path.cwd()
        command=[sys.executable,"-m","uvicorn","services.api.app.main:app","--host","127.0.0.1","--port",str(port)]
        process=subprocess.Popen(command, cwd=cwd, env=env, stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True)
        try:
            deadline=time.monotonic()+15
            while time.monotonic()<deadline:
                try:
                    if httpx.get(f"http://127.0.0.1:{port}/api/v1/health",timeout=.5).is_success: break
                except httpx.HTTPError: pass
                time.sleep(.1)
            else:
                if process.poll() is None:
                    process.terminate()
                stdout,stderr=process.communicate(timeout=5)
                details={"command":command,"cwd":str(cwd),"environment":{"ROWING_PLAN_DB_PATH":env["ROWING_PLAN_DB_PATH"],"PYTHONPATH":env["PYTHONPATH"]},"port":port,"health_url":f"http://127.0.0.1:{port}/api/v1/health","timeout_seconds":15,"exit_code":process.returncode,"stdout":stdout,"stderr":stderr}
                raise RuntimeError(f"Disposable API did not become healthy: {details}")
            yield {**fixture,"api_base":f"http://127.0.0.1:{port}/api/v1","pid":process.pid}
        finally:
            if process.poll() is None:
                process.terminate()
                try: process.wait(timeout=5)
                except subprocess.TimeoutExpired: process.kill(); process.wait(timeout=5)
            if os.environ.get("ROWING_PLAN_E2E_DEBUG") == "1":
                # Disposable-only troubleshooting: retain server-side failure
                # context for a focused local run without printing profile data.
                stdout, stderr = process.communicate(timeout=5)
                print("[disposable-api stdout]", stdout[-4000:])
                print("[disposable-api stderr]", stderr[-4000:])
