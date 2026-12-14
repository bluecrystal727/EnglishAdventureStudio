"""Read-only check for the packaged Windows editor. No user dialogue is exported."""
import json
import sqlite3
import tempfile
import tkinter as tk
import traceback
from pathlib import Path

import publisher as p


def check(editor):
    log = Path(tempfile.gettempdir()) / "EnglishAdventureStudio-check.txt"
    try:
        root = tk.Tk()
        root.withdraw()
        db = sqlite3.connect((p.PRIVATE / "books.sqlite").as_uri() + "?mode=ro", uri=True)
        try:
            app = editor(root, db=db)
            root.update_idletasks()
            if app.script.get("1.0", "end-1c") != app.lesson["script"]:
                raise RuntimeError("Editor failed to load a draft")
            count = db.execute("SELECT count(*) FROM books").fetchone()[0]
        finally:
            db.close()
            root.destroy()
        sample = p.new_book()
        sample["lessons"][0]["script"] = "Sam: How are you?\nMia: I am fine."
        with tempfile.TemporaryDirectory() as temp:
            target = Path(temp) / "test.dat"
            p.pack(sample, target)
            data = target.read_bytes()
            trust = (p.ASSETS / "publisher.bin").read_bytes()
            p.ser.load_der_public_key(trust[32:]).verify(
                data[-256:], data[:-256], p.padding.PKCS1v15(), p.hashes.SHA256())
            def unseal(chunk):
                return p.AESGCM(trust[:32]).decrypt(chunk[:12], chunk[12:], p.MAGIC)
            pos = 12 + int.from_bytes(data[8:12], "big")
            manifest = json.loads(unseal(data[12:pos]))
            lines = manifest["lessons"][0]["lines"]
            if [item["voice"] for item in lines] != list(p.VOICES):
                raise RuntimeError("Missing voices")
            for line in lines:
                end = pos + line["size"]
                if not line["phones"] or unseal(data[pos:end])[:4] != b"RIFF":
                    raise RuntimeError("Invalid lesson audio or phonemes")
                pos = end
            if pos != len(data) - 256:
                raise RuntimeError("Unexpected package size")
        log.write_text(f"PASS. Editor opened {count} books. Both voices, phonemes, export, signature and decryption passed.", encoding="utf8")
        return 0
    except Exception:
        log.write_text(traceback.format_exc(), encoding="utf8")
        return 1
