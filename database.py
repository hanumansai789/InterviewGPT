from pymongo import MongoClient

# Connects to a MongoDB running locally on the default port.
# If your MongoDB is somewhere else, change this URL.
client = MongoClient("mongodb://localhost:27017")

# This creates the "InterviewGPT" database the first time you save something to it.
db = client["InterviewGPT"]

# Stores each finished interview: topic, transcript, and the AI's report.
attempts_collection = db["attempts"]
