import os
import time
import subprocess
import requests
import shutil
import tempfile
import signal
from pathlib import Path
import pytest

# Use a temp DB for tests
TEST_DB = str(Path(tempfile.gettempdir()) / 'library_test.db')

@pytest.fixture(scope='session', autouse=True)
def set_test_db_env():
    """Set environment variable so the app uses a test database."""
    os.environ['LIBRARY_DB'] = TEST_DB
    # Remove old test DB if present
    try:
        os.remove(TEST_DB)
    except FileNotFoundError:
        pass
    yield
    # Teardown: remove test DB
    try:
        os.remove(TEST_DB)
    except FileNotFoundError:
        pass


@pytest.fixture(scope='session')
def flask_server():
    """Start the Flask app as a subprocess and wait until it's responding."""
    # Start app.py using the repo's python
    proc = subprocess.Popen(['python3', 'app.py'], cwd=os.getcwd())

    base_url = 'http://127.0.0.1:5000'

    # Wait until server responds (timeout 15s)
    timeout = time.time() + 15
    while time.time() < timeout:
        try:
            r = requests.get(base_url)
            if r.status_code in (200, 302):
                break
        except Exception:
            pass
        time.sleep(0.2)
    else:
        proc.terminate()
        raise RuntimeError('Flask app did not start in time')

    yield base_url

    # Teardown
    try:
        proc.send_signal(signal.SIGINT)
        proc.wait(timeout=5)
    except Exception:
        proc.kill()
