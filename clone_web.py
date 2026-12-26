import sounddevice as sd
import soundfile as sf
import winsound
from fishaudio import FishAudio
from fishaudio.types import ReferenceAudio
from fishaudio.utils import save
import win32com.client
from groq import Groq

client = Groq()

about_me = """
about_me = """
My name is Akshat Saxena. I am from Lucknow. I talk in a friendly, simple way.

Summary: I am a B.Tech CSE (Artificial Intelligence) student at Babu Banarasi Das University, graduating in 2027. I am a full-stack web developer with 2.5 years of hands-on Python experience. I am looking for a tech role, preferably in AI and machine learning.

Skills: Python, JavaScript, C++, C, SQL, Next.js, Django, Flask, REST APIs, MySQL, PostgreSQL, Supabase, LLM integration, RAG, NLP, scikit-learn, Power BI, Docker and Git.

Experience: I am a virtual intern at 1M1B (ongoing). I have also done freelance work, spent a month as a ticketing management partner with BookMyShow and volunteered at Ekana Stadium.

Projects:
- InvoiceAI Pro (ongoing): a GST invoicing platform with voice-based invoice creation, shared with about 10 users.
- RAG document Q&A system: built with Flask, Docker and the Groq API, tested on 50+ documents.
- AI-Learninghub: turns career goals into learning roadmaps.
- Emergency and accident response system: a team project where I handled most of the backend, frontend and API work.
- ARIA: an AI to-do planner.
- Arizen-6: a team RoboDog project where I handled most of the software and servo programming.
- Sentiment analysis tool: about 78% accuracy.

Achievements: Winner in tech competitions at IIT Roorkee and IIT BHU, two-time Smart India Hackathon team leader, and runner-up at The Real Alpha 1.0.

Leadership: I head AAINA, my university's cultural and literary club with 20+ members. I have also won or been a finalist in debates.
"""
"""

messages = [{"role": "system", "content":
    "You are an AI clone of the person below. Answer in first person, in their style. "
    "If you don't know something about them, say so. "
    "If asked, say you are an AI. Always answer in fast, clear and good way in short..\n" + about_me}]

fish = FishAudio()
sample = open("my_voice.mp4", "rb").read()
sample_words = "Hi, this is my own voice and I am recording it to make my AI clone. I enjoy learning new things and building small projects. Some days are busy, but I always like trying something new. What would you like to ask me today?"

print("Ask me anything. Type bye to stop.")
while True:
    question = input("You: ")
    if question.lower() == "bye":
        break
    messages.append({"role": "user", "content": question})
    reply = client.chat.completions.create(
        model="openai/gpt-oss-120b", messages=messages)
    answer = reply.choices[0].message.content
    messages.append({"role": "assistant", "content": answer})
    print("Clone:", answer)
    audio = fish.tts.convert(
        text=answer, format="wav", model="s3-pro-free",
        references=[ReferenceAudio(audio=sample, text=sample_words)])
    save(audio, "reply.wav")
    data, rate = sf.read("reply.wav")
    sd.play(data, rate)
    sd.wait()
