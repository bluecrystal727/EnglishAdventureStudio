"""Offline course publishing. Only .dat files belong in the distribution folder."""
import ctypes as ct
from ctypes import wintypes as win
import hashlib
import io
import json
import os
from pathlib import Path
import sqlite3
import struct
import sys
import tempfile
import uuid
import wave

from cryptography.hazmat.primitives import hashes, serialization as ser
from cryptography.hazmat.primitives.asymmetric import padding, rsa, utils
from cryptography.hazmat.primitives.ciphers.aead import AESGCM

FROZEN = getattr(sys, "frozen", False)
APP_DIR = Path(sys.executable if FROZEN else __file__).resolve().parent
ROOT = APP_DIR.parent.parent
WORK = ROOT / "work"
PRIVATE = WORK / "studio-private"
RESOURCES = Path(sys._MEIPASS) / "resources" if FROZEN else WORK
ASSETS = RESOURCES if FROZEN else ROOT / "outputs/EnglishAdventure/app/src/main/assets"
OUT = (APP_DIR.parent if APP_DIR.name == "EnglishAdventureStudio" else APP_DIR) / "Books"
MAGIC = b"EABK0001"
AUDIENCES = ("Kids", "Junior", "Senior", "Adult")
THEMES = ("Playful", "Adventure", "Modern", "Academic")
LEVELS = ("Pre-A1", "A1", "A2", "B1", "B2", "C1", "C2")
VOICES = ("LJ", "Libri")
MAX = 256 * 1024 * 1024

class Blob(ct.Structure):
    _fields_ = [("size", win.DWORD), ("data", ct.c_void_p)]

def protect(raw, decrypt=False):
    """Windows DPAPI, scoped to the current Windows user."""
    buf = ct.create_string_buffer(raw)
    source = Blob(len(raw), ct.addressof(buf))
    dest = Blob()
    api = ct.WinDLL("crypt32", use_last_error=True)
    call = api.CryptUnprotectData if decrypt else api.CryptProtectData
    if not call(ct.byref(source), None, None, None, None, 1, ct.byref(dest)):
        raise ct.WinError(ct.get_last_error())
    try:
        return ct.string_at(dest.data, dest.size)
    finally:
        ct.windll.kernel32.LocalFree(ct.c_void_p(dest.data))

def initialize():
    PRIVATE.mkdir(parents=True, exist_ok=True)
    path = PRIVATE / "publisher.dpapi"
    trust = ASSETS / "publisher.bin"
    if path.exists() or trust.exists() or (PRIVATE / "books.sqlite").exists():
        raise RuntimeError("Publisher already provisioned. Restore the original key if missing.")
    if not ASSETS.is_dir():
        raise RuntimeError("Clone EnglishAdventure beside EnglishAdventureStudio before provisioning.")
    key = rsa.generate_private_key(public_exponent=65537, key_size=2048)
    path.write_bytes(protect(key.private_bytes(ser.Encoding.DER, ser.PrivateFormat.PKCS8, ser.NoEncryption())))
    # Shared reader key only deters casual inspection. Authenticity relies on the private RSA key.
    trust.write_bytes(os.urandom(32) + key.public_key().public_bytes(ser.Encoding.DER, ser.PublicFormat.SubjectPublicKeyInfo))

def database():
    db = sqlite3.connect(PRIVATE / "books.sqlite")
    db.execute("CREATE TABLE IF NOT EXISTS books (id TEXT PRIMARY KEY, data BLOB NOT NULL)")
    return db

def save(db, book):
    encrypted = protect(json.dumps(book, ensure_ascii=False).encode())
    with db:
        db.execute("INSERT INTO books VALUES (?, ?) ON CONFLICT(id) DO UPDATE SET data = excluded.data", (book["id"], encrypted))

def load(db):
    return [json.loads(protect(data, True)) for data, in db.execute("SELECT data FROM books ORDER BY rowid")]

def new_lesson():
    return dict(id=uuid.uuid4().hex, unit="Unit 1", title="New conversation", script="",
                first="LJ", other="Libri")

def new_book():
    return dict(id=uuid.uuid4().hex, title="New textbook", audience="Adult", level="A1",
                theme="Academic", version=0, lessons=[new_lesson()], dictation=True, role=True)

def android_length(text):
    """Android String.length counts UTF-16 code units, including both halves of emoji."""
    return len(text.encode("utf-16-le")) // 2

def lines(lesson):
    values = []
    for i, row in enumerate(lesson["script"].splitlines(), 1):
        if not row.strip():
            continue
        speaker, _, rest = row.partition(":")
        phrase, _, note = rest.partition("|")
        speaker, phrase, note = speaker.strip(), phrase.strip(), note.strip()
        if not (1 <= android_length(speaker) <= 32 and 1 <= android_length(phrase) <= 180 and len(note) <= 300):
            raise ValueError(f"Line {i} in {lesson['title']} needs Speaker: Short English sentence | optional note")
        values.append((speaker, phrase, note))
    if not 1 <= len(values) <= 100:
        raise ValueError("Each lesson needs 1–100 lines.")
    return values

def validate(book):
    if not book["title"].strip() or android_length(book["title"]) > 80 or not 1 <= len(book["lessons"]) <= 250:
        raise ValueError("Add a book title (up to 80 characters) and 1–250 lessons.")
    if book["audience"] not in AUDIENCES or book["level"] not in LEVELS or book["theme"] not in THEMES:
        raise ValueError("Check the audience, proficiency and visual theme.")
    for lesson in book["lessons"]:
        if any(not lesson[k].strip() or android_length(lesson[k]) > 80 for k in ("unit", "title")):
            raise ValueError("Enter a unit and lesson title, up to 80 characters each.")
        rows = lines(lesson)
        if book["role"] and len({row[0] for row in rows}) < 2:
            raise ValueError(f"Add another speaker to {lesson['title']} or turn off role play for this book.")

if not FROZEN:
    sys.path.insert(0, str(WORK / "voice-deps"))
_models = {}

def render(text, voice):
    import numpy as np
    from piper import PiperVoice, SynthesisConfig
    if voice not in _models:
        model = PiperVoice.load(RESOURCES / ("lj.onnx" if voice == "LJ" else "libri.onnx"))
        model.config.espeak_voice = "en-us"
        _models[voice] = model
    model = _models[voice]
    config = SynthesisConfig(length_scale=1.08, speaker_id=None if voice == "LJ" else 20,
                             noise_scale=.36, noise_w_scale=.4)
    phones = "".join("".join(part) for part in model.phonemize(text))
    cleaned = phones.translate(str.maketrans({"ɡ":"g", "ɚ":"ə˞", "ɝ":"ə˞", "ɾ":"t", "ᵻ":"ɪ"}))
    phones = [p for p in cleaned if p not in " ˈˌː.,!?;:-_()\"'’…\n"]
    vocabulary = RESOURCES / "tokens.txt" if FROZEN else WORK / "zipa-evaluation-bundle/assets/speech/tokens.txt"
    if not vocabulary.is_file():
        raise FileNotFoundError("Missing ZIPA tokens.txt. Install the matching sound vocabulary before publishing.")
    supported = {row.split(" ")[0] for row in vocabulary.read_text(encoding="utf8").splitlines()}
    unknown = set(phones) - supported
    if unknown:
        raise ValueError(f"Check punctuation or pronunciation of {text}. Unsupported sounds: {sorted(unknown)}")
    if not phones or len(phones) > 200:
        raise ValueError(f"Check the English text: {text}")
    out = io.BytesIO()
    with wave.open(out, "wb") as w:
        model.synthesize_wav(text, w, syn_config=config)
    raw = out.getvalue()
    with wave.open(io.BytesIO(raw)) as w:
        samples = np.frombuffer(w.readframes(w.getnframes()), dtype="<i2")
        duration = w.getnframes() / w.getframerate()
    if not .15 <= duration <= 6 or samples.std() < 60:
        raise ValueError(f"Check or split this line ({duration:.1f} s). Recordings allow six seconds: {text}")
    return raw, phones

def export_name(book):
    return book.get("filename", book["id"] + ".dat")

def pack(book, destination, status=lambda s: None):
    validate(book)
    trust = (ASSETS / "publisher.bin").read_bytes()
    key = ser.load_der_private_key(protect((PRIVATE / "publisher.dpapi").read_bytes(), True), None)
    if key.public_key().public_numbers() != ser.load_der_public_key(trust[32:]).public_numbers():
        raise ValueError("Publisher does not match this Android player.")
    aes = AESGCM(trust[:32])
    def seal(data):
        nonce = os.urandom(12)
        return nonce + aes.encrypt(nonce, data, MAGIC)
    manifest = {k:v for k,v in book.items() if k not in ("lessons","filename")}
    manifest.update(version=book["version"]+1, lessons=[])
    destination.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryFile(dir=PRIVATE) as chunks:
        for lesson in book["lessons"]:
            meta = dict(id=lesson["id"], title=lesson["title"], unit=lesson["unit"], lines=[])
            rows = lines(lesson)
            occurrences = {}
            for i,(speaker, phrase, note) in enumerate(rows, 1):
                status(f"{lesson['title']}   ·   {i} of {len(rows)}")
                voice = lesson["first" if speaker == rows[0][0] else "other"]
                audio, phones = render(phrase, voice)
                sealed = seal(audio)
                # Keep progress for matching lines across reordering, voice and translation edits.
                token = json.dumps([speaker, phrase], ensure_ascii=False)
                occurrences[token] = occurrences.get(token, 0) + 1
                line_id = uuid.uuid5(uuid.UUID(lesson["id"]), token + str(occurrences[token])).hex
                meta["lines"].append(dict(id=line_id, speaker=speaker, text=phrase, note=note,
                                          phones=phones, voice=voice, size=len(sealed)))
                chunks.write(sealed)
                if chunks.tell() > MAX:
                    raise ValueError("Split this book into smaller volumes.")
            manifest["lessons"].append(meta)
        header = seal(json.dumps(manifest, ensure_ascii=False).encode())
        if len(header)>2_097_152 or chunks.tell()+len(header)+268>MAX:
            raise ValueError("Split this book into smaller volumes.")
        chunks.seek(0)
        temp = tempfile.NamedTemporaryFile(delete=False, dir=destination.parent, suffix=".partial")
        try:
            digest = hashlib.sha256()
            def write(data):
                temp.write(data)
                digest.update(data)
            with temp:
                write(MAGIC + struct.pack(">I", len(header)) + header)
                while block := chunks.read(65536):
                    write(block)
                temp.write(key.sign(digest.digest(), padding.PKCS1v15(), utils.Prehashed(hashes.SHA256())))
                temp.flush()
                os.fsync(temp.fileno())
            os.replace(temp.name, destination)
        finally:
            Path(temp.name).unlink(missing_ok=True)
    return manifest["version"]
