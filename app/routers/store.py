"""Virtual cosmetics store. Uses simulated checking money ONLY, no payment credentials."""
from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel
from sqlalchemy.orm import Session
from .. import models, security, bank
from ..database import get_db

router = APIRouter(prefix="/store", tags=["store"])

# cosmetic categories; no items grant real-world value, XP, or financial advantages.
ITEMS = [
 {"code":"spark","name":"Spark Frame","kind":"frame","price":35,"symbol":"✦","description":"A bright green frame for your profile."},
 {"code":"orbit","name":"Orbit Frame","kind":"frame","price":55,"symbol":"◈","description":"A sleek double-outline profile frame."},
 {"code":"legend","name":"Legend Frame","kind":"frame","price":95,"symbol":"★","description":"A golden profile frame."},
 {"code":"mint","name":"Mint Avatar","kind":"avatar","price":25,"symbol":"🌿","description":"A fresh green avatar icon."},
 {"code":"rocket","name":"Rocket Avatar","kind":"avatar","price":40,"symbol":"🚀","description":"An avatar for ambitious learners."},
 {"code":"planet","name":"Planet Avatar","kind":"avatar","price":60,"symbol":"🪐","description":"A cosmic avatar icon."},
 {"code":"flame_avatar","name":"Flame Avatar","kind":"avatar","price":50,"symbol":"🔥","description":"Show your streak spirit with a flame."},
 {"code":"star_avatar","name":"Star Avatar","kind":"avatar","price":70,"symbol":"🌟","description":"A bright shining star for your profile."},
 {"code":"sunrise_frame","name":"Sunrise Frame","kind":"frame","price":65,"symbol":"☀","description":"A warm golden frame for your avatar."},
 {"code":"ocean_frame","name":"Ocean Frame","kind":"frame","price":75,"symbol":"◉","description":"A cool blue ocean-style profile border."},
 {"code":"focus_title","name":"Budget Boss","kind":"title","price":90,"symbol":"✎","description":"A fun display title for your profile."},
 {"code":"saver_title","name":"Super Saver","kind":"title","price":110,"symbol":"▣","description":"A display title celebrating saving goals."},
 {"code":"explorer_title","name":"Money Explorer","kind":"title","price":130,"symbol":"✧","description":"A display title for curious learners."},
 {"code":"confetti_accent","name":"Confetti Accent","kind":"accent","price":45,"symbol":"🎉","description":"Festive confetti for your profile display."},
 {"code":"leaf_accent","name":"Leaf Accent","kind":"accent","price":55,"symbol":"🍃","description":"A leafy green profile accent."},
 {"code":"diamond_accent","name":"Diamond Accent","kind":"accent","price":95,"symbol":"◆","description":"A sparkling diamond accent for your profile."},
 {"code":"comet_avatar","name":"Comet Avatar","kind":"avatar","price":85,"symbol":"☄️","description":"A bold cosmic profile icon."},
 {"code":"book_avatar","name":"Bookworm Avatar","kind":"avatar","price":35,"symbol":"📘","description":"Show your love of learning."},
 {"code":"neon_frame","name":"Neon Pulse Frame","kind":"frame","price":115,"symbol":"✳","description":"A bright lime glow around your profile."},
 {"code":"galaxy_frame","name":"Galaxy Frame","kind":"frame","price":135,"symbol":"✺","description":"A midnight-purple cosmic border."},
 {"code":"finance_title","name":"Future Financier","kind":"title","price":125,"symbol":"♟","description":"Plan ahead with this profile title."},
 {"code":"star_title","name":"Goal Getter","kind":"title","price":80,"symbol":"✓","description":"A title for people who set goals."},
 {"code":"moon_accent","name":"Moonlight Accent","kind":"accent","price":65,"symbol":"☾","description":"Cool blue sparkle for your profile."},
 {"code":"sun_accent","name":"Solar Accent","kind":"accent","price":75,"symbol":"✺","description":"Bright golden glow for your profile."},
]
ITEM_MAP = {x['code']:x for x in ITEMS}


def state(db, user):
    owned = {p.item_code:p for p in db.query(models.CosmeticPurchase).filter_by(user_id=user.id)}
    balance = bank.acct(db, user.id, 'checking').balance_cents/100
    return {"virtual_balance":round(balance,2),
            "items":[{**item,"owned":item['code'] in owned,
                      "equipped":bool(owned.get(item['code']) and owned[item['code']].equipped)}
                     for item in ITEMS]}


@router.get('')
def get_store(user: models.User = Depends(security.current_user), db: Session = Depends(get_db)):
    return state(db,user)


class ItemIn(BaseModel):
    item_code: str


@router.post('/buy')
def buy(body: ItemIn, user: models.User = Depends(security.current_user), db: Session = Depends(get_db)):
    item = ITEM_MAP.get(body.item_code)
    if not item:
        raise HTTPException(404,'Item not found')
    if db.query(models.CosmeticPurchase).filter_by(user_id=user.id,item_code=item['code']).first():
        raise HTTPException(400,'Already owned')
    account = bank.acct(db,user.id,'checking')
    cost = item['price']*100
    if account.balance_cents < cost:
        raise HTTPException(400,'Not enough virtual checking balance')
    account.balance_cents -= cost
    bank.log(db,user,'spend','Virtual cosmetic: '+item['name'],-cost)
    p=models.CosmeticPurchase(user_id=user.id,item_code=item['code'],equipped=False)
    db.add(p)
    db.commit()
    return state(db,user)


@router.post('/equip')
def equip(body: ItemIn, user: models.User = Depends(security.current_user), db: Session = Depends(get_db)):
    item=ITEM_MAP.get(body.item_code)
    if not item:
        raise HTTPException(404,'Item not found')
    purchase=db.query(models.CosmeticPurchase).filter_by(user_id=user.id,item_code=item['code']).first()
    if not purchase:
        raise HTTPException(403,'Buy this item first using virtual money')
    for owned in db.query(models.CosmeticPurchase).filter_by(user_id=user.id):
        if ITEM_MAP.get(owned.item_code,{}).get('kind')==item['kind']:
            owned.equipped=(owned.item_code==item['code'])
    db.commit()
    return state(db,user)
