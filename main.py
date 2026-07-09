import models
import schemas
from sqlalchemy import or_
from typing import Optional
from sqlalchemy.orm import Session
from database import engine, get_db
from datetime import datetime, timedelta
from fastapi import FastAPI, Depends, HTTPException, Query, status



models.Base.metadata.create_all(bind=engine)



app = FastAPI(
    title="Contacts REST API",
    description="робота для керування контактами",
    version="v1.0"
)



@app.post("/contacts", response_model=schemas.ContactResponse, status_code=status.HTTP_201_CREATED)
def create_contact(contact: schemas.ContactCreate, db: Session = Depends(get_db)):
    db_contact = db.query(models.Contact).filter(models.Contact.email == contact.email).first()
    if db_contact:
        raise HTTPException(status_code=400, detail="email already registered")
    new_contact = models.Contact(**contact.model_dump())
    db.add(new_contact)
    db.commit()
    db.refresh(new_contact)
    return new_contact



@app.get("/contacts", response_model=list[schemas.ContactResponse])
def read_contacts(
    search: Optional[str] = Query(None, description="пошук за іменем, прізвищем, або email"),
    db: Session = Depends(get_db)):
    query = db.query(models.Contact)
    if search:
        query = query.filter(
            or_(
                models.Contact.first_name.ilike(f"%{search}%"),
                models.Contact.last_name.ilike(f"%{search}%"),
                models.Contact.email.ilike(f"%{search}%")
            )
        )
    return query.all()



@app.get("/contacts/birthdays", response_model=list[schemas.ContactResponse])
def get_upcoming_birthdays(db: Session = Depends(get_db)):
    today = datetime.today().date()
    end_date = today + timedelta(days=7)
    upcoming_contacts = []
    all_contacts = db.query(models.Contact).all()
    for contact in all_contacts:
        try:
            bday_this_year = contact.birthday.replace(year=today.year)
        except ValueError:
            bday_this_year = contact.birthday.replace(year=today.year, day=28)
        if bday_this_year < today:
            try:
                bday_this_year = bday_this_year.replace(year=today.year + 1)
            except ValueError:
                bday_this_year = bday_this_year.replace(year=today.year + 1, day=28)
        if today <= bday_this_year <= end_date:
            upcoming_contacts.append(contact)
    return upcoming_contacts



@app.get("/contacts/{contact_id}", response_model=schemas.ContactResponse)
def read_contact(contact_id: int, db: Session = Depends(get_db)):
    contact = db.query(models.Contact).filter(models.Contact.id == contact_id).first()
    if contact is None:
        raise HTTPException(status_code=404, detail="contact not found")
    return contact



@app.put("/contacts/{contact_id}", response_model=schemas.ContactResponse)
def update_contact(contact_id: int, updated_contact: schemas.ContactUpdate, db: Session = Depends(get_db)):
    db_contact = db.query(models.Contact).filter(models.Contact.id == contact_id).first()
    if db_contact is None:
        raise HTTPException(status_code=404, detail="Contact not found")
    for key, value in updated_contact.model_dump().items():
        setattr(db_contact, key, value)
    db.commit()
    db.refresh(db_contact)
    return db_contact



@app.delete("/contacts/{contact_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_contact(contact_id: int, db: Session = Depends(get_db)):
    db_contact = db.query(models.Contact).filter(models.Contact.id == contact_id).first()
    if db_contact is None:
        raise HTTPException(status_code=404, detail="contact not found")
    db.delete(db_contact)
    db.commit()
    return None