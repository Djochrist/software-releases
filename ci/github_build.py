"""Compilation de livraison sur un runner GitHub éphémère dédié."""
import base64
import hashlib
import json
import os
from pathlib import Path
import re
import subprocess
import sys
import tempfile


def require(value):
    if not value:
        raise ValueError("Configuration de livraison invalide")


def execute(*args, cwd, env):
    subprocess.run(args, check=True, stdin=subprocess.DEVNULL,
                   stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
                   cwd=cwd, env=env, timeout=2700)


def source_ref(selection, pinned):
    # Resolve main once through git fetch; the build uses that immutable snapshot.
    if selection == "main":
        return "refs/heads/main"
    require(selection == "pinned" and re.fullmatch("[0-9a-f]{40}", pinned))
    return pinned


WINDOWS_PHASES = {
    40: "Préparation de la machine Windows",
    41: "Validation des métadonnées",
    42: "Configuration CMake et dépendances",
    43: "Compilation Windows",
    44: "Tests CTest",
    45: "Inventaire des notices",
    46: "Contrôle du moteur Inno Setup",
    47: "Création de l’installateur",
    48: "Installation temporaire",
    49: "Vérification du jeu installé",
    50: "Désinstallation de contrôle",
    51: "Contrôle des fichiers de sortie",
}

def public_failure(stage, error, windows=False):
    # Do not include exception text, argv, environment or private paths.
    if isinstance(error, subprocess.TimeoutExpired):
        return f"{stage} : délai dépassé"
    if isinstance(error, subprocess.CalledProcessError):
        if windows and stage == "Exécution de la recette":
            stage = WINDOWS_PHASES.get(error.returncode, stage)
        return f"{stage} : code {error.returncode}"
    return f"{stage} : échec du contrôle"

stage = "Configuration"
windows = False

def main():
    global stage, windows
    repo = os.environ.pop("SOURCE_REPO")
    token = os.environ.pop("SOURCE_TOKEN")
    selection = os.environ.pop("SOURCE_SELECTION", "main")
    pinned = os.environ.pop("SOURCE_COMMIT", "")
    revision = source_ref(selection, pinned)
    target = os.environ["TARGET"]
    require(token and re.fullmatch(r"Djochrist/[\w.-]+", repo, re.ASCII))
    require(re.fullmatch(r"(?:0|[1-9]\d*)(?:\.(?:0|[1-9]\d*)){2}", os.environ["APP_VERSION"], re.ASCII))
    require(re.fullmatch(r"(android|windows|ubuntu)-[a-zA-Z0-9_.-]+", target))
    require(os.environ.get("RELEASE_CHANNEL") != "typeerror-linux")  # separate multi-file signing
    if os.environ.get("RELEASE_CHANNEL") == "typeerror-uptodown":
        windows = True
        require(repo.lower() == "djochrist/typeerror" and target == "windows-x64-10")
    platform = target.split("-")[0]
    require((platform == "windows") == (os.name == "nt"))
    root = Path(__file__).resolve().parents[1]
    env = {k:v for k,v in os.environ.items() if not k.upper().startswith(
        ("GITHUB_", "ACTIONS_", "RUNNER_", "GH_", "SOURCE_", "GIT_"))}
    env.update(GIT_TERMINAL_PROMPT="0", CI="true")
    auth = base64.b64encode(("x-access-token:"+token).encode()).decode()
    fetch_env = dict(env, GIT_CONFIG_COUNT="1",
                     GIT_CONFIG_KEY_0="http.https://github.com/.extraheader",
                     GIT_CONFIG_VALUE_0="AUTHORIZATION: basic "+auth)
    temp = Path(os.environ["RUNNER_TEMP"])
    with tempfile.TemporaryDirectory(dir=temp) as work:
        project = Path(work)
        stage = "Initialisation Git"
        execute("git", "init", "-q", cwd=project, env=env)
        stage = "Lecture des sources"
        execute("git", "fetch", "--no-tags", "--depth=1",
                "https://github.com/"+repo+".git", revision, cwd=project, env=fetch_env)
        # FETCH_HEAD is the exact commit fetched above, even if main moves later.
        stage = "Sélection de la révision"
        execute("git", "checkout", "--detach", "FETCH_HEAD", cwd=project, env=env)
        if windows or selection == "pinned":
            actual = subprocess.check_output(
                ["git", "rev-parse", "HEAD"], cwd=project, env=env,
                stdin=subprocess.DEVNULL, stderr=subprocess.DEVNULL, timeout=30
            ).decode("ascii").strip()
            require(re.fullmatch(r"[0-9a-f]{40}", actual))
            if selection == "pinned":
                require(actual == pinned)
        stage = "Validation de la recette"
        recipe = json.loads((project/"build.private.json").read_text(encoding="utf-8"))[target]
        path = project/recipe["output"]
        extensions = {"android": [".apk"], "windows": [".exe", ".msi"], "ubuntu": [".deb"]}
        require(path.suffix in extensions[platform] and path.resolve().is_relative_to(project))
        if platform == "android":
            # Le poste de compilation ne reçoit aucune clé de signature.
            env.pop("KEYSTORE_PATH", None)
            env.pop("SF_RELEASE_KEYSTORE", None)
            gradle_home = temp/"release-gradle"
            init = gradle_home/"init.d"
            init.mkdir(parents=True)
            (init/"unsigned.gradle").write_bytes((root/"ci/unsigned.gradle").read_bytes())
            env["GRADLE_USER_HOME"] = str(gradle_home)
            require(path.name.endswith("-unsigned.apk"))
        if windows:
            env["TYPEERROR_PHASE_CODES"] = "1"
        stage = "Exécution de la recette"
        execute(sys.executable, "-I", root/"build.py", target, cwd=project, env=env)
        stage = "Vérification du binaire"
        require(path.resolve(strict=True).is_relative_to(project) and not path.is_symlink())
        with path.open("rb") as stream:
            magic = stream.read(8)
        require(magic.startswith({".apk":b"PK\x03\x04", ".exe":b"MZ",
            ".msi":bytes.fromhex("d0cf11e0a1b11ae1"), ".deb":b"!<arch>\n"}[path.suffix]))
        if windows:
            # Maintainers can check the binding without exposing either private source or build logs.
            digest = hashlib.sha256(path.read_bytes()).hexdigest()
            receipt = hashlib.sha256(f"{actual}:{digest}".encode("ascii")).hexdigest()
            print(f"Empreinte de traçabilité SHA-256 (commit:sha256) = {receipt}", flush=True)
        stage = "Chiffrement"
        execute("gpg", "--batch", "--trust-model", "always", "--recipient-file",
                root/"docs/release.gpg", "--output", temp/"delivery.gpg",
                "--set-filename", target+path.suffix, "--encrypt", path,
                cwd=project, env=env)


if __name__ == "__main__":
    try:
        main()
    except Exception as error:
        sys.exit(public_failure(stage, error, windows))
