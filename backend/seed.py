"""Load a few sample documents on first start so search has something to find."""
from app.db import Session
from app.main import Document, Version, select, Base, engine

Base.metadata.create_all(engine)
s = Session()
if not s.scalars(select(Document)).first():
    items = [
        ("Supplier contract 2026", "contracts,suppliers", "public", "Payment terms are net 30 days. The supplier delivers every Monday and bears customs costs."),
        ("Office relocation memo", "memo,facilities", "public", "The finance team moves to the second floor. Archive boxes must be labelled before the move."),
        ("Salary review notes", "hr", "restricted", "Review cycle closes in March. Budget approved by the board."),
    ]
    for title, tags, acc, body in items:
        d = Document(title=title, tags=tags, access=acc)
        d.versions.append(Version(number=1, filename=title.lower().replace(" ", "-") + ".txt", source="text", content=body))
        s.add(d)
    s.commit()
s.close()
