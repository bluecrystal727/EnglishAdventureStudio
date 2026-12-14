"""Provision a new publisher once. Never run over an existing publisher."""
import shutil
from contextlib import closing
from publisher import *

def example(title, audience, level, theme, lessons):
    book = new_book()
    book.update(title=title, audience=audience, level=level, theme=theme, lessons=[])
    for i, (name, script) in enumerate(lessons, 1):
        lesson = new_lesson()
        lesson.update(unit=f"Unit {i}", title=name, script=script)
        book["lessons"].append(lesson)
    return book

def seed(db):
    if load(db):
        raise SystemExit("Existing library left intact.")
    campus = example("Campus English", "Adult", "A1", "Academic", [
        ("At the library", """Maya: May I borrow this book? | Ask politely with “May I …?”
Leo: Of course. Do you have your student card?
Maya: Yes, here it is.
Leo: Thank you. It is due next Friday. | Due means it must be returned."""),
        ("A study group", """Leo: Are you free after class?
Maya: Yes, I am.
Leo: Shall we study together?
Maya: Let’s meet at the library.""")])
    park = example("A day at the park", "Kids", "A1", "Playful", [
        ("By the pond", """Pip: What can you see?
Sam: I see a duck!
Pip: What color is it?
Sam: It is yellow.""")])
    for book, name in [(campus, "Campus"),(park, "Park")]:
        book["filename"] = name + ".dat"
        dest = OUT / export_name(book)
        book["version"] = pack(book, dest, print)
        if name == "Campus":
            shutil.copyfile(dest, ASSETS / "campus.dat")
            book["lessons"].append(dict(new_lesson(), unit="Unit 3", title="Finding the lab",
                script="Maya: Where is the science lab?\nLeo: It is on the second floor.\nMaya: Thank you for your help.\nLeo: You are welcome."))
            book["version"] = pack(book, dest, print)
        save(db, book)

if __name__ == "__main__":
    if not (ASSETS / "publisher.bin").exists():
        initialize()
    elif not (PRIVATE / "publisher.dpapi").is_file():
        raise SystemExit("Missing publisher.dpapi. Restore the matching private publisher first.")
    with closing(database()) as db:
        seed(db)
