"""Shared paths and a runner for the tool tests. Stdlib only, like the tools."""
import importlib, json, os, subprocess, sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SKILLS = os.path.join(ROOT, "skills")
SAMPLES = os.path.join(ROOT, "samples")

def tool(skill, name):
    return os.path.join(SKILLS, skill, name)

def sample(name):
    return os.path.join(SAMPLES, name)

def load_module(skill, name):
    """Import a tool as a module, from the skill folder it ships in."""
    d = os.path.join(SKILLS, skill)
    if d not in sys.path:
        sys.path.insert(0, d)
    return importlib.import_module(name)

def run(skill, name, *args, env=None):
    """Run a tool the way a user would. Returns the CompletedProcess."""
    e = dict(os.environ)
    if env:
        e.update(env)
    return subprocess.run([sys.executable, tool(skill, name), *args], capture_output=True, text=True,
                          env=e, cwd=ROOT, timeout=60)

def run_json(skill, name, *args, env=None):
    p = run(skill, name, *args, "--json", env=env)
    if p.returncode != 0:
        raise AssertionError(f"{name} exited {p.returncode}:\n{p.stdout}\n{p.stderr}")
    return json.loads(p.stdout)
