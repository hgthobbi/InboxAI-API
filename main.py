from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

app = FastAPI()

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],  # TODO: tighten for production
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

emails = [
    {"id": 1, "sender": "Amazon", "subject": "Your order shipped", "snippet": "Your recent order has been shipped."},
    {"id": 2, "sender": "LinkedIn", "subject": "New job alert", "snippet": "We found new jobs that match your profile."},
    {"id": 3, "sender": "HR Team", "subject": "Meeting schedule", "snippet": "Please confirm your availability for the meeting."},
]

@app.get("/")
def root():
    return {"message": "Email API is running"}

@app.get("/emails")
def get_emails():
    return {"emails": emails}
