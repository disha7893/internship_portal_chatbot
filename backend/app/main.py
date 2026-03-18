from fastapi import FastAPI
from dotenv import load_dotenv
import os

load_dotenv()

app = FastAPI(title="Internship Portal Chatbot", version="1.0.0")

@app.get("/")
async def root():
    return {"message": "Welcome to the Internship Portal Chatbot"}

@app.post("/chat")
async def chat(message: str):
    
    return {"response": f"You said: {message}"}