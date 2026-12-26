"""Seeds units/lessons, badges, stocks, and loads lesson content files. Idempotent.
Run `python -m app.seed` to (re)load content/stocks without starting the server."""
import random
import json
from pathlib import Path
from sqlalchemy.orm import Session
from . import models, config
from .badges import BADGES
from .lesson_content import load_content_files, LessonContent

UNITS = [
    ('Money Basics', "Learn how money, trade-offs and everyday spending work.", '#58cc02'),
    ('Banking & Everyday Spending', "Manage accounts, transactions, fees and safe payments.", '#1cb0f6'),
    ('Saving, Budgeting & Cash Flow', "Plan expenses, build savings and make a flexible budget.", '#ff9600'),
    ('Earning, Taxes, Credit & Debt', "Explore paychecks, taxes, credit and borrowing decisions.", '#ff4b4b'),
    ('Security, Investing & Future Planning', "Protect your money and plan for future goals.", '#ce82ff'),
]

ICONS = ["coin", "bank", "card", "chart", "piggy", "shield", "book", "target", "bulb", "trophy"]

STOCKS = [
    ("NOVA", "Nova Tech", 150.0, 0.022, 0.0005),
    ("GRNX", "GreenX Energy", 60.0, 0.028, 0.0004),
    ("MEDI", "MediCore Health", 95.0, 0.016, 0.0004),
    ("BRGR", "Burger Barn", 40.0, 0.014, 0.0003),
    ("IDX", "Total Market Index Fund", 400.0, 0.009, 0.0004),
    ("BOND", "Safe Bond Fund", 100.0, 0.002, 0.0001),
]


def seed(db: Session):
    lesson_titles = json.loads((Path(__file__).parent / "content" / "_lesson_titles.json").read_text())
    # Repair absent child units/slots even when a DB already contains adult
    # units or was partially seeded. Never replace IDs or discard progress.
    for n, (title, desc, color) in enumerate(UNITS, start=1):
        unit = db.query(models.Unit).filter_by(number=n).first()
        if unit is None:
            unit = models.Unit(number=n, title=title, description=desc, color=color)
            db.add(unit)
            db.flush()
        else:
            unit.title = title
            unit.description = desc
        for i in range(1, 11):
            g = (n - 1) * 10 + i
            if db.query(models.Lesson).filter_by(global_order=g).first() is None:
                db.add(models.Lesson(
                    unit_id=unit.id, order=i, global_order=g,
                    title=lesson_titles.get(str(g), f"{title}: Lesson {i}"), icon=ICONS[(i - 1) % len(ICONS)],
                    xp_reward=20 + (10 if i == 10 else 0), content={},
                ))
    for code, name, desc, icon in BADGES:
        current_badge = db.query(models.Badge).filter_by(code=code).first()
        if not current_badge:
            db.add(models.Badge(code=code, name=name, description=desc, icon=icon))
        else:
            current_badge.name = name
            current_badge.description = desc
    db.flush()
    for num, content in load_content_files().items():
        lesson = db.query(models.Lesson).filter_by(global_order=num).first()
        if lesson:
            lesson.title = lesson_titles.get(str(num), lesson.title)
            lesson.content = content
    adult = json.loads((Path(__file__).parent / "content" / "adult_curriculum.json").read_text())
    for number, item in adult['lessons'].items():
        try:
            LessonContent.model_validate(item['content'])
        except ValueError as error:
            raise ValueError(f'Invalid adult lesson {number}') from error
    for n, title in enumerate(adult['units'], 1):
        unit = db.query(models.Unit).filter_by(number=100+n).first()
        if not unit:
            unit=models.Unit(number=100+n,title=title,description="Adult financial literacy · fictional scenarios",color=['#16827d','#28718e','#5369a0','#9d7946','#8163a1'][n-1])
            db.add(unit); db.flush()
        for i in range(1,16):
            ordinal=(n-1)*15+i
            item=adult['lessons'][str(ordinal)]
            lesson=db.query(models.Lesson).filter_by(global_order=100+ordinal).first()
            if not lesson:
                lesson=models.Lesson(unit_id=unit.id,order=i,global_order=100+ordinal,title=item['title'],icon=ICONS[(i-1)%len(ICONS)],xp_reward=30,content=item['content'])
                db.add(lesson)
            else:
                lesson.title=item['title']; lesson.content=item['content']
    for sym, name, price, vol, drift in STOCKS:
        stock = db.query(models.Stock).filter_by(symbol=sym).first()
        if not stock:
            db.add(models.Stock(symbol=sym, name=name, price=price, volatility=vol,
                                drift=drift, history=market_path(sym, price, vol, drift)))
        elif len(stock.history) < config.MARKET_HORIZON:  # old DB: upgrade to full path
            stock.history = market_path(sym, price, vol, drift)
    db.commit()


def market_path(symbol: str, start: float, vol: float, drift: float) -> list[float]:
    """Deterministic random walk: same symbol -> same prices for every user, every run."""
    rng = random.Random(f"finnovate-market-{symbol}")
    path = [round(start, 4)]
    for _ in range(config.MARKET_HORIZON - 1):
        path.append(round(max(1.0, path[-1] * (1 + rng.gauss(drift, vol))), 4))
    return path


if __name__ == "__main__":
    from .database import Base, engine, SessionLocal
    Base.metadata.create_all(engine)
    with SessionLocal() as _db:
        seed(_db)
    print("Seeded.")
